import json
import logging
import os
import sqlite3
from typing import Any

from dotenv import load_dotenv
from core.database import get_db_client

logger = logging.getLogger(__name__)
load_dotenv()


class SQLiteMemory:
    def __init__(self, db_path: str = "data/eliane_memory.db"):
        # Mantem o parametro por retrocompatibilidade, mas a conexao e centralizada
        # em core.database.get_db_client (Turso Cloud com fallback local).
        self.db_path = db_path
        self._initialize()
        self._migrate_legacy_json_if_needed()

    def _connect(self) -> sqlite3.Connection:
        # Centraliza no conector hibrido (Turso remoto ou fallback local).
        conn = get_db_client()
        try:
            conn.row_factory = sqlite3.Row
        except Exception:
            pass
        return conn

    def _initialize(self) -> None:
        schema_statements = [
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT DEFAULT '',
                deadline TEXT DEFAULT '',
                status TEXT DEFAULT 'active',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS habits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                linked_goal TEXT DEFAULT '',
                streak INTEGER NOT NULL DEFAULT 0,
                last_done TEXT DEFAULT ''
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS study_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject TEXT NOT NULL,
                duration INTEGER NOT NULL DEFAULT 0,
                date TEXT NOT NULL,
                next_review TEXT NOT NULL,
                status TEXT DEFAULT 'scheduled'
            );
            """,
        ]

        with self._connect() as conn:
            for statement in schema_statements:
                conn.execute(statement)
            conn.commit()

    def execute(self, query: str, params: tuple[Any, ...] = ()) -> int:
        with self._connect() as conn:
            cursor = conn.execute(query, params)
            conn.commit()
            return cursor.rowcount

    def fetchone(self, query: str, params: tuple[Any, ...] = ()) -> sqlite3.Row | None:
        with self._connect() as conn:
            return conn.execute(query, params).fetchone()

    def fetchall(self, query: str, params: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
        with self._connect() as conn:
            return conn.execute(query, params).fetchall()

    def _table_is_empty(self, table_name: str) -> bool:
        row = self.fetchone(f"SELECT COUNT(*) AS total FROM {table_name}")
        return not row or row[0] == 0

    def _safe_read_json(self, path: str, fallback: Any) -> Any:
        if not os.path.exists(path):
            return fallback
        try:
            with open(path, "r", encoding="utf-8") as file:
                return json.load(file)
        except Exception:
            logger.warning("Falha ao ler JSON legado: %s", path)
            return fallback

    def _migrate_legacy_json_if_needed(self) -> None:
        try:
            self._migrate_goals()
            self._migrate_tasks()
            self._migrate_habits()
            self._migrate_study_sessions()
        except Exception as exc:
            logger.error("Erro na migração JSON -> SQLite: %s", exc, exc_info=True)

    def _migrate_goals(self) -> None:
        if not self._table_is_empty("goals"):
            return

        goals_json = self._safe_read_json("data/goals.json", [])
        user_goals = self._safe_read_json("user_goals.json", {"goals": []})

        candidates: list[dict[str, Any]] = []
        if isinstance(goals_json, list):
            for item in goals_json:
                if isinstance(item, dict):
                    candidates.append(item)

        if isinstance(user_goals, dict):
            for goal in user_goals.get("goals", []):
                if isinstance(goal, dict):
                    candidates.append(goal)
                elif isinstance(goal, str):
                    candidates.append({"name": goal})

        with self._connect() as conn:
            for goal in candidates:
                name = str(goal.get("name", "")).strip()
                if not name:
                    continue
                conn.execute(
                    """
                    INSERT OR IGNORE INTO goals (name, description, deadline, status, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        name,
                        str(goal.get("description", "")),
                        str(goal.get("deadline", "")),
                        str(goal.get("status", "active")),
                        str(goal.get("created_at", "")) or "1970-01-01T00:00:00",
                    ),
                )
            conn.commit()

    def _migrate_tasks(self) -> None:
        if not self._table_is_empty("tasks"):
            return

        tasks_json = self._safe_read_json("data/tasks.json", [])
        daily_tasks_json = self._safe_read_json("data/daily_tasks.json", [])
        user_goals = self._safe_read_json("user_goals.json", {"tasks": []})

        candidates: list[str] = []
        for source in [tasks_json, daily_tasks_json]:
            if isinstance(source, list):
                for item in source:
                    if isinstance(item, str):
                        candidates.append(item)
                    elif isinstance(item, dict) and item.get("name"):
                        candidates.append(str(item["name"]))

        if isinstance(user_goals, dict):
            for task in user_goals.get("tasks", []):
                if isinstance(task, str):
                    candidates.append(task)
                elif isinstance(task, dict) and task.get("name"):
                    candidates.append(str(task["name"]))

        with self._connect() as conn:
            for task in candidates:
                normalized = task.strip()
                if not normalized:
                    continue
                conn.execute("INSERT INTO tasks (item) VALUES (?)", (normalized,))
            conn.commit()

    def _migrate_habits(self) -> None:
        if not self._table_is_empty("habits"):
            return

        habits_json = self._safe_read_json("data/habits.json", [])
        user_goals = self._safe_read_json("user_goals.json", {"habits": []})

        candidates: list[dict[str, Any]] = []
        if isinstance(habits_json, list):
            for item in habits_json:
                if isinstance(item, dict):
                    candidates.append(item)
                elif isinstance(item, str):
                    candidates.append({"name": item, "streak": 0, "linked_goal": "", "last_done": ""})

        if isinstance(user_goals, dict):
            for item in user_goals.get("habits", []):
                if isinstance(item, dict):
                    candidates.append(item)
                elif isinstance(item, str):
                    candidates.append({"name": item, "streak": 0, "linked_goal": "", "last_done": ""})

        with self._connect() as conn:
            for habit in candidates:
                name = str(habit.get("name", "")).strip()
                if not name:
                    continue
                streak = int(habit.get("streak", 0) or 0)
                conn.execute(
                    """
                    INSERT OR IGNORE INTO habits (name, linked_goal, streak, last_done)
                    VALUES (?, ?, ?, ?)
                    """,
                    (name, str(habit.get("linked_goal", "")), streak, str(habit.get("last_done", ""))),
                )
            conn.commit()

    def _migrate_study_sessions(self) -> None:
        if not self._table_is_empty("study_sessions"):
            return

        sessions_json = self._safe_read_json("data/study_sessions.json", [])
        if not isinstance(sessions_json, list):
            return

        with self._connect() as conn:
            for session in sessions_json:
                if not isinstance(session, dict):
                    continue
                subject = str(session.get("subject", "")).strip()
                if not subject:
                    continue
                conn.execute(
                    """
                    INSERT INTO study_sessions (subject, duration, date, next_review, status)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        subject,
                        int(session.get("duration", 0) or 0),
                        str(session.get("date", "")) or "1970-01-01T00:00:00",
                        str(session.get("next_review", "")) or "1970-01-02T00:00:00",
                        str(session.get("status", "scheduled")),
                    ),
                )
            conn.commit()
