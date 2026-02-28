from datetime import datetime, timedelta

from systems.db_manager import SQLiteMemory


class StudyEngine:
    def __init__(self, db_path: str = "data/eliane_memory.db", memory: SQLiteMemory | None = None):
        self.memory = memory or SQLiteMemory(db_path)

    def schedule_study_session(self, subject: str, duration: int) -> tuple:
        normalized_subject = (subject or "").strip()
        if not normalized_subject:
            return "❌ Indica a disciplina.", ""

        now = datetime.now()
        next_review = now + timedelta(days=1)  # Spaced Repetition Simples (Dia seguinte)

        self.memory.execute(
            """
            INSERT INTO study_sessions (subject, duration, date, next_review, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (normalized_subject, int(duration or 0), now.isoformat(), next_review.isoformat(), "scheduled"),
        )
        return f"📚 Sessão de {normalized_subject} ({duration}min) registada.", next_review.strftime("%Y-%m-%d")

    def get_next_review(self) -> str:
        row = self.memory.fetchone(
            "SELECT subject, next_review FROM study_sessions ORDER BY next_review ASC LIMIT 1"
        )
        if not row:
            return "Nada pendente para estudar."

        dt = datetime.fromisoformat(row["next_review"])
        return f"📚 Próxima Revisão: {row['subject']} em {dt.strftime('%d/%m às %H:%M')}"
