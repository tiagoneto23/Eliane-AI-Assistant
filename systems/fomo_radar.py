"""
fomo_radar.py ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â OSINT Radar de Oportunidades (NÃƒÆ’Ã‚Â­vel 4.3: Patrulhas Ligeira/Pesada & Zero Trust)
Arquitectura:
  1. Explorador Focal: ~50 varreduras Gemini 3 Pro c/ modos Ligeiro (DiÃƒÆ’Ã‚Â¡rio) e Pesado (Semanal).
  2. Rate Limiter: respeita 25 RPM / 250 RPD automaticamente. ProteÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o contra 503 Overload.
  3. Tribunal de Lotes: Auditoria CrewAI c/ arrefecimento tÃƒÆ’Ã‚Â¡tico (Hydra Guard).
  4. Cofre SQLite v2: cidade + categoria + notificado + hash semÃƒÆ’Ã‚Â¢ntico (Escudo de ColisÃƒÆ’Ã‚Â£o).
  5. Motor Cronos: Lembretes automÃƒÆ’Ã‚Â¡ticos para eventos do cofre a 7 dias.
  6. NotificaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Âµes WhatsApp (Twilio): Pings de inÃƒÆ’Ã‚Â­cio/fim de patrulha.
"""

import json
import logging
import os
import re
import time
import sqlite3
import hashlib
from collections import deque
from datetime import datetime
from typing import List, Dict, Any, Optional

import dateparser
from dotenv import load_dotenv
from twilio.rest import Client
from core.database import get_db_client

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s'
)

os.environ.setdefault("OTEL_SDK_DISABLED", "true")
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")

try:
    from google import genai
    from google.genai import types
except ImportError as exc:
    logging.error("Erro: pip install google-genai (%s)", exc)
    genai = None
    types = None

try:
    from systems.hydra_manager import get_llm, hydra_rotator
except Exception:
    def get_llm(): return None
    class _Fallback:
        def blacklist_current_key(self, reason: str = 'unknown'): pass
        def track_provider_error(self, error_msg: str):
            return {"action": "retry_same_key", "provider": "fallback"}
    hydra_rotator = _Fallback()

try:
    from crewai import Agent, Task, Crew, Process
    from crewai_tools import ScrapeWebsiteTool
except Exception as exc:
    logging.error('[FomoRadar] CrewAI indisponÃƒÆ’Ã‚Â­vel: %s', exc)
    Agent = Task = Crew = Process = None
    ScrapeWebsiteTool = None

# ---------------------------------------------------------------------------
# ConfiguraÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o WhatsApp (Twilio) (NotificaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Âµes Push)
# ---------------------------------------------------------------------------
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_NUMBER = os.getenv("TWILIO_NUMBER", "")
DEFAULT_WHATSAPP_TO = os.getenv("MY_PHONE_NUMBER", "")
WHATSAPP_MAX_CHARS = 1400

# ---------------------------------------------------------------------------
# Limites de API Gemini 3 Pro
# ---------------------------------------------------------------------------
GEMINI_RPM_LIMIT = 25    # requests por minuto
GEMINI_RPD_LIMIT = 250   # requests por dia
RPD_COUNTER_FILE = "data/gemini_rpd_counter.json"

# ---------------------------------------------------------------------------
# Perfil TÃƒÆ’Ã‚Â¡tico Enriquecido
# ---------------------------------------------------------------------------
USER_PROFILE = '''
Jovem portuguÃƒÆ’Ã‚Âªs entre Lisboa, Almada (margem sul) e CovilhÃƒÆ’Ã‚Â£.
PENSAMENTO: Debates pÃƒÆ’Ã‚Âºblicos, filosofia (estoicismo, polÃƒÆ’Ã‚Â­tica, teologia), palestras acadÃƒÆ’Ã‚Â©micas, clubes do livro.
DESPORTO: Basquetebol (NBA, Pick-up 3x3), futebol, MMA/Artes Marciais, futsal, surf.
MÃƒÆ’Ã…Â¡SICA & CULTURA: Hip-hop, rap, graffiti, arte urbana, fotografia analÃƒÆ’Ã‚Â³gica, danÃƒÆ’Ã‚Â§a, spoken word.
TECH: Hackathons, meetups, startups, pitch competitions, IA/ML, beta testing, freelance.
VOLUNTARIADO: Erasmus+, mentorias, programas municipais Lisboa/Almada/CovilhÃƒÆ’Ã‚Â£, AIESEC, WWOOF.
BENEFÃƒÆ’Ã‚ÂCIOS: Porta 65, CartÃƒÆ’Ã‚Â£o Jovem, Fundo Ambiental, CartÃƒÆ’Ã‚Â£o Lisboa, BIP/ZIP.
LIFESTYLE: Rooftops, mercados vintage, vinil, pet-friendly, praias fluviais, trilhos.
DINHEIRO EXTRA: Estudos pagos, testes utilizador, focus groups, figuraÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o, mystery shopper,
  anotaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o dados IA, torneios prize pool, arbitragem bilhetes, freelance tech.
'''

class FomoRadar:
    DB_PATH = 'data/fomo_radar.db'

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._scrape_tool = ScrapeWebsiteTool() if ScrapeWebsiteTool else None
        self._init_db()
        self._rpm_window: deque = deque()

    # -----------------------------------------------------------------------
    # RATE LIMITER: 25 RPM + 250 RPD
    # -----------------------------------------------------------------------
    def _load_rpd_counter(self) -> Dict:
        hoje = datetime.now().strftime('%Y-%m-%d')
        try:
            with open(RPD_COUNTER_FILE, 'r') as f:
                data = json.load(f)
            if data.get('date') != hoje:
                return {'date': hoje, 'count': 0}
            return data
        except (FileNotFoundError, json.JSONDecodeError):
            return {'date': hoje, 'count': 0}

    def _save_rpd_counter(self, data: Dict):
        os.makedirs('data', exist_ok=True)
        with open(RPD_COUNTER_FILE, 'w') as f:
            json.dump(data, f)

    def _rate_limit_wait(self) -> bool:
        rpd = self._load_rpd_counter()
        if rpd['count'] >= GEMINI_RPD_LIMIT:
            self.logger.warning(f"[RateLimit] OrÃƒÆ’Ã‚Â§amento diÃƒÆ’Ã‚Â¡rio esgotado ({rpd['count']}/{GEMINI_RPD_LIMIT} RPD). A patrulha continua amanhÃƒÆ’Ã‚Â£.")
            return False

        now = time.time()
        while self._rpm_window and now - self._rpm_window[0] > 60:
            self._rpm_window.popleft()

        if len(self._rpm_window) >= GEMINI_RPM_LIMIT:
            wait_time = 60 - (now - self._rpm_window[0]) + 0.5
            self.logger.info(f"[RateLimit] RPM ({len(self._rpm_window)}/{GEMINI_RPM_LIMIT}) atingido. A aguardar {wait_time:.1f}s...")
            time.sleep(wait_time)

        self._rpm_window.append(time.time())
        rpd['count'] += 1
        self._save_rpd_counter(rpd)
        self.logger.info(f"[RateLimit] Pedido #{rpd['count']}/{GEMINI_RPD_LIMIT} RPD | {len(self._rpm_window)}/{GEMINI_RPM_LIMIT} RPM")
        return True
    # -----------------------------------------------------------------------
    # WHATSAPP PUSH NOTIFICATIONS
    # -----------------------------------------------------------------------
    def _format_whatsapp_number(self, number: str) -> str:
        raw = str(number or "").strip()
        if not raw:
            return ""
        if raw.startswith("whatsapp:"):
            return raw
        if not raw.startswith("+"):
            raw = f"+{raw}"
        return f"whatsapp:{raw}"

    def _split_whatsapp_message(self, text: str, max_len: int = WHATSAPP_MAX_CHARS) -> List[str]:
        if not text:
            return []
        if len(text) <= max_len:
            return [text]

        chunks: List[str] = []
        current: List[str] = []
        current_len = 0

        for line in text.split("\n"):
            line_len = len(line) + 1
            if current and current_len + line_len > max_len:
                chunks.append("\n".join(current))
                current = [line]
                current_len = line_len
            else:
                current.append(line)
                current_len += line_len

        if current:
            chunks.append("\n".join(current))
        return chunks

    def _send_whatsapp(self, message: str, to_number: str | None = None) -> bool:
        if not message:
            return False

        from_number = self._format_whatsapp_number(TWILIO_NUMBER)
        target = self._format_whatsapp_number(to_number or DEFAULT_WHATSAPP_TO)
        if not from_number or not target:
            self.logger.error("[WhatsApp] Numero de origem/destino em falta.")
            return False
        if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
            self.logger.error("[WhatsApp] Credenciais Twilio em falta.")
            return False

        try:
            client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
            sent = 0
            for chunk in self._split_whatsapp_message(message):
                if not chunk.strip():
                    continue
                client.messages.create(body=chunk, from_=from_number, to=target)
                sent += 1
            return sent > 0
        except Exception as e:
            self.logger.error("[WhatsApp] Falha no envio: %s", e, exc_info=True)
            return False

    def _notify_fresh_items_whatsapp(self, items: List[Dict]):
        try:
            if not items:
                return
            prio_items = sorted(
                items,
                key=lambda x: (
                    0 if x.get('prioridade') == 'ALTA' else 1,
                    0 if "gratuito" in x.get('preco', '').lower() else 1,
                ),
            )
            lines = [f"FomoRadar - {len(items)} novidade(s) frescas no cofre"]
            for it in prio_items[:10]:
                cd = self._get_countdown_label(it.get('data', ''))
                cat = f" [{it.get('categoria', 'GERAL')}]"
                lines.append(
                    f"{it.get('titulo','')}{cat} {cd}\n"
                    f"Local: {it.get('local','?')} | Preco: {it.get('preco','?')}\n"
                    f"Link: {it.get('link','')}\n"
                )
            if len(items) > 10:
                lines.append(f"... e mais {len(items) - 10} eventos no relatorio completo.")
            self._send_whatsapp("\n".join(lines))

            with get_db_client() as conn:
                for it in items:
                    conn.execute(
                        "UPDATE eventos SET notificado = 1 WHERE event_hash = ?",
                        (self._make_event_hash(it.get('titulo', ''), it.get('data', '')),),
                    )
                conn.commit()
        except Exception as e:
            self.logger.error("[PushNotification] Erro ao enviar para WhatsApp: %s", e, exc_info=True)

    # -----------------------------------------------------------------------
    # UTILS: SQLITE VAULT v2
    # -----------------------------------------------------------------------
    def _init_db(self):
        os.makedirs('data', exist_ok=True)
        with get_db_client() as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS eventos (
                    id               INTEGER PRIMARY KEY AUTOINCREMENT,
                    titulo           TEXT,
                    local            TEXT,
                    cidade           TEXT,
                    categoria        TEXT,
                    data_evento      TEXT,
                    horario          TEXT,
                    preco            TEXT,
                    link             TEXT,
                    event_hash       TEXT UNIQUE,
                    porque_deveria_ir TEXT,
                    niche_level      TEXT,
                    prioridade       TEXT,
                    notificado       INTEGER DEFAULT 0,
                    data_descoberta  DATE
                )
            ''')
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(eventos)")
            existing_cols = {row[1].lower() for row in cursor.fetchall()}

            for col, typedef in [
                ("cidade", "TEXT"),
                ("categoria", "TEXT"),
                ("event_hash", "TEXT"),
                ("notificado", "INTEGER DEFAULT 0"),
                ("link", "TEXT"),
            ]:
                if col.lower() not in existing_cols:
                    conn.execute(f"ALTER TABLE eventos ADD COLUMN {col} {typedef}")
            conn.commit()

    def _make_event_hash(self, titulo: str, data: str) -> str:
        raw = f"{titulo.lower().strip()}{data.strip()}"
        return hashlib.sha1(raw.encode()).hexdigest()[:16]

    def _detect_city(self, text: str) -> str:
        t = text.lower()
        if any(k in t for k in ["covilhÃƒÆ’Ã‚Â£", "covilha", "ubi", "wool"]): return "CovilhÃƒÆ’Ã‚Â£"
        if any(k in t for k in ["almada", "barreiro", "setÃƒÆ’Ã‚Âºbal", "setubal", "margem sul", "cine incrÃƒÆ’Ã‚Â­vel", "sesimbra", "costa caparica"]): return "Almada/Margem Sul"
        if any(k in t for k in ["porto", "gaia", "braga", "matosinhos"]): return "Porto/Norte"
        if any(k in t for k in ["algarve", "faro", "portimÃƒÆ’Ã‚Â£o"]): return "Algarve"
        return "Lisboa"

    def _detect_category(self, titulo: str, descricao: str) -> str:
        txt = f"{titulo} {descricao}".lower()
        if any(k in txt for k in ["hackathon", "meetup", "startup", "pitch", "ia ", "ml ", "beta test", "freelance tech", "kaggle", "appen", "remotask"]): return "TECH"
        if any(k in txt for k in ["debate", "filosofia", "palestra", "conferÃƒÆ’Ã‚Âªncia", "teologia", "livro", "tedx", "ciclo cinema"]): return "PENSAMENTO"
        if any(k in txt for k in ["basket", "futebol", "mma", "torneio", "3x3", "futsal", "artes marciais", "surf", "trilho", "run club"]): return "DESPORTO"
        if any(k in txt for k in ["hip-hop", "rap", "graffiti", "danÃƒÆ’Ã‚Â§a", "concerto", "jam", "mÃƒÆ’Ã‚Âºsica", "spoken word", "poesia", "vinil", "open mic", "galeria", "exposiÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o", "fotografia"]): return "MÃƒÆ’Ã…Â¡SICA/CULTURA"
        if any(k in txt for k in ["casting", "figuraÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o", "cinema", "extra ", "audiovisual", "videoclip", "publicidade", "ica ", "documentÃƒÆ’Ã‚Â¡rio"]): return "CASTING"
        if any(k in txt for k in ["estudo pago", "focus group", "teste utilizador", "remunerado", "face id", "biomÃƒÆ’Ã‚Â©trico", "mystery shopper", "anotaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o", "transcriÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o", "scale ai", "prolific", "testbirds", "prize pool", "prÃƒÆ’Ã‚Â©mio dinheiro"]): return "DINHEIRO_EXTRA"
        if any(k in txt for k in ["erasmus", "voluntariado", "mentoria", "youth in action", "evs", "aiesec", "wwoof", "workaway", "residÃƒÆ’Ã‚Âªncia artÃƒÆ’Ã‚Â­stica"]): return "VOLUNTARIADO"
        if any(k in txt for k in ["bolsa", "porta 65", "fundo ambiental", "apoio", "candidatura", "ipdj", "iefp", "fct ", "bip/zip", "cartÃƒÆ’Ã‚Â£o lisboa", "cartÃƒÆ’Ã‚Â£o jovem", "junta de freguesia", "almada criativa", "ccdrc"]): return "BOLSA/APOIO"
        if any(k in txt for k in ["workshop gratuito", "curso gratuito", "certificaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o gratuita", "google certificate", "microsoft learn", "meta blueprint", "semana acadÃƒÆ’Ã‚Â©mica", "biblioteca"]): return "FORMAÃƒÆ’Ã¢â‚¬Â¡ÃƒÆ’Ã†â€™O"
        if any(k in txt for k in ["vintage", "vinil", "mercado", "rooftop", "feira"]): return "LIFESTYLE"
        return "GERAL"

    # -----------------------------------------------------------------------
    # VAULT ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â PersistÃƒÆ’Ã‚Âªncia
    # -----------------------------------------------------------------------
    def _process_intel_vault(self, items: List[Dict]) -> List[Dict]:
        hoje = datetime.now().strftime('%Y-%m-%d')
        fresh_items = []

        with get_db_client() as conn:
            cursor = conn.cursor()
            for it in items:
                titulo = it.get('titulo', '').strip()
                data   = it.get('data', '').strip()
                if not titulo: continue

                ev_hash = self._make_event_hash(titulo, data)
                cursor.execute("SELECT id FROM eventos WHERE event_hash = ?", (ev_hash,))
                if cursor.fetchone(): continue

                local     = it.get('local', 'Local desconhecido')
                descricao = it.get('porque_deveria_ir', '')
                cidade    = self._detect_city(f"{local} {titulo} {descricao}")
                categoria = self._detect_category(titulo, descricao)
                link      = it.get('link', '').strip().rstrip('/')

                try:
                    cursor.execute('''
                        INSERT INTO eventos
                            (titulo, local, cidade, categoria, data_evento, horario, preco,
                             link, event_hash, porque_deveria_ir, niche_level, prioridade,
                             notificado, data_descoberta)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                    ''', (
                        titulo, local, cidade, categoria, data,
                        it.get('horario', 'A confirmar'),
                        it.get('preco', 'Sob consulta'),
                        link, ev_hash, descricao,
                        it.get('niche_level', 'Surface'),
                        it.get('prioridade', 'MEDIA'),
                        hoje
                    ))
                    fresh_items.append(it)
                except sqlite3.IntegrityError as e:
                    self.logger.warning(f"[SQLite] Evento ignorado (ColisÃƒÆ’Ã‚Â£o de dados): {titulo[:30]}... - Motivo: {e}")
            conn.commit()

        return fresh_items

    def _merge_fresh_and_reminders(self, fresh_items: List[Dict]) -> List[Dict]:
        active_hashes = {self._make_event_hash(it.get('titulo', ''), it.get('data', '')) for it in fresh_items}
        hoje = datetime.now().date()

        with get_db_client() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT titulo, local, cidade, categoria, data_evento, horario,
                       preco, link, porque_deveria_ir, niche_level, event_hash
                FROM eventos WHERE notificado = 0
            """)

            reminders = []
            for row in cursor.fetchall():
                ev_hash = row[10]
                if ev_hash in active_hashes: continue
                dt = self._parse_date_flexible(row[4])
                if dt:
                    diff = (dt.date() - hoje).days
                    if 0 <= diff <= 7:
                        reminders.append({
                            'titulo':            f"ÃƒÂ°Ã…Â¸Ã¢â‚¬ÂÃ¢â‚¬Â {row[0]}",
                            'local':             row[1],
                            'cidade':            row[2],
                            'categoria':         row[3],
                            'data':              row[4],
                            'horario':           row[5],
                            'preco':             row[6],
                            'link':              row[7],
                            'porque_deveria_ir': row[8],
                            'niche_level':       row[9],
                        })
        return fresh_items + reminders

    # -----------------------------------------------------------------------
    # PASSO 1: EXPLORADOR GRANULAR
    # -----------------------------------------------------------------------
    def _run_focused_search(self, client: Any, focus_area: str, search_query: str) -> str:
        google_search_tool = types.Tool(google_search=types.GoogleSearch())
        hoje = datetime.now().strftime('%Y-%m-%d')

        prompt = f"""
        Hoje e {hoje}. Actua como batedor OSINT avancado.
        Foco: {focus_area} | Query: {search_query}
        PERFIL: {USER_PROFILE}

        TAREFA: Extrai eventos/oportunidades REAIS e CONFIRMADOS.
        OBRIGATORIO: Identifica PRECO e HORARIO exacto. Se gratuito, escreve "Gratuito".

        REGRAS:
        - Datas de {hoje} em diante (ou candidaturas com prazo futuro).
        - Devolve: [Titulo] | [Local] | [Data: YYYY-MM-DD] | [Horario] | [Preco] | [Link] | [Descricao].
        - Se especifico: inclui valores de bolsas, montantes de premios, taxas de pagamento.
        - Prioriza ROI alto, mas aceita eventos culturais e de lazer de interesse geral para o perfil do utilizador.
        """
        response = client.models.generate_content(
            model='gemini-3-pro-preview', contents=prompt, config=types.GenerateContentConfig(tools=[google_search_tool])
        )
        return response.text

    # -----------------------------------------------------------------------
    # PASSO 2: O TRIBUNAL (Auditoria em Lote)
    # -----------------------------------------------------------------------
    def _run_crew_auditor(self, raw_intel: str, llm):
        verificador = Agent(
            role='Auditor de Factos OSINT', goal='Validar links, horÃƒÆ’Ã‚Â¡rios e preÃƒÆ’Ã‚Â§os. Matar alucinaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Âµes.',
            backstory='Inspector tÃƒÆ’Ã‚Â©cnico. Se o link nÃƒÆ’Ã‚Â£o abre ou os detalhes sÃƒÆ’Ã‚Â£o vagos, descarta ou avisa.',
            tools=[self._scrape_tool], llm=llm, verbose=False
        )
        estrategista = Agent(
            role='Estrategista Hitchens',
            goal='Analisar valor e formatar o Top 10 de eventos/oportunidades por lote.',
            backstory=(
                'Analise estrategica pragmatica. '
                'Prioriza ROI alto, mas aceita eventos culturais e de lazer de interesse geral para o perfil do utilizador.'
            ),
            llm=llm,
            verbose=False
        )
        t1 = Task(
            description=f"Audita este lote: {raw_intel}. Verifica links e confirma preÃƒÆ’Ã‚Â§os/horas.",
            expected_output="Eventos reais validados.", agent=verificador
        )
        t2 = Task(
            description="""Seleciona o Top 10 de eventos/oportunidades do lote.
            Formata em JSON. O campo 'data' deve seguir YYYY-MM-DD.
            SCHEMA: [{"titulo","local","data","horario","preco","link","porque_deveria_ir","niche_level","prioridade"}]""",
            expected_output="JSON List estrito com ate 10 itens.", agent=estrategista, context=[t1]
        )
        return Crew(agents=[verificador, estrategista], tasks=[t1, t2], verbose=False).kickoff()

    # -----------------------------------------------------------------------
    # UTILS: PARSING & CRONOS
    # -----------------------------------------------------------------------
    def _parse_date_flexible(self, date_str: str) -> Optional[datetime]:
        if not date_str: return None
        dt = dateparser.parse(date_str, languages=['pt', 'en'], settings={'PREFER_DATES_FROM': 'future', 'RETURN_AS_TIMEZONE_AWARE': False})
        if dt: return dt
        for p in [r'(\d{4})-(\d{2})-(\d{2})', r'(\d{2})-(\d{2})-(\d{4})', r'(\d{2})/(\d{2})/(\d{4})']:
            m = re.search(p, date_str)
            if m:
                g = m.groups()
                try:
                    return datetime(int(g[0]), int(g[1]), int(g[2])) if len(g[0]) == 4 else datetime(int(g[2]), int(g[1]), int(g[0]))
                except: continue
        return None

    def _get_countdown_label(self, dt_str: str) -> str:
        dt = self._parse_date_flexible(dt_str)
        if not dt: return "(data a confirmar)"
        diff = (dt.date() - datetime.now().date()).days
        if diff == 0:  return "(HOJE ÃƒÂ°Ã…Â¸Ã…Â¡Ã‚Â¨)"
        if diff == 1:  return "(AMANHÃƒÆ’Ã†â€™ ÃƒÂ¢Ã…Â¡Ã‚Â¡)"
        if diff < 0:   return "(jÃƒÆ’Ã‚Â¡ decorreu ÃƒÂ°Ã…Â¸Ã¢â‚¬â„¢Ã‚Â¨)"
        if diff < 7:   return f"(em {diff} dias)"
        if diff < 31:  return f"(em {diff // 7} semanas)"
        return f"(em ~{diff // 30} meses)"

    def _safe_json_extract(self, raw_text: str) -> List[Dict]:
        try:
            match = re.search(r'\[\s*{.*}\s*\]', str(raw_text), re.DOTALL)
            if match: return json.loads(match.group())
            clean = re.sub(r'```(?:json)?', '', str(raw_text)).strip().strip('`')
            return json.loads(clean)
        except: return []

    # -----------------------------------------------------------------------
    # MÃƒÆ’Ã¢â‚¬Â°TODO PRINCIPAL ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â A PATRULHA
    # -----------------------------------------------------------------------
    def run_patrol(self, modo: str = "pesado") -> str:
        """
        Executa a patrulha. 
        modo='ligeiro': Roda apenas alvos volÃƒÆ’Ã‚Â¡teis (Dinheiro, Castings, Oportunidades). Ideal p/ uso diÃƒÆ’Ã‚Â¡rio.
        modo='pesado': Roda as ~50 searches (Filosofia, Cultura, etc). Ideal p/ fds.
        """
        if not genai:
            self.logger.error("[FomoRadar] google-genai indisponivel.")
            return "Radar offline: dependencia google-genai em falta."
        if not self._scrape_tool:
            self.logger.error("[FomoRadar] ScrapeWebsiteTool indisponivel.")
            return "Radar offline: dependencia CrewAI Tools em falta."

        self.logger.info(f'[FomoRadar] Iniciando Patrulha NÃƒÆ’Ã‚Â­vel 4.3 ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â Modo: {modo.upper()}')
        self._send_whatsapp(f"Eliane Online\nIniciando patrulha cronjob: modo {modo.upper()}.")
        all_final_items = []

        # ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ OPORTUNIDADES VOLÃƒÆ’Ã‚ÂTEIS (CORREM SEMPRE) ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬
        searches_ligeiras = [
            ("ESTUDOS PAGOS", "Estudos pagos participantes Lisboa Portugal 2026, investigaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o universitÃƒÆ’Ã‚Â¡ria pagamento voluntÃƒÆ’Ã‚Â¡rios, ISCTE Nova ULisboa estudos remunerados."),
            ("TESTES UX & BIOMÃƒÆ’Ã¢â‚¬Â°TRICOS", "Testes utilizador remunerados UX Lisboa 2026, face recognition study participants Portugal, biometric study paid Portugal."),
            ("FOCUS GROUPS", "Focus groups pagos Lisboa Portugal 2026, pesquisa mercado pagamento Lisboa."),
            ("CASTING CINEMA", "Castings cinema Lisboa 2026, ICA filmes apoiados figuraÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o, Backstage.pt castings abertos."),
            ("FIGURAÃƒÆ’Ã¢â‚¬Â¡ÃƒÆ’Ã†â€™O & EXTRAS", "AgÃƒÆ’Ã‚Âªncia Figurantes Portugal 2026, extras publicidade Lisboa, figuraÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o televisÃƒÆ’Ã‚Â£o RTP SIC TVI Lisboa."),
            ("BOLSAS GOV", "Bolsas jovens Portugal 2026, IPDJ apoios jovens candidaturas abertas, FCT bolsas investigaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o jovens."),
            ("TECH & OPS", "Hackathons Portugal 2026, meetups IA ML Lisboa, pitch competitions Portugal prÃƒÆ’Ã‚Â©mio."),
        ]

        # ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ ALVOS CULTURAIS/ESTÃƒÆ’Ã‚ÂTICOS (SÃƒÆ’Ã¢â‚¬Å“ CORREM NO MODO PESADO) ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬
        searches_pesadas = [
            ("PENSAMENTO", "Debates filosofia Lisboa 2026, palestras estoicismo polÃƒÆ’Ã‚Â­tica, ciclos teologia Lisboa, clubes do livro Lisboa agenda."),
            ("PALESTRAS ACADÃƒÆ’Ã¢â‚¬Â°MICAS", "Palestras abertas ao pÃƒÆ’Ã‚Âºblico ULisboa ISCTE Nova SBE CatÃƒÆ’Ã‚Â³lica 2026, semanas acadÃƒÆ’Ã‚Â©micas entrada livre, conferÃƒÆ’Ã‚Âªncias cientÃƒÆ’Ã‚Â­ficas abertas Portugal."),
            ("TEDX & CICLOS", "TEDx eventos Portugal 2026, ciclos de cinema Cinemateca Filmoteca gratuitos, debates pÃƒÆ’Ã‚Âºblicos sociedade civil Lisboa."),
            ("UNDERGROUND", "AssociaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Âµes culturais Lisboa agenda underground, ZDB eventos, jam sessions hip-hop Lisboa."),
            ("SPOKEN WORD & POESIA", "Noites spoken word Lisboa 2026, open mic poesia Lisboa, slam poetry Portugal agenda."),
            ("OPEN MIC HIP-HOP", "Open mic hip-hop Lisboa 2026, batalhas de freestyle Lisboa, eventos rap underground Portugal, Jamaica Lisboa agenda, Musicbox eventos."),
            ("GRAFFITI & ARTE URBANA", "Workshops graffiti legal Lisboa CovilhÃƒÆ’Ã‚Â£ 2026, spots graffiti autorizados Lisboa, eventos arte urbana municÃƒÆ’Ã‚Â­pios Portugal."),
            ("FOTOGRAFIA ANALÃƒÆ’Ã¢â‚¬Å“GICA", "Comunidades fotografia analÃƒÆ’Ã‚Â³gica Lisboa 2026, workshops cÃƒÆ’Ã‚Â¢maras filme Portugal, exposiÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Âµes fotografia analÃƒÆ’Ã‚Â³gica Lisboa."),
            ("FEIRAS VINIL & VINTAGE", "Feiras vinil Lisboa 2026, Feira da Ladra agenda especial, mercados vintage Lisboa Almada, feiras vinil especializadas Portugal."),
            ("GALERIAS & INAUGURAÃƒÆ’Ã¢â‚¬Â¡ÃƒÆ’Ã¢â‚¬Â¢ES", "InauguraÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Âµes galerias arte Lisboa 2026 entrada livre, exposiÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Âµes abertura Lisboa, vernissages Lisboa agenda."),
            ("MOURARIA & INTENDENTE", "Eventos Mouraria Lisboa 2026, agenda Intendente Lisboa, festas bairro histÃƒÆ’Ã‚Â³rico Lisboa, eventos associaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Âµes Mouraria."),
            ("DESPORTO BASE", "Ligas municipais basquetebol 3x3 Lisboa 2026, torneios futsal amador Lisboa Almada, pick-up basketball Lisboa locais horÃƒÆ’Ã‚Â¡rios."),
            ("MMA & ARTES MARCIAIS", "Eventos MMA amador Portugal 2026, torneios boxe amador Lisboa, competiÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Âµes jiu-jitsu grappling Portugal, artes marciais eventos abertos."),
            ("FUTEBOL AMADOR", "Torneios futebol amador Lisboa 2026, ligas futsal universitÃƒÆ’Ã‚Â¡rias Lisboa, torneiro praia futebol Portugal."),
            ("DESPORTO UNIVERSITÃƒÆ’Ã‚ÂRIO", "FADU torneios universitÃƒÆ’Ã‚Â¡rios abertos 2026, desporto universitÃƒÆ’Ã‚Â¡rio Lisboa inscriÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Âµes abertas, campeonatos universitÃƒÆ’Ã‚Â¡rios nacionais."),
            ("RUN CLUBS & TRILHOS", "Nike Run Club Lisboa agenda 2026, Adidas Runners Lisboa eventos, trilhos organizados gratuitos Lisboa Serra Estrela Almada."),
            ("SURF & ÃƒÆ’Ã‚ÂGUA", "Programas surf gratuito municipal Almada Sesimbra 2026, bodyboard iniciaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o gratuito, praias fluviais eventos Portugal verÃƒÆ’Ã‚Â£o."),
            ("ACELERADORAS", "Beta-i programas aceleraÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o 2026 candidaturas, Startup Lisboa programas abertos, aceleradoras Portugal candidaturas abertas jovens sem empresa."),
            ("COMPETIÃƒÆ’Ã¢â‚¬Â¡ÃƒÆ’Ã¢â‚¬Â¢ES IA", "Kaggle competitions cash prize 2026, competiÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Âµes IA Portugal prÃƒÆ’Ã‚Â©mio dinheiro, AI challenges Europa prize pool."),
            ("BETA TESTERS", "Beta testers apps startups portuguesas 2026, testes aplicaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Âµes remunerados Lisboa, user testing paid apps Portugal."),
            ("FREELANCE TECH", "Microtasks tech remuneradas Portugal 2026, Toptal jÃƒÆ’Ã‚Âºnior Portugal, PeoplePerHour programadores Lisboa, freelance tech entry level Portugal."),
            ("NETWORKING TECH", "LanÃƒÆ’Ã‚Â§amentos produto tech Lisboa 2026, apresentaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Âµes startups pÃƒÆ’Ã‚Âºblico livre, eventos networking tecnologia Lisboa entrada livre."),
            ("ANOTAÃƒÆ’Ã¢â‚¬Â¡ÃƒÆ’Ã†â€™O DADOS IA", "Appen tarefas Portugal 2026, Remotasks pagamento Portugal, Scale AI anotadores Portugal, transcriÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o dados IA pagamento, data annotation jobs remote Portugal."),
            ("MYSTERY SHOPPER", "Mystery shopper Portugal 2026, cliente mistÃƒÆ’Ã‚Â©rio Lisboa recrutamento, Ipsos GFK cliente mistÃƒÆ’Ã‚Â©rio Portugal, avaliadores mistÃƒÆ’Ã‚Â©rio Lisboa."),
            ("MODERAÃƒÆ’Ã¢â‚¬Â¡ÃƒÆ’Ã†â€™O CONTEÃƒÆ’Ã…Â¡DO", "ModeraÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o conteÃƒÆ’Ã‚Âºdo freelance Lisboa 2026, content moderation jobs Portugal, Teleperformance contratos curtos Lisboa, Meta TikTok moderadores Portugal."),
            ("TORNEIOS PRIZE POOL", "Torneios FIFA CS:GO prize pool Portugal 2026, competiÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Âµes gaming dinheiro Lisboa, esports torneios amadores prize Portugal, basquetebol 3x3 prÃƒÆ’Ã‚Â©mio dinheiro Portugal."),
            ("ARBITRAGEM BILHETES", "Concertos esgotados Portugal 2026 revenda legal, bilhetes revenda eventos Lisboa, plataformas revenda bilhetes legais Portugal."),
            ("PRODUTO TESTING", "Testes produto pagos marcas Portugal 2026, Nike Adidas Samsung Apple testes produto Lisboa, produto testing remunerado Lisboa."),
            ("VIDEOCLIPS", "FiguraÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o videoclips musicais Lisboa 2026, artistas portugueses procuram figuraÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o, casting videoclips Portugal Instagram."),
            ("PUBLICIDADE & AGÃƒÆ’Ã…Â NCIAS", "Casting publicidade Lisboa 2026, McCann Ogilvy BBDO Lisboa casting, agÃƒÆ’Ã‚Âªncias publicidade procuram jovens Lisboa."),
            ("DOCUMENTÃƒÆ’Ã‚ÂRIOS", "DocumentÃƒÆ’Ã‚Â¡rios RTP SIC NotÃƒÆ’Ã‚Â­cias participantes Lisboa 2026, produtoras independentes procuram perfis Lisboa, documentÃƒÆ’Ã‚Â¡rios sociais Portugal casting."),
            ("FUNDO AMBIENTAL & PORTA 65", "Fundo Ambiental candidaturas abertas 2026, Porta 65 jovem arrendamento candidaturas, apoios habitaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o jovens Portugal."),
            ("BIP/ZIP & MUNICÃƒÆ’Ã‚ÂPIOS", "BIP/ZIP Lisboa candidaturas 2026, CartÃƒÆ’Ã‚Â£o Lisboa benefÃƒÆ’Ã‚Â­cios eventos exclusivos, programas junta de freguesia Lisboa jovens financiamento."),
            ("ALMADA CRIATIVA", "Almada Criativa programa jovens artistas 2026, CMA apoios culturais Almada, CCDrc CovilhÃƒÆ’Ã‚Â£ agenda e apoios, programas municipais cultura Almada Barreiro."),
            ("ERASMUS+ & EVS", "Erasmus+ candidaturas abertas Portugal 2026, EVS voluntariado europeu Portugal, Youth in Action projetos abertos."),
            ("AIESEC & INTERCÃƒÆ’Ã¢â‚¬Å¡MBIO", "AIESEC Portugal estÃƒÆ’Ã‚Â¡gios internacionais 2026, programas intercÃƒÆ’Ã‚Â¢mbio jovens Lisboa CovilhÃƒÆ’Ã‚Â£, intercÃƒÆ’Ã‚Â¢mbio municipal Lisboa cidades gÃƒÆ’Ã‚Â©meas."),
            ("WWOOF & WORKAWAY", "WWOOF Portugal 2026 alojamento incluÃƒÆ’Ã‚Â­do, Workaway Portugal voluntariado troca alojamento, voluntariado com casa incluÃƒÆ’Ã‚Â­da Portugal."),
            ("RESIDÃƒÆ’Ã…Â NCIAS ARTÃƒÆ’Ã‚ÂSTICAS", "ResidÃƒÆ’Ã‚Âªncias artÃƒÆ’Ã‚Â­sticas com bolsa Portugal 2026, Gulbenkian residÃƒÆ’Ã‚Âªncias artÃƒÆ’Ã‚Â­sticas, residÃƒÆ’Ã‚Âªncias criativas municipais Portugal financiadas."),
            ("CONCURSOS INTERNACIONAIS", "CompetiÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Âµes internacionais participaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o remota 2026, pitch competitions globais jovens Portugal, concursos design arte jovens prÃƒÆ’Ã‚Â©mio internacional."),
            ("CERTIFICAÃƒÆ’Ã¢â‚¬Â¡ÃƒÆ’Ã¢â‚¬Â¢ES GRATUITAS", "Google Career Certificates Portugal 2026, Meta Blueprint certificaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o gratuita, Microsoft Learn certificaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Âµes gratuitas Portugal, AWS free tier formaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o."),
            ("WORKSHOPS UNIVERSIDADES", "Workshops gratuitos abertos ao pÃƒÆ’Ã‚Âºblico ISCTE Nova SBE CatÃƒÆ’Ã‚Â³lica 2026, formaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Âµes gratuitas universidades Lisboa CovilhÃƒÆ’Ã‚Â£, cursos livres universitÃƒÆ’Ã‚Â¡rios Portugal."),
            ("BIBLIOTECA LISBOA", "Biblioteca de Lisboa eventos 2026, emprÃƒÆ’Ã‚Â©stimo equipamento fotogrÃƒÆ’Ã‚Â¡fico Lisboa, atividades culturais bibliotecas municipais Lisboa gratuitas."),
            ("MARGEM SUL", "Almada Barreiro SetÃƒÆ’Ã‚Âºbal eventos culturais desporto 2026, Cine IncrÃƒÆ’Ã‚Â­vel Almada agenda, associaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Âµes culturais margem sul Lisboa."),
            ("SESIMBRA & COSTA", "Sesimbra eventos 2026, Costa da Caparica eventos verÃƒÆ’Ã‚Â£o, praias fluviais Almada agenda, festas populares margem sul 2026."),
            ("COVILHÃƒÆ’Ã†â€™", "TMC CovilhÃƒÆ’Ã‚Â£ agenda 2026, WOOL arte urbana CovilhÃƒÆ’Ã‚Â£, seminÃƒÆ’Ã‚Â¡rios UBI 2026 abertos, eventos culturais CovilhÃƒÆ’Ã‚Â£."),
            ("ROOFTOPS & LIFESTYLE", "Rooftops Lisboa eventos 2026, sunset parties Lisboa rooftop, eventos pet-friendly Lisboa, mercados artesanato Lisboa 2026."),
        ]

        if modo == "ligeiro":
            searches = searches_ligeiras
        else:
            searches = searches_ligeiras + searches_pesadas

        total_searches = len(searches)
        rpd = self._load_rpd_counter()
        disponivel = GEMINI_RPD_LIMIT - rpd['count']
        self.logger.info(f"[FomoRadar] {total_searches} searches planeadas | RPD disponÃƒÆ’Ã‚Â­vel: {disponivel}/{GEMINI_RPD_LIMIT}")

        if disponivel < total_searches:
            self.logger.warning(f"[FomoRadar] OrÃƒÆ’Ã‚Â§amento insuficiente ({disponivel} disp, {total_searches} planeadas). Executando as primeiras {disponivel}.")
            searches = searches[:disponivel]

        completed = 0
        for area, query in searches:
            MAX_RETRY_PER_BATCH = 3
            for attempt in range(1, MAX_RETRY_PER_BATCH + 1):
                try:
                    if not self._rate_limit_wait():
                        self.logger.warning("[FomoRadar] OrÃƒÆ’Ã‚Â§amento diÃƒÆ’Ã‚Â¡rio esgotado. A encerrar patrulha.")
                        break

                    current_api_key = os.getenv("GOOGLE_API_KEY")
                    client = genai.Client(api_key=current_api_key)
                    llm    = get_llm()

                    self.logger.info(f"[FomoRadar] [{completed+1}/{len(searches)}] Lote: {area} (Tentativa {attempt})...")
                    raw_intel = self._run_focused_search(client, area, query)

                    processed   = self._run_crew_auditor(raw_intel, llm)
                    batch_items = self._safe_json_extract(processed)
                    all_final_items.extend(batch_items)

                    completed += 1
                    time.sleep(2.5)
                    break

                except Exception as e:
                    err_msg = str(e).lower()
                    if (
                        "rate limit" in err_msg
                        or "429" in err_msg
                        or "401" in err_msg
                        or "503" in err_msg
                        or "unavailable" in err_msg
                        or "high demand" in err_msg
                    ):
                        decision = hydra_rotator.track_provider_error(err_msg)
                        action = decision.get("action", "none")
                        self.logger.warning(
                            "[FomoRadar] Erro de provider no lote %s | action=%s",
                            area,
                            action,
                        )
                        if action == "retry_same_key":
                            continue
                        if action in {"rotate", "blacklist"}:
                            time.sleep(3)
                            continue
                    
                    self.logger.error(f"Erro irrecoverÃƒÆ’Ã‚Â¡vel no lote {area}: {e}")
                    break # Quebra as tentativas deste lote, e passa para o Else
            else:
                # ÃƒÂ¢Ã…Â¡Ã‚Â ÃƒÂ¯Ã‚Â¸Ã‚Â ESCUDO DE CONTINUIDADE (O CÃƒÆ’Ã¢â‚¬Å“DIGO NÃƒÆ’Ã†â€™O MORRE AQUI) ÃƒÂ¢Ã…Â¡Ã‚Â ÃƒÂ¯Ã‚Â¸Ã‚Â
                self.logger.error(f"[FomoRadar] Falha total no lote {area} apÃƒÆ’Ã‚Â³s {MAX_RETRY_PER_BATCH} tentativas. A saltar para o prÃƒÆ’Ã‚Â³ximo.")
                continue

        self.logger.info(f"[FomoRadar] Patrulha concluÃƒÆ’Ã‚Â­da: {completed}/{len(searches)} lotes | {len(all_final_items)} items brutos.")

        fresh        = self._process_intel_vault(all_final_items)
        active_items = self._merge_fresh_and_reminders(fresh)

        # Dispara notificaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o com o resumo se houver coisas novas
        if fresh:
            self._notify_fresh_items_whatsapp(fresh)
        else:
            self._send_whatsapp("Patrulha concluida. Sem sangue novo para notificar.")

        return self._format_report(active_items)

    # -----------------------------------------------------------------------
    # RELATÃƒÆ’Ã¢â‚¬Å“RIO FINAL
    # -----------------------------------------------------------------------
    def _format_report(self, items: List[Dict]) -> str:
        if not items:
            return "ÃƒÂ°Ã…Â¸Ã¢â‚¬Â¢Ã‚ÂµÃƒÂ¯Ã‚Â¸Ã‚Â Radar Limpo. Sem novidades nem alertas crÃƒÆ’Ã‚Â­ticos hoje."

        rep = [f"ÃƒÂ¢Ã…Â¡Ã‚Â¡ *INTELIGÃƒÆ’Ã…Â NCIA FOMO v4.3* ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â {datetime.now().strftime('%d/%m/%Y %H:%M')}", ""]

        rpd = self._load_rpd_counter()
        rep.append(f"ÃƒÂ°Ã…Â¸Ã¢â‚¬Å“Ã…Â  {len(items)} oportunidades no radar | {rpd['count']}/{GEMINI_RPD_LIMIT} RPD usados hoje\n")

        prioridade_alta = ('DINHEIRO_EXTRA', 'BOLSA/APOIO', 'CASTING')
        especiais = [i for i in items if i.get('categoria') in prioridade_alta]
        if especiais:
            rep.append("=== ÃƒÂ°Ã…Â¸Ã¢â‚¬â„¢Ã‚Â¸ DINHEIRO, BOLSAS & CASTINGS ===")
            for it in especiais:
                cd         = self._get_countdown_label(it.get('data', ''))
                cidade_tag = f" [{it.get('cidade', '')}]" if it.get('cidade') else ""
                rep.append(f"* {it['titulo']}{cidade_tag} {cd}")
                rep.append(f"  ÃƒÂ°Ã…Â¸Ã¢â‚¬Å“Ã‚Â {it.get('local','?')} | ÃƒÂ°Ã…Â¸Ã¢â‚¬Â¢Ã¢â‚¬â„¢ {it.get('horario','?')} | ÃƒÂ°Ã…Â¸Ã¢â‚¬â„¢Ã‚Â° {it.get('preco','?')}")
                rep.append(f"  ÃƒÂ°Ã…Â¸Ã¢â‚¬ÂÃ¢â‚¬â€ {it.get('link','')}")
                rep.append(f"  ÃƒÂ¢Ã¢â‚¬Â Ã‚Â³ {it.get('porque_deveria_ir','')}\n")

        restantes = [i for i in items if i.get('categoria') not in prioridade_alta]

        hoje_items   = [i for i in restantes if "(HOJE"   in self._get_countdown_label(i.get('data', ''))]
        semana_items = [i for i in restantes if ("dias"   in self._get_countdown_label(i.get('data', '')) or "AMANHÃƒÆ’Ã†â€™" in self._get_countdown_label(i.get('data', ''))) and i not in hoje_items]
        futuro_items = [i for i in restantes if i not in hoje_items and i not in semana_items]

        for label, group in [("ÃƒÂ°Ã…Â¸Ã…Â¡Ã‚Â¨ HOJE", hoje_items), ("ÃƒÂ°Ã…Â¸Ã¢â‚¬Å“Ã¢â‚¬Â¦ PRÃƒÆ’Ã¢â‚¬Å“XIMOS 7 DIAS", semana_items), ("ÃƒÂ°Ã…Â¸Ã¢â‚¬ÂÃ‚Â­ MAIS TARDE", futuro_items)]:
            if not group: continue
            rep.append(f"=== {label} ===")
            for it in group:
                cd         = self._get_countdown_label(it.get('data', ''))
                cidade_tag = f" [{it.get('cidade', '')}]" if it.get('cidade') else ""
                cat_tag    = f" ({it.get('categoria','')})" if it.get('categoria') not in ('', 'GERAL') else ""
                rep.append(f"* {it['titulo']}{cidade_tag}{cat_tag} {cd}")
                rep.append(f"  ÃƒÂ°Ã…Â¸Ã¢â‚¬Å“Ã‚Â {it.get('local','?')} | ÃƒÂ°Ã…Â¸Ã¢â‚¬Â¢Ã¢â‚¬â„¢ {it.get('horario','?')} | ÃƒÂ°Ã…Â¸Ã¢â‚¬â„¢Ã‚Â° {it.get('preco','?')}")
                rep.append(f"  ÃƒÂ°Ã…Â¸Ã¢â‚¬ÂÃ¢â‚¬â€ {it.get('link','')}")
                rep.append(f"  ÃƒÂ¢Ã¢â‚¬Â Ã‚Â³ {it.get('porque_deveria_ir','')}\n")

        return "\n".join(rep)




