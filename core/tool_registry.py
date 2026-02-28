import logging
from datetime import datetime, timedelta

from pydantic import BaseModel, ValidationError, model_validator

from systems.db_manager import SQLiteMemory

# ConfiguraÃ§Ã£o de Logs
logger = logging.getLogger(__name__)

# --- IMPORTAÃ‡ÃƒO SEGURA DOS SISTEMAS ---
try:
    from systems.moodboard_engine import MoodboardEngine
except ImportError:
    MoodboardEngine = None

try:
    from systems.goals import GoalsAndTasksManager
except ImportError:
    GoalsAndTasksManager = None

try:
    from systems.calendar_driver import CalendarDriver
except ImportError:
    CalendarDriver = None

try:
    from systems.study import StudyEngine
except ImportError:
    StudyEngine = None


class DeleteArgs(BaseModel):
    item_description: str | None = None
    item: str | None = None
    objective: str | None = None
    goal_name: str | None = None

    @model_validator(mode="after")
    def ensure_target(self):
        if not any([self.item_description, self.item, self.objective, self.goal_name]):
            raise ValueError("Preciso de um alvo para apagar (item_description/item/objective/goal_name).")
        return self

    @property
    def target(self) -> str:
        return (
            self.item_description
            or self.item
            or self.objective
            or self.goal_name
            or ""
        ).strip()


class ScheduleArgs(BaseModel):
    subject: str
    date: str

    @model_validator(mode="after")
    def validate_date(self):
        if not self.subject.strip():
            raise ValueError("O subject nÃ£o pode estar vazio.")
        try:
            # Tenta converter a data para garantir que estÃ¡ perfeita
            datetime.strptime(self.date.strip(), "%Y-%m-%d %H:%M")
        except ValueError:
            raise ValueError("Data invÃ¡lida. Tens de usar OBRIGATORIAMENTE o formato YYYY-MM-DD HH:MM (ex: 2026-05-10 14:00).")
        return self


class AddGoalArgs(BaseModel):
    item: str | None = None
    goal_name: str | None = None

    @model_validator(mode="after")
    def ensure_goal_or_item(self):
        if not any([self.item, self.goal_name]):
            raise ValueError("Preciso de 'item' ou 'goal_name'.")
        return self

    @property
    def value(self) -> str:
        return (self.item or self.goal_name or "").strip()


class HabitArgs(BaseModel):
    habit_name: str

    @model_validator(mode="after")
    def ensure_habit(self):
        if not self.habit_name.strip():
            raise ValueError("habit_name nÃ£o pode estar vazio.")
        return self


class StudyLogArgs(BaseModel):
    subject: str
    duration: int = 30

    @model_validator(mode="after")
    def ensure_subject(self):
        if not self.subject.strip():
            raise ValueError("subject nÃ£o pode estar vazio.")
        return self


class ToolRegistry:
    def __init__(self, db_path: str = "data/eliane_memory.db", memory: SQLiteMemory | None = None):
        self.memory = memory or SQLiteMemory(db_path)

        # Inicializa os sistemas
        self.moodboard = MoodboardEngine() if MoodboardEngine else None
        self.goals = GoalsAndTasksManager(memory=self.memory) if GoalsAndTasksManager else None
        self.calendar = CalendarDriver() if CalendarDriver else None
        self.study = StudyEngine(memory=self.memory) if StudyEngine else None
        try:
            from systems.fomo_radar import FomoRadar

            self.fomo = FomoRadar()
        except ImportError as e:
            logger.warning("FomoRadar nao disponivel: %s", e)
            self.fomo = None
        except Exception as e:
            logger.error("Erro ao inicializar FomoRadar: %s", e, exc_info=True)
            self.fomo = None

    def get_schemas(self):
        """
        O Menu Oficial para a IA.
        """
        return [
            # --- 1. APAGAR / REMOVER ---
            {
                "type": "function",
                "function": {
                    "name": "delete_item_tool",
                    "description": "Apagar ou remover um objetivo, tarefa, hÃ¡bito ou evento da agenda.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "item_description": {"type": "string", "description": "O nome do que Ã© para apagar."}
                        },
                        "required": ["item_description"]
                    }
                }
            },
            # --- 2. LEITURA DE DADOS ---
            {
                "type": "function",
                "function": {
                    "name": "get_goals_tool",
                    "description": "Ver lista de objetivos, metas e hÃ¡bitos.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_events_tool",
                    "description": "Ver agenda e eventos do calendÃ¡rio.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_study_plan_tool",
                    "description": "Ver prÃ³xima revisÃ£o de estudo.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            # --- 3. CRIAÃ‡ÃƒO / ESCRITA ---
            {
                "type": "function",
                "function": {
                    "name": "add_task_tool",
                    "description": "Adicionar tarefa ou meta.",
                    "parameters": {
                        "type": "object",
                        "properties": {"item": {"type": "string"}},
                        "required": ["item"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "schedule_exam_tool",
                    "description": "Agendar exames/eventos com data.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "subject": {"type": "string"}, 
                            "date": {"type": "string", "description": "YYYY-MM-DD HH:MM"}
                        },
                        "required": ["subject", "date"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "check_habit_tool",
                    "description": "Marcar hÃ¡bito como feito.",
                    "parameters": {
                        "type": "object",
                        "properties": {"habit_name": {"type": "string"}},
                        "required": ["habit_name"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "log_study_tool",
                    "description": "Registar sessÃ£o de estudo com duraÃ§Ã£o.",
                    "parameters": {
                        "type": "object",
                        "properties": {"subject": {"type": "string"}, "duration": {"type": "integer"}},
                        "required": ["subject"]
                    }
                }
            },
            # --- 4. VISUAL ---
            {
                "type": "function",
                "function": {
                    "name": "moodboard_tool",
                    "description": "Gerar imagem moodboard.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "fomo_radar_tool",
                    "description": (
                        "Activa o radar de eventos e oportunidades em Lisboa e Covilha. "
                        "Usar quando o utilizador pede para procurar eventos, oportunidades, "
                        "o que ha para fazer, nao quero perder nada, corre o radar, "
                        "ou qualquer variante dessas frases."
                    ),
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            }
        ]

    def _validation_error(self, tool_name: str, exc: ValidationError) -> str:
        details = []
        for err in exc.errors():
            loc = ".".join(str(part) for part in err.get("loc", []))
            msg = err.get("msg", "erro de validaÃ§Ã£o")
            details.append(f"{loc}: {msg}" if loc else msg)
        detail_text = "; ".join(details)
        return f"âŒ Argumentos invÃ¡lidos para '{tool_name}': {detail_text}"

    def execute(self, tool_name_raw, args):
        """
        O CÃ©rebro Executor.
        Processa o pedido e encaminha para o sistema correto.
        """
        tool_name = (tool_name_raw or "").strip().lower()
        payload = args if isinstance(args, dict) else {}

        logger.info("âš™ï¸ [TOOL EXEC] Pedido='%s' | Args=%s", tool_name, payload)

        delete_aliases = [
            "delete_item_tool", "remove_item", "delete_task", "delete_goal",
            "delete_objective_tool", "remove_objective", "apagar_item",
            "delete_objective", "remove_goal_tool"
        ]

        try:
            if tool_name == "fomo_radar_tool":
                if not self.fomo:
                    return "Erro: FOMO Radar offline."
                return self.fomo.run_patrol()

            # ==================================================================
            # 1. APAGAR / REMOVER (LÃ“GICA UNIFICADA)
            # ==================================================================
            if tool_name in delete_aliases:
                try:
                    parsed = DeleteArgs(**payload)
                except ValidationError as exc:
                    return self._validation_error(tool_name, exc)

                target = parsed.target
                msg = []

                # A. Tenta apagar da Agenda
                if self.calendar:
                    try:
                        res = self.calendar.delete_event(target)
                        if "apagado" in res.lower() or "sucesso" in res.lower():
                            msg.append(f"Calendar: {res}")
                    except Exception:
                        pass

                # B. Tenta apagar das Metas/Tarefas
                if self.goals:
                    if hasattr(self.goals, "smart_delete"):
                        res_goals = self.goals.smart_delete(target)
                        msg.append(f"DB: {res_goals}")
                    elif hasattr(self.goals, "remove_item"):
                        res_goals = self.goals.remove_item(target, "task")
                        msg.append(f"DB (Legacy): {res_goals}")

                if not msg:
                    return f"âš ï¸ Procurei por '{target}' na agenda e nas listas, mas nÃ£o encontrei nada para apagar."

                return " | ".join(msg)

            # ==================================================================
            # 2. LISTAR (GET)
            # ==================================================================
            if tool_name in ["get_goals_tool", "get_objectives_tool", "list_goals", "ver_metas", "check_status"]:
                if not self.goals:
                    return "âŒ Erro: DB Metas Offline."
                return self.goals.list_all()

            if tool_name in ["get_events_tool", "get_agenda_tool", "check_calendar", "ver_agenda"]:
                if not self.calendar:
                    return "âŒ Erro: CalendÃ¡rio Offline."
                return self.calendar.get_upcoming_events()

            if tool_name in ["get_study_plan_tool", "next_review_tool", "study_next_review"]:
                if not self.study:
                    return "âŒ Erro: Sistema de Estudo Offline."
                return self.study.get_next_review()

            # ==================================================================
            # 3. CRIAR / AGENDAR (POST)
            # ==================================================================
            if tool_name in ["add_task_tool", "create_task", "add_todo", "add_goal_tool"]:
                try:
                    parsed = AddGoalArgs(**payload)
                except ValidationError as exc:
                    return self._validation_error(tool_name, exc)
                if not self.goals:
                    return "âŒ Erro: DB Metas Offline."

                item = parsed.value
                if "goal" in tool_name:
                    return self.goals.add_goal(item)
                return self.goals.add_daily_task(item)

            if tool_name in ["check_habit_tool", "complete_habit"]:
                try:
                    parsed = HabitArgs(**payload)
                except ValidationError as exc:
                    return self._validation_error(tool_name, exc)
                if not self.goals:
                    return "âŒ Erro: DB Metas Offline."
                return self.goals.check_habit(parsed.habit_name)

            if tool_name in ["schedule_exam_tool", "add_exam", "create_event"]:
                try:
                    parsed = ScheduleArgs(**payload)
                except ValidationError as exc:
                    return self._validation_error(tool_name, exc)
                
                # Converter data e preparar motor de repetiÃ§Ã£o
                exam_datetime = datetime.strptime(parsed.date.strip(), "%Y-%m-%d %H:%M")
                hoje = datetime.now()
                revisoes_criadas = []
                
                # Motor de RepetiÃ§Ã£o EspaÃ§ada Elite
                intervalos = [
                    (30, "Mapeamento Geral e Resumos"),
                    (21, "RevisÃ£o Profunda (Fechar Lacunas)"),
                    (14, "PrÃ¡tica Intensiva (ExercÃ­cios/Flashcards)"),
                    (7, "SimulaÃ§Ã£o Real de Exame (Cronometrado)"),
                    (3, "RevisÃ£o SÃ“ de Erros Frequentes"),
                    (1, "RevisÃ£o Leve e Descanso Mental")
                ]
                
                # Injetar o plano de estudo na DB de tarefas
                for dias, tipo in intervalos:
                    data_revisao = exam_datetime - timedelta(days=dias)
                    # SÃ³ cria a tarefa se a data for no futuro
                    if data_revisao > hoje:
                        data_str = data_revisao.strftime("%Y-%m-%d")
                        nome_tarefa = f"[{data_str}] ðŸ§  Estudo {parsed.subject}: {tipo}"
                        
                        if self.goals:
                            self.goals.add_daily_task(nome_tarefa)
                        revisoes_criadas.append(f"- {data_str}: {tipo}")

                # FALLBACK: Grava o dia D do exame tambÃ©m na base de dados SQLite
                if self.goals:
                    data_exame_str = exam_datetime.strftime("%Y-%m-%d")
                    self.goals.add_daily_task(f"[{data_exame_str}] ðŸš¨ DIA DE EXAME: {parsed.subject}")

                # Agendar no CalendÃ¡rio
                msg_cal = ""
                if self.calendar:
                    try:
                        msg_cal = self.calendar.create_event(f"ðŸš¨ EXAME: {parsed.subject}", parsed.date)
                    except Exception as e:
                        msg_cal = f"âš ï¸ Erro no CalendÃ¡rio: {e}"
                else:
                    msg_cal = "âš ï¸ CalendÃ¡rio Offline."

                # Construir a resposta para a IA
                resposta = f"âœ… Exame de '{parsed.subject}' marcado para {parsed.date}.\n{msg_cal}\n"
                if revisoes_criadas:
                    resposta += "\nðŸŽ¯ Plano de Batalha (RepetiÃ§Ã£o EspaÃ§ada Elite) ativado na DB:\n" + "\n".join(revisoes_criadas)
                
                return resposta

            if tool_name in ["log_study_tool", "schedule_study_tool"]:
                try:
                    parsed = StudyLogArgs(**payload)
                except ValidationError as exc:
                    return self._validation_error(tool_name, exc)
                if not self.study:
                    return "âŒ Erro: Sistema de Estudo Offline."
                text, _ = self.study.schedule_study_session(parsed.subject, parsed.duration)
                return text

            # ==================================================================
            # 4. MOODBOARD
            # ==================================================================
            if tool_name in ["moodboard_tool", "generate_image"]:
                if not self.moodboard:
                    return "âŒ Erro: Moodboard Offline."
                path, msg = self.moodboard.generate_morning_collage()
                return f"IMAGE_PATH::{path}" if path else msg

            # ==================================================================
            # FALLBACK
            # ==================================================================
            logger.warning("âš ï¸ Tool nÃ£o reconhecida: %s", tool_name)
            return f"âŒ Erro TÃ©cnico: Ferramenta '{tool_name}' nÃ£o mapeada."

        except Exception as e:
            logger.error("ðŸ”¥ Erro CrÃ­tico ToolRegistry: %s", e, exc_info=True)
            return f"âŒ Erro Interno: {e}"

