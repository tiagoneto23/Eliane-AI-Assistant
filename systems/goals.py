import logging
from datetime import datetime

from systems.db_manager import SQLiteMemory

logger = logging.getLogger(__name__)


class GoalsAndTasksManager:
    def __init__(self, db_path: str = "data/eliane_memory.db", memory: SQLiteMemory | None = None):
        self.memory = memory or SQLiteMemory(db_path)
        self.goals_file = "data/goals.json"  # Compatibilidade com código legado.

    # --- LEITURA ---
    def list_all(self):
        goals = [row["name"] for row in self.memory.fetchall("SELECT name FROM goals ORDER BY id")]
        tasks = [row["item"] for row in self.memory.fetchall("SELECT item FROM tasks ORDER BY id")]
        habits = self.memory.fetchall("SELECT name, streak FROM habits ORDER BY id")

        if not goals and not tasks and not habits:
            return "📋 *ESTADO ATUAL:* Tudo limpo! Nada planeado."

        msg = "📋 *ESTADO ATUAL:*\n"
        
        if goals:
            msg += "\n🎯 *Objetivos:*\n" + "\n".join([f"- {g}" for g in goals])
        
        if tasks:
            msg += "\n\n📝 *Tarefas:*\n" + "\n".join([f"- {t}" for t in tasks])
        
        if habits:
            msg += "\n\n🔄 *Hábitos:*\n"
            for h in habits:
                msg += f"- {h['name']} (Streak: {h['streak']})\n"
        
        return msg.strip()

    # --- ESCRITA ---
    def add_goal(self, goal):
        normalized_goal = (goal or "").strip()
        if not normalized_goal:
            return "❌ Indica um objetivo válido."

        exists = self.memory.fetchone(
            "SELECT id FROM goals WHERE lower(name) = lower(?)",
            (normalized_goal,),
        )
        if not exists:
            self.memory.execute(
                """
                INSERT INTO goals (name, description, deadline, status, created_at)
                VALUES (?, '', '', 'active', ?)
                """,
                (normalized_goal, datetime.now().isoformat()),
            )
            return f"Objetivo '{normalized_goal}' adicionado."
        return "Já tinhas esse objetivo."

    def add_daily_task(self, task):
        normalized_task = (task or "").strip()
        if not normalized_task:
            return "❌ Indica uma tarefa válida."
        self.memory.execute("INSERT INTO tasks (item) VALUES (?)", (normalized_task,))
        return f"Tarefa '{normalized_task}' adicionada."

    def check_habit(self, habit_name):
        target = (habit_name or "").strip()
        if not target:
            return "❌ Indica o hábito que queres marcar."

        found = self.memory.fetchone(
            "SELECT id, name, streak FROM habits WHERE lower(name) LIKE ? ORDER BY id LIMIT 1",
            (f"%{target.lower()}%",),
        )

        today = datetime.now().date().isoformat()
        if found:
            new_streak = int(found["streak"]) + 1
            self.memory.execute(
                "UPDATE habits SET streak = ?, last_done = ? WHERE id = ?",
                (new_streak, today, found["id"]),
            )
            return f"Hábito '{found['name']}' marcado! Streak atualizada."

        self.memory.execute(
            "INSERT INTO habits (name, linked_goal, streak, last_done) VALUES (?, '', 1, ?)",
            (target, today),
        )
        return f"Hábito '{target}' marcado! Streak atualizada."

    # --- APAGAR INTELIGENTE (A CORREÇÃO) ---
    def smart_delete(self, keyword):
        """
        Procura em TODAS as listas (Goals, Tasks, Habits).
        Remove o primeiro match parcial que encontrar.
        Case Insensitive.
        """
        key = (keyword or "").lower().strip()
        if not key:
            return "❌ Diz o que queres apagar."

        task = self.memory.fetchone(
            "SELECT id, item FROM tasks WHERE lower(item) LIKE ? ORDER BY id LIMIT 1",
            (f"%{key}%",),
        )
        if task:
            self.memory.execute("DELETE FROM tasks WHERE id = ?", (task["id"],))
            return f"🗑️ Tarefa apagada: '{task['item']}'"

        goal = self.memory.fetchone(
            "SELECT id, name FROM goals WHERE lower(name) LIKE ? ORDER BY id LIMIT 1",
            (f"%{key}%",),
        )
        if goal:
            self.memory.execute("DELETE FROM goals WHERE id = ?", (goal["id"],))
            return f"🗑️ Objetivo apagado: '{goal['name']}'"

        habit = self.memory.fetchone(
            "SELECT id, name FROM habits WHERE lower(name) LIKE ? ORDER BY id LIMIT 1",
            (f"%{key}%",),
        )
        if habit:
            self.memory.execute("DELETE FROM habits WHERE id = ?", (habit["id"],))
            return f"🗑️ Hábito apagado: '{habit['name']}'"
        
        return f"❌ Não encontrei nada parecido com '{keyword}' nas tuas listas."

    # Compatibilidade para módulos antigos que esperam _load(goals_file).
    def _load(self, _filepath=None):
        rows = self.memory.fetchall(
            "SELECT name, description, deadline, status, created_at FROM goals ORDER BY id"
        )
        return [
            {
                "name": row["name"],
                "description": row["description"],
                "deadline": row["deadline"],
                "status": row["status"],
                "created_at": row["created_at"],
            }
            for row in rows
        ]
