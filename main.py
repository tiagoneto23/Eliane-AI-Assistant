import os
import json
import logging
import asyncio
import traceback
from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory
from apscheduler.schedulers.background import BackgroundScheduler

load_dotenv()

# --- SISTEMAS CENTRAIS ---
from core.brain import ElianeBrain
from core.tool_registry import ToolRegistry

# --- DRIVERS ---
from systems.whatsapp_driver import WhatsAppDriver

# --- SISTEMAS DE CRON JOBS ---
from systems.hitchens import HitchensExtension
from systems.cronjobs import (
    SUPPORTED_EXTERNAL_JOB_IDS,
    handle_whatsapp_command,
    run_job_with_guard,
    setup_all_cron_jobs,
)
from systems.db_manager import SQLiteMemory

# ==============================================================================
# 0. PROTOCOLOS DE INICIALIZAÃ‡ÃƒO
# ==============================================================================
load_dotenv()

# ConfiguraÃ§Ã£o de Logs com estilo "System Log"
logging.basicConfig(
    format='%(asctime)s - [ELIANE SYSTEM] - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# ==============================================================================
# 1. GESTÃƒO DE CREDENCIAIS (SECURE VAULT)
# ==============================================================================
def setup_google_credentials():
    logger.info("ðŸ” A aceder ao cofre de credenciais Google...")
    json_content = os.getenv("GOOGLE_CREDENTIALS_JSON")
    
    if not json_content:
        logger.warning("âš ï¸ ALERTA: Chave Mestra Google (JSON) nÃ£o detetada.")
        return

    try:
        creds_dict = json.loads(json_content)
        with open("credentials.json", "w") as f:
            json.dump(creds_dict, f)
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "credentials.json"
        logger.info("âœ… Protocolos de autenticaÃ§Ã£o Google estabelecidos.")
    except Exception as e:
        logger.critical(f"âŒ Falha crÃ­tica na desencriptaÃ§Ã£o do JSON: {e}")

# ==============================================================================
# 2. ARRANQUE DOS SISTEMAS NEURAIS
# ==============================================================================
setup_google_credentials()

try:
    logger.info("âš™ï¸ A carregar mÃ³dulos cognitivos...")
    memory = SQLiteMemory("data/eliane_memory.db")
    registry = ToolRegistry(memory=memory)
    driver = WhatsAppDriver()
    
    # ExtensÃµes isoladas do CÃ©rebro
    hitch = HitchensExtension()
    extensions = [hitch]

    # InjeÃ§Ã£o limpa no cÃ©rebro
    brain = ElianeBrain(registry, extensions=extensions)
    
    logger.info("âœ… ELIANE ONLINE. MemÃ³ria Unificada.")

except Exception as e:
    logger.critical(f"ðŸ”¥ ERRO CATASTRÃ“FICO NO ARRANQUE: {e}")
    traceback.print_exc()
    raise e

# ==============================================================================
# 2.1 SCHEDULER INTERNO (FALLBACK)
# ==============================================================================
scheduler = None


def _start_internal_scheduler() -> None:
    global scheduler
    if scheduler is not None:
        return

    enabled = os.getenv("ENABLE_APS_FALLBACK", "1").strip().lower() in {"1", "true", "yes", "on"}
    if not enabled:
        logger.info("APScheduler fallback desativado por ENV (ENABLE_APS_FALLBACK=0).")
        return

    try:
        scheduler = BackgroundScheduler(timezone="Europe/Lisbon")
        setup_all_cron_jobs(scheduler, target_number=os.getenv("MY_PHONE_NUMBER"))
        scheduler.start()
        logger.info("APScheduler fallback ativo com matriz +15 minutos.")
    except Exception as exc:
        logger.error("Falha ao iniciar APScheduler fallback: %s", exc, exc_info=True)
        scheduler = None


_start_internal_scheduler()

# ==============================================================================
# 3. INTERFACE DE ARQUIVOS (SERVIDOR DE IMAGENS)
# ==============================================================================
@app.route('/images/<path:filename>')
def serve_image(filename):
    """Permite ao mundo exterior ver as criaÃ§Ãµes da Eliane."""
    try:
        # Serve ficheiros da pasta atual (root) de forma segura
        return send_from_directory(os.getcwd(), filename)
    except Exception as e:
        logger.error(f"âŒ Erro ao servir imagem '{filename}': {e}")
        return "Arquivo nÃ£o encontrado ou corrompido.", 404

# ==============================================================================
# 4. WEBHOOK (O OUVIDO DIGITAL)
# ==============================================================================
@app.route("/webhook", methods=["POST"])
def webhook():
    try:
        # Twilio form data parsing
        sender_raw = request.form.get('From')
        body = request.form.get('Body')

        if sender_raw and body:
            sender_id = sender_raw.replace('whatsapp:', '')
            user_text = body.strip()
            
            logger.info(f"ðŸ“© Input recebido de {sender_id}: {user_text}")

            # --- PROCESSAMENTO NEURAL ---
            try:
                handled = asyncio.run(
                    handle_whatsapp_command(
                        user_text=user_text,
                        target_number=sender_id,
                        driver=driver,
                    )
                )
                if handled:
                    return "OK", 200

                # Intercetor da HitchensExtension antes do cÃ©rebro geral.
                if hitch.should_handle(user_text):
                    response = asyncio.run(hitch.handle(user_text))
                    if not response or not response.strip():
                        response = asyncio.run(brain.process_input(user_text, context=""))
                else:
                    # O CÃ©rebro decide o que fazer
                    response = asyncio.run(brain.process_input(user_text, context=""))
            except Exception as brain_error:
                logger.error(f"ðŸ§  Falha no CÃ³rtex Central: {brain_error}", exc_info=True)
                driver.send_text(sender_id, "âš ï¸ **Erro de Processamento:** Meus sistemas cognitivos encontraram um impasse momentÃ¢neo.")
                return "OK", 200

            # --- ENVIO DA RESPOSTA ---
            if response:
                try:
                    # Verifica se hÃ¡ imagem anexada (Protocolo Moodboard)
                    if "IMAGE_PATH::" in response:
                        parts = response.split("IMAGE_PATH::")
                        text_part = parts[0].replace("âœ… Sistema:", "").strip()
                        raw_path = parts[1].strip()
                        
                        # --- CORREÃ‡ÃƒO DE ROTA (PATHFIX) ---
                        # Converte /opt/render/project/src/assets/img.jpg -> assets/img.jpg
                        try:
                            rel_path = os.path.relpath(raw_path, start=os.getcwd())
                        except ValueError:
                            rel_path = raw_path # Fallback

                        # Constrói URL pública via APP_URL
                        app_url = os.getenv("APP_URL", "http://localhost:5000").rstrip("/")
                        image_url = f"{app_url}/images/{rel_path}"
                        
                        logger.info(f"ðŸ“¤ Enviando pacote visual: {image_url}")
                        driver.send_image(sender_id, image_url, text_part)
                    
                    else:
                        # Texto Simples
                        driver.send_text(sender_id, response)

                except Exception as send_error:
                    logger.error(f"âŒ Erro na transmissÃ£o Twilio: {send_error}")
                    driver.send_text(sender_id, f"{response}\n\n(Nota: Falha ao enviar anexo visual).")

        return "OK", 200

    except Exception as e:
        logger.error(f"âŒ Erro GenÃ©rico no Webhook: {e}", exc_info=True)
        return "Internal Error", 500

# ==============================================================================
# 5. CRON JOBS (AGENDA AUTOMÃTICA)
# ==============================================================================
_LEGACY_TYPE_MAP = {
    "morning": "morning_briefing",
    "ariadne": "ariadne",
    "fomo_light": "fomo_ligeiro",
    "fomo_heavy": "fomo_pesado",
    "debrief": "sunday_debrief",
    "abyss": "identity_abyss",
}


def _extract_job_id() -> str:
    payload = request.get_json(silent=True) or {}
    return (
        request.args.get("job_id")
        or request.form.get("job_id")
        or payload.get("job_id")
        or _LEGACY_TYPE_MAP.get(request.args.get("type", ""))
        or ""
    ).strip()


@app.route("/cron/trigger", methods=["GET", "POST"])
def cron_trigger():
    job_id = _extract_job_id()
    if not job_id:
        return jsonify({"ok": False, "error": "missing_job_id"}), 400

    if job_id not in SUPPORTED_EXTERNAL_JOB_IDS:
        return jsonify({"ok": False, "error": "unsupported_job_id", "job_id": job_id}), 400

    target_number = os.getenv("MY_PHONE_NUMBER")
    if not target_number:
        logger.error("Configura??o incompleta: MY_PHONE_NUMBER em falta para cron trigger.")
        return jsonify({"ok": False, "error": "missing_target_number"}), 500

    logger.info("Cron trigger externo recebido: job_id=%s", job_id)
    try:
        executed = asyncio.run(
            run_job_with_guard(
                job_id=job_id,
                source="external",
                target_number=target_number,
                driver=driver,
            )
        )
        return jsonify({"ok": True, "job_id": job_id, "executed": bool(executed)}), 200
    except Exception as exc:
        logger.error("Falha no cron trigger externo (%s): %s", job_id, exc, exc_info=True)
        return jsonify({"ok": False, "job_id": job_id, "error": "execution_failed"}), 500


@app.route("/run_cron", methods=["GET", "POST"])
def run_cron_alias():
    if request.args.get("type") == "keep_alive":
        return jsonify({"status": "alive"}), 200
    return cron_trigger()

# ==============================================================================
# 6. INICIALIZAÃ‡ÃƒO DO SERVIDOR
# ==============================================================================
if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    logger.info(f"ðŸš€ A iniciar servidor na porta {port}...")
    app.run(host='0.0.0.0', port=port)

