import logging
import os
import re
import sqlite3
from datetime import datetime, timedelta

from dotenv import load_dotenv
from core.database import get_db_client
from systems.goals import GoalsAndTasksManager

load_dotenv()

logger = logging.getLogger(__name__)

DEBRIEF_PROMPT = (
    "Debrief de Domingo:\n"
    "1. Qual foi o momento mais desconfortável desta semana?\n"
    "2. O que fizeste que o 'tu' de há um ano não faria?\n"
    "3. Onde mentiste para ti próprio?"
)

IDENTITY_ABYSS_PROMPT = (
    "O Abismo de Identidade:\n"
    "Descreve em três palavras quem eras há 90 dias. "
    "Descreve em três palavras quem és agora."
)


class IntrospectionEngine:
    STATE_DEBRIEF = "sunday_debrief"
    STATE_ABYSS = "identity_abyss"
    _PENDING_KEY = "pending_introspection"

    def __init__(self, db_path: str = "data/eliane_memory.db"):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path) or ".", exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return get_db_client()

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sunday_debriefs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    answers_text TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS identity_abyss (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    old_words TEXT NOT NULL,
                    new_words TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS introspection_state (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def set_pending_prompt(self, state: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO introspection_state (key, value, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key)
                DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
                """,
                (self._PENDING_KEY, state, datetime.now().isoformat()),
            )
            conn.commit()

    def clear_pending_prompt(self) -> None:
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM introspection_state WHERE key = ?",
                (self._PENDING_KEY,),
            )
            conn.commit()

    def get_pending_prompt(self) -> str | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT value FROM introspection_state WHERE key = ?",
                (self._PENDING_KEY,),
            ).fetchone()
        return str(row["value"]).strip() if row and row["value"] else None

    def build_sunday_debrief_message(self) -> str:
        weekly_summary = self._build_weekly_snapshot()
        if not weekly_summary:
            return DEBRIEF_PROMPT
        return f"{DEBRIEF_PROMPT}\n\n{weekly_summary}"

    def build_identity_abyss_message(self) -> str:
        return IDENTITY_ABYSS_PROMPT

    def save_sunday_debrief(self, answers_text: str, date_str: str | None = None) -> None:
        clean_text = (answers_text or "").strip()
        if not clean_text:
            clean_text = "(sem resposta)"

        with self._connect() as conn:
            conn.execute(
                "INSERT INTO sunday_debriefs (date, answers_text) VALUES (?, ?)",
                (date_str or datetime.now().strftime("%Y-%m-%d"), clean_text),
            )
            conn.commit()

    def save_identity_abyss(self, answer_text: str, date_str: str | None = None) -> None:
        old_words, new_words = self._extract_identity_words(answer_text)
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO identity_abyss (date, old_words, new_words) VALUES (?, ?, ?)",
                (date_str or datetime.now().strftime("%Y-%m-%d"), old_words, new_words),
            )
            conn.commit()

    def maybe_capture_response(self, user_text: str) -> str | None:
        pending = self.get_pending_prompt()
        if not pending:
            return None

        raw_text = (user_text or "").strip()
        if not raw_text:
            return None
        if self._looks_like_command(raw_text):
            return None

        try:
            if pending == self.STATE_DEBRIEF:
                self.save_sunday_debrief(raw_text)
            elif pending == self.STATE_ABYSS:
                self.save_identity_abyss(raw_text)
            else:
                return None

            self.clear_pending_prompt()
            return "Registado para análise."
        except Exception as exc:
            logger.error("[Introspection] Falha ao guardar resposta: %s", exc, exc_info=True)
            return "Falha ao registar resposta introspectiva."

    def _build_weekly_snapshot(self) -> str:
        try:
            manager = GoalsAndTasksManager(db_path=self.db_path)
            since = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")

            tasks = manager.memory.fetchone(
                "SELECT COUNT(1) AS total FROM tasks WHERE date(created_at) >= date(?)",
                (since,),
            )
            habits = manager.memory.fetchone(
                "SELECT COUNT(1) AS total FROM habits WHERE last_done != '' AND date(last_done) >= date(?)",
                (since,),
            )
            active_goals = manager.memory.fetchone(
                "SELECT COUNT(1) AS total FROM goals WHERE lower(status) = 'active' OR status = ''",
            )

            tasks_total = int(tasks["total"]) if tasks else 0
            habits_total = int(habits["total"]) if habits else 0
            goals_total = int(active_goals["total"]) if active_goals else 0

            return (
                "Resumo rápido da semana:\n"
                f"- Tarefas criadas (7 dias): {tasks_total}\n"
                f"- Hábitos marcados (7 dias): {habits_total}\n"
                f"- Objetivos ativos: {goals_total}"
            )
        except Exception as exc:
            logger.error("[Introspection] Falha ao gerar resumo semanal: %s", exc, exc_info=True)
            return ""

    def _looks_like_command(self, text: str) -> bool:
        normalized = " ".join(text.lower().split())
        if normalized.startswith("/"):
            return True
        command_prefixes = (
            "briefing",
            "vault",
            "cofre",
            "inspect",
            "reset_vault",
            "fomo ",
            "fio",
            "ball knowledge",
            "chama o hitch",
            "parar",
        )
        return any(normalized.startswith(prefix) for prefix in command_prefixes)

    def _extract_identity_words(self, answer_text: str) -> tuple[str, str]:
        text = (answer_text or "").strip()
        if not text:
            return "sem resposta", "sem resposta"

        # Tentativa 1: separadores explícitos entre "eras" e "agora".
        split_match = re.split(r"\bagora\b|->|=>|/", text, maxsplit=1, flags=re.IGNORECASE)
        if len(split_match) == 2:
            old_words = self._first_three_words(split_match[0])
            new_words = self._first_three_words(split_match[1])
            return old_words, new_words

        # Tentativa 2: duas linhas.
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if len(lines) >= 2:
            old_words = self._first_three_words(lines[0])
            new_words = self._first_three_words(lines[1])
            return old_words, new_words

        # Tentativa 3: seis palavras contínuas (3 antigas + 3 atuais).
        words = re.findall(r"[A-Za-zÀ-ÿ0-9'-]+", text)
        if len(words) >= 6:
            old_words = " ".join(words[:3]).lower()
            new_words = " ".join(words[3:6]).lower()
            return old_words, new_words

        # Fallback: guarda no campo antigo e marca atual como não fornecido.
        return self._first_three_words(text), "sem resposta"

    def _first_three_words(self, text: str) -> str:
        words = re.findall(r"[A-Za-zÀ-ÿ0-9'-]+", text)
        if not words:
            return "sem resposta"
        return " ".join(words[:3]).lower()


def trigger_sunday_debrief(db_path: str = "data/eliane_memory.db") -> str:
    """
    Gera a pergunta do Debrief de Domingo e marca estado pendente
    para capturar a resposta seguinte no intercetor.
    """
    engine = IntrospectionEngine(db_path=db_path)
    message = engine.build_sunday_debrief_message()
    engine.set_pending_prompt(IntrospectionEngine.STATE_DEBRIEF)
    return message


def trigger_identity_abyss(db_path: str = "data/eliane_memory.db") -> str:
    """
    Gera a pergunta do Abismo de Identidade e marca estado pendente
    para capturar a resposta seguinte no intercetor.
    """
    engine = IntrospectionEngine(db_path=db_path)
    message = engine.build_identity_abyss_message()
    engine.set_pending_prompt(IntrospectionEngine.STATE_ABYSS)
    return message

