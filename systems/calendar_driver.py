import os
import logging
import datetime
from google.oauth2 import service_account
from googleapiclient.discovery import build

# Configuração de Logs
logger = logging.getLogger(__name__)

class CalendarDriver:
    def __init__(self):
        self.service = None
        self.calendar_id = os.getenv("GOOGLE_CALENDAR_ID", "primary") # Permite mudar o alvo
        self.connect()

    def connect(self):
        """
        Conecta usando Service Account (Ideal para Render/Servidores).
        Não abre browser.
        """
        try:
            # Verifica se o ficheiro existe (criado pelo main.py)
            if not os.path.exists("credentials.json"):
                logger.error("❌ [CALENDAR] Arquivo credentials.json não encontrado.")
                return

            logger.info("🔄 [CALENDAR] Tentando autenticar com Service Account...")
            
            # Carrega credenciais com o escopo correto
            creds = service_account.Credentials.from_service_account_file(
                "credentials.json",
                scopes=['https://www.googleapis.com/auth/calendar']
            )

            self.service = build('calendar', 'v3', credentials=creds)
            logger.info("✅ [CALENDAR] Conectado com sucesso.")

        except Exception as e:
            logger.critical(f"❌ [CALENDAR] Falha crítica na autenticação: {e}", exc_info=True)
            self.service = None

    def create_event(self, summary: str, date_str: str) -> str:
        """Cria um evento. Retorna mensagem de sucesso ou erro detalhado."""
        if not self.service:
            # Tenta reconectar se caiu
            self.connect()
            if not self.service: return "❌ Erro: Calendário desconectado (Verifica logs do Render)."

        # --- PARSING DE DATA ROBUSTO ---
        dt_obj = None
        try:
            # 1. Tenta formato com hora (YYYY-MM-DD HH:MM)
            dt_obj = datetime.datetime.strptime(date_str, "%Y-%m-%d %H:%M")
        except ValueError:
            try:
                # 2. Tenta formato ISO (YYYY-MM-DDTHH:MM:SS)
                dt_obj = datetime.datetime.fromisoformat(date_str)
            except ValueError:
                try:
                    # 3. Tenta só Data (YYYY-MM-DD) -> Define para 09:00
                    dt_temp = datetime.datetime.strptime(date_str, "%Y-%m-%d")
                    dt_obj = dt_temp.replace(hour=9, minute=0)
                except ValueError:
                    logger.warning(f"⚠️ [CALENDAR] Formato de data inválido recebido: {date_str}")
                    return f"❌ Erro de Data: Não percebi '{date_str}'. Usa YYYY-MM-DD HH:MM."

        # --- CRIAÇÃO DO EVENTO ---
        try:
            event_body = {
                "summary": summary,
                "start": {
                    "dateTime": dt_obj.isoformat(),
                    "timeZone": "Europe/Lisbon"
                },
                "end": {
                    "dateTime": (dt_obj + datetime.timedelta(hours=1)).isoformat(),
                    "timeZone": "Europe/Lisbon"
                }
            }
            
            self.service.events().insert(calendarId=self.calendar_id, body=event_body).execute()
            logger.info(f"✅ [CALENDAR] Evento criado: {summary} em {date_str}")
            return f"✅ Agendado: **{summary}**\n📅 {dt_obj.strftime('%d/%m/%Y às %H:%M')}"

        except Exception as e:
            logger.error(f"❌ [CALENDAR] Erro API ao criar evento: {e}", exc_info=True)
            return f"❌ Erro Google: {str(e)}"

    def get_upcoming_events(self) -> str:
        """Lê os próximos 10 eventos."""
        if not self.service:
            self.connect()
            if not self.service: return "❌ Erro: Calendário Offline."

        try:
            now = datetime.datetime.utcnow().isoformat() + 'Z'
            
            events_result = self.service.events().list(
                calendarId=self.calendar_id,
                timeMin=now,
                maxResults=10,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])

            if not events:
                return "📅 Agenda limpa para os próximos tempos."

            msg = "📅 **Agenda Futura:**\n"
            for event in events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                # Limpeza visual da data
                clean_date = start.replace('T', ' ')[:16] 
                summary = event.get('summary', '(Sem Título)')
                msg += f"• `{clean_date}`: {summary}\n"
            
            return msg

        except Exception as e:
            logger.error(f"❌ [CALENDAR] Erro ao ler eventos: {e}", exc_info=True)
            return "❌ Erro ao ler a agenda."

    def delete_event(self, keyword):
        # Implementação segura: só apaga se encontrar match exato ou implementação futura
        return "⚠️ Função de apagar desativada por segurança (Fase de Testes)."
