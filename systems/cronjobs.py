import asyncio
import datetime
import logging
import os
import sqlite3

import pytz

from core.database import get_db_client, has_cron_success_today, register_cron_execution
from systems.goals import GoalsAndTasksManager
from systems.hitchens import HitchensExtension
from systems.morning_briefing import MorningBriefing
from systems.whatsapp_driver import WhatsAppDriver

try:
    from systems.fomo_radar import FomoRadar

    _FOMO_AVAILABLE = True
except ImportError as exc:
    _FOMO_AVAILABLE = False
    logging.warning(
        "[Cronjobs] FomoRadar indisponivel - jobs de radar serao silenciados. Detalhe: %s",
        exc,
    )

try:
    from systems.ballknowledge import AriadneEngine

    _ARIADNE_AVAILABLE = True
except ImportError as exc:
    _ARIADNE_AVAILABLE = False
    logging.warning(
        "[Cronjobs] Ariadne indisponivel - jobs de conhecimento serao silenciados. Detalhe: %s",
        exc,
    )

try:
    from systems.introspection import (
        IntrospectionEngine,
        trigger_identity_abyss,
        trigger_sunday_debrief,
    )

    _INTROSPECTION_AVAILABLE = True
except ImportError as exc:
    _INTROSPECTION_AVAILABLE = False
    logging.warning(
        "[Cronjobs] Introspection indisponivel - modulos 5 e 7 serao silenciados. Detalhe: %s",
        exc,
    )


logger = logging.getLogger(__name__)
TIMEZONE = pytz.timezone("Europe/Lisbon")
WHATSAPP_MAX_CHARS = 1400
SUPPORTED_EXTERNAL_JOB_IDS = {
    "morning_briefing",
    "task_reminder",
    "ariadne",
    "fomo_ligeiro",
    "fomo_pesado",
    "hitchens",
    "sunday_debrief",
    "identity_abyss",
}


def _get_app_url() -> str:
    return (os.getenv("APP_URL", "http://localhost:5000") or "http://localhost:5000").rstrip("/")


def build_external_cron_link(job_id: str) -> str:
    safe_job_id = str(job_id or "").strip()
    return f"{_get_app_url()}/cron/trigger?job_id={safe_job_id}"


def _resolve_target_number(explicit: str | None = None) -> str | None:
    return explicit or os.getenv("MY_PHONE_NUMBER")


def _split_message(text: str, max_len: int = WHATSAPP_MAX_CHARS) -> list[str]:
    if len(text) <= max_len:
        return [text]

    chunks: list[str] = []
    current_chunk: list[str] = []
    current_len = 0

    for line in text.split("\n"):
        line_len = len(line) + 1
        if current_chunk and current_len + line_len > max_len:
            chunks.append("\n".join(current_chunk))
            current_chunk = [line]
            current_len = line_len
        else:
            current_chunk.append(line)
            current_len += line_len

    if current_chunk:
        chunks.append("\n".join(current_chunk))
    return chunks


async def _send_whatsapp_chunks(driver: WhatsAppDriver, to_number: str, text: str) -> None:
    for chunk in _split_message(text):
        if not chunk.strip():
            continue
        await asyncio.to_thread(driver.send_text, to_number, chunk)


def _format_ariadne_drop(drop: dict) -> str:
    category_display = str(drop.get("category", "geral")).replace("_", " ").title()
    thread_id = drop.get("thread_id", "?")
    position = drop.get("position", "?")
    return (
        f"ðŸ§µ *FIO DE ARIADNE* â€” {category_display}\n"
        f"Thread #{thread_id} Â· Drop {position}\n\n"
        f"{drop.get('content', '')}"
    )


# ---------------------------------------------------------------------------
# FUNÃ‡Ã•ES DE ENVIO
# ---------------------------------------------------------------------------

async def send_morning_briefing(target_number: str | None = None, driver: WhatsAppDriver | None = None):
    target = _resolve_target_number(target_number)
    if not target:
        logger.error("[MorningBriefing] Numero de destino nao configurado.")
        return

    wa = driver or WhatsAppDriver()
    try:
        briefing = MorningBriefing()
        text, image_path = await briefing.run()
        await _send_whatsapp_chunks(wa, target, text)

        if image_path:
            logger.info("[MorningBriefing] Moodboard gerado localmente: %s", image_path)
            await _send_whatsapp_chunks(
                wa,
                target,
                f"(Moodboard gerado localmente: {image_path})",
            )
    except Exception as exc:
        logger.error("[MorningBriefing] Erro no envio: %s", exc, exc_info=True)


async def send_hitchens_challenge(target_number: str | None = None, driver: WhatsAppDriver | None = None):
    target = _resolve_target_number(target_number)
    if not target:
        logger.error("[HitchensChallenge] Numero de destino nao configurado.")
        return

    wa = driver or WhatsAppDriver()
    try:
        arena = HitchensExtension()
        intro = await arena.start_debate()
        await _send_whatsapp_chunks(wa, target, f"DESAFIO ALEATORIO\n\n{intro}")
    except Exception as exc:
        logger.error("[HitchensChallenge] Erro no desafio: %s", exc, exc_info=True)


async def send_task_reminder(target_number: str | None = None, driver: WhatsAppDriver | None = None):
    target = _resolve_target_number(target_number)
    if not target:
        logger.error("[TaskReminder] Numero de destino nao configurado.")
        return

    wa = driver or WhatsAppDriver()
    try:
        manager = GoalsAndTasksManager()
        status = await asyncio.to_thread(manager.list_all)
        await _send_whatsapp_chunks(wa, target, f"Check das 14h - o que ainda falta fazer?\n\n{status}")
    except Exception as exc:
        logger.error("[TaskReminder] Erro no reminder: %s", exc, exc_info=True)


async def send_long_term_goals(target_number: str | None = None, driver: WhatsAppDriver | None = None):
    target = _resolve_target_number(target_number)
    if not target:
        logger.error("[LongTermGoals] Numero de destino nao configurado.")
        return

    wa = driver or WhatsAppDriver()
    try:
        manager = GoalsAndTasksManager()
        goals_rows = await asyncio.to_thread(
            manager.memory.fetchall,
            "SELECT name FROM goals ORDER BY id",
        )
        goals = [row["name"] for row in goals_rows]

        if not goals:
            msg = "Nao tens objetivos de longo prazo definidos."
        else:
            msg = "Lembra-te do longo prazo:\n" + "\n".join([f"- {goal}" for goal in goals[:20]])
        await _send_whatsapp_chunks(wa, target, msg)
    except Exception as exc:
        logger.error("[LongTermGoals] Erro no envio: %s", exc, exc_info=True)


async def run_ariadne_daily(
    target_number: str | None = None,
    driver: WhatsAppDriver | None = None,
) -> None:
    target = _resolve_target_number(target_number)
    if not target:
        logger.error("[Ariadne] Numero de destino nao configurado.")
        return

    wa = driver or WhatsAppDriver()
    if not _ARIADNE_AVAILABLE:
        await _send_whatsapp_chunks(
            wa,
            target,
            "Ariadne indisponivel. Verifica a instalacao de systems/ballknowledge.py",
        )
        return

    try:
        engine = AriadneEngine()
        await asyncio.to_thread(engine.seed)

        delivered = 0
        for _ in range(4):
            drop = await asyncio.to_thread(engine.get_next_drop)
            if not drop:
                break

            message = _format_ariadne_drop(drop)
            await _send_whatsapp_chunks(wa, target, message)
            await asyncio.to_thread(engine.mark_delivered, int(drop["id"]))
            delivered += 1
            logger.info(
                "[Ariadne] Drop entregue e marcado. thread=%s position=%s",
                drop.get("thread_id"),
                drop.get("position"),
            )
            if delivered < 4:
                await asyncio.sleep(8)

        if delivered == 0:
            logger.info("[Ariadne] Sem drops pendentes para entrega.")
            await _send_whatsapp_chunks(wa, target, "Ariadne: sem novos fios hoje.")
    except Exception as exc:
        logger.error("[Ariadne] Erro no envio do drop: %s", exc, exc_info=True)
        await _send_whatsapp_chunks(
            wa,
            target,
            "Ariadne falhou com erro tecnico. Consulta os logs.",
        )


async def run_sunday_debrief(
    target_number: str | None = None,
    driver: WhatsAppDriver | None = None,
) -> None:
    target = _resolve_target_number(target_number)
    if not target:
        logger.error("[SundayDebrief] Numero de destino nao configurado.")
        return

    wa = driver or WhatsAppDriver()
    if not _INTROSPECTION_AVAILABLE:
        await _send_whatsapp_chunks(wa, target, "Introspection module indisponivel.")
        return

    try:
        message = await asyncio.to_thread(trigger_sunday_debrief)
        await _send_whatsapp_chunks(wa, target, message)
        logger.info("[SundayDebrief] Prompt enviado e estado pendente ativado.")
    except Exception as exc:
        logger.error("[SundayDebrief] Erro no envio: %s", exc, exc_info=True)


async def run_identity_abyss(
    target_number: str | None = None,
    driver: WhatsAppDriver | None = None,
) -> None:
    target = _resolve_target_number(target_number)
    if not target:
        logger.error("[IdentityAbyss] Numero de destino nao configurado.")
        return

    wa = driver or WhatsAppDriver()
    if not _INTROSPECTION_AVAILABLE:
        await _send_whatsapp_chunks(wa, target, "Introspection module indisponivel.")
        return

    try:
        message = await asyncio.to_thread(trigger_identity_abyss)
        await _send_whatsapp_chunks(wa, target, message)
        logger.info("[IdentityAbyss] Prompt enviado e estado pendente ativado.")
    except Exception as exc:
        logger.error("[IdentityAbyss] Erro no envio: %s", exc, exc_info=True)


async def run_fomo_ligeiro(target_number: str | None = None, driver: WhatsAppDriver | None = None):
    target = _resolve_target_number(target_number)
    if not target:
        logger.error("[FomoLigeiro] Numero de destino nao configurado.")
        return

    wa = driver or WhatsAppDriver()
    if not _FOMO_AVAILABLE:
        await _send_whatsapp_chunks(wa, target, "FomoRadar indisponivel. Verifica a instalacao.")
        return

    try:
        logger.info("[FomoLigeiro] A iniciar patrulha ligeira...")
        radar = FomoRadar()
        report: str = await asyncio.to_thread(radar.run_patrol, "ligeiro")
        if not report or not report.strip():
            report = "Patrulha ligeira concluida. Sem novidades urgentes."
        await _send_whatsapp_chunks(wa, target, report)
    except Exception as exc:
        logger.error("[FomoLigeiro] Erro na patrulha: %s", exc, exc_info=True)
        await _send_whatsapp_chunks(
            wa,
            target,
            "FomoRadar ligeiro falhou com erro tecnico. Consulta os logs.",
        )


async def run_fomo_pesado(target_number: str | None = None, driver: WhatsAppDriver | None = None):
    target = _resolve_target_number(target_number)
    if not target:
        logger.error("[FomoPesado] Numero de destino nao configurado.")
        return

    wa = driver or WhatsAppDriver()
    if not _FOMO_AVAILABLE:
        await _send_whatsapp_chunks(wa, target, "FomoRadar pesado indisponivel. Verifica a instalacao.")
        return

    try:
        await _send_whatsapp_chunks(wa, target, "FomoRadar: iniciando patrulha pesada...")
        radar = FomoRadar()
        report: str = await asyncio.to_thread(radar.run_patrol, "pesado")
        if not report or not report.strip():
            report = "Patrulha pesada concluida. Cofre atualizado."
        await _send_whatsapp_chunks(wa, target, report)
    except Exception as exc:
        logger.error("[FomoPesado] Erro na patrulha: %s", exc, exc_info=True)
        await _send_whatsapp_chunks(
            wa,
            target,
            "FomoRadar pesado falhou com erro tecnico. Consulta os logs.",
        )


def _build_vault_report() -> str:
    lines: list[str] = []
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines.append(f"Vault report @ {now}")

    tracked_tables = [
        ("eventos", "FOMO"),
        ("tasks", "MEMORY"),
        ("goals", "MEMORY"),
        ("habits", "MEMORY"),
        ("study_sessions", "MEMORY"),
        ("threads", "ARIADNE"),
        ("sunday_debriefs", "INTROSPECTION"),
        ("identity_abyss", "INTROSPECTION"),
    ]

    try:
        with get_db_client() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
            tables = [row[0] for row in cursor.fetchall()]
            lines.append(f"- DB: OK | tabelas={len(tables)}")

            for table, label in tracked_tables:
                if table not in tables:
                    lines.append(f"  - {label}.{table}: tabela ausente")
                    continue
                cursor.execute(f"SELECT COUNT(1) FROM {table}")
                count = int(cursor.fetchone()[0])
                lines.append(f"  - {label}.{table}: {count} registos")
    except Exception as exc:
        lines.append(f"- DB: erro ao ler base unificada ({exc})")

    return "\n".join(lines)


def _reset_fomo_vault_sync() -> str:
    try:
        with get_db_client() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='eventos'"
            )
            if not cursor.fetchone():
                return "FOMO vault: tabela 'eventos' nao existe."

            cursor.execute("SELECT COUNT(1) FROM eventos")
            before = int(cursor.fetchone()[0])
            cursor.execute("DELETE FROM eventos")
            conn.commit()
            return f"FOMO vault reset concluido. Registos removidos: {before}."
    except Exception as exc:
        return f"FOMO vault reset falhou: {exc}"


def _inspect_fomo_vault_sync() -> str:
    lines = ["FOMO vault inspection"]
    try:
        with get_db_client() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute(
                "SELECT categoria, COUNT(1) AS total FROM eventos GROUP BY categoria ORDER BY total DESC"
            )
            rows = cursor.fetchall()
            if rows:
                lines.append("Por categoria:")
                for row in rows:
                    categoria = row["categoria"] or "SEM_CATEGORIA"
                    lines.append(f"- {categoria}: {row['total']}")
            else:
                lines.append("Sem eventos no vault.")

            cursor.execute(
                """
                SELECT id, titulo, categoria, cidade, data_evento, link
                FROM eventos
                ORDER BY id DESC
                LIMIT 5
                """
            )
            latest = cursor.fetchall()
            if latest:
                lines.append("")
                lines.append("Ultimos 5 inseridos:")
                for row in latest:
                    lines.append(
                        f"- #{row['id']} | {row['titulo']} | {row['categoria'] or 'GERAL'} | "
                        f"{row['cidade'] or '?'} | {row['data_evento'] or 'data a confirmar'} | {row['link'] or 'sem link'}"
                    )
    except Exception as exc:
        return f"FOMO vault inspect falhou: {exc}"

    return "\n".join(lines)


async def send_vault_report(target_number: str | None = None, driver: WhatsAppDriver | None = None):
    target = _resolve_target_number(target_number)
    if not target:
        logger.error("[Vault] Numero de destino nao configurado.")
        return

    wa = driver or WhatsAppDriver()
    report = await asyncio.to_thread(_build_vault_report)
    await _send_whatsapp_chunks(wa, target, report)


async def reset_fomo_vault(target_number: str | None = None, driver: WhatsAppDriver | None = None):
    target = _resolve_target_number(target_number)
    if not target:
        logger.error("[ResetVault] Numero de destino nao configurado.")
        return

    wa = driver or WhatsAppDriver()
    report = await asyncio.to_thread(_reset_fomo_vault_sync)
    await _send_whatsapp_chunks(wa, target, report)


async def send_inspect_report(target_number: str | None = None, driver: WhatsAppDriver | None = None):
    target = _resolve_target_number(target_number)
    if not target:
        logger.error("[InspectVault] Numero de destino nao configurado.")
        return

    wa = driver or WhatsAppDriver()
    report = await asyncio.to_thread(_inspect_fomo_vault_sync)
    await _send_whatsapp_chunks(wa, target, report)


# ---------------------------------------------------------------------------
# COMMAND HANDLER
# ---------------------------------------------------------------------------

def detect_whatsapp_command(user_text: str) -> str | None:
    normalized = " ".join((user_text or "").lower().strip().split())
    if not normalized:
        return None

    if normalized in {"/reset_vault", "reset_vault"}:
        return "reset_vault"
    if normalized in {"/inspect", "inspect"}:
        return "inspect"
    if "fomo pesado" in normalized:
        return "fomo_pesado"
    if "fomo ligeiro" in normalized or "fomo leve" in normalized:
        return "fomo_ligeiro"
    if normalized.startswith("briefing") or normalized == "bom dia":
        return "briefing"
    if normalized.startswith("vault") or normalized == "cofre":
        return "vault"
    if normalized in {"fio", "ariadne", "conhecimento", "/fio", "proximo fio"}:
        return "ariadne"
    return None


async def handle_whatsapp_command(
    user_text: str,
    target_number: str | None = None,
    driver: WhatsAppDriver | None = None,
) -> bool:
    command = detect_whatsapp_command(user_text)
    if command:
        if command == "briefing":
            await send_morning_briefing(target_number=target_number, driver=driver)
            return True
        if command == "fomo_ligeiro":
            await run_fomo_ligeiro(target_number=target_number, driver=driver)
            return True
        if command == "fomo_pesado":
            await run_fomo_pesado(target_number=target_number, driver=driver)
            return True
        if command == "vault":
            await send_vault_report(target_number=target_number, driver=driver)
            return True
        if command == "reset_vault":
            await reset_fomo_vault(target_number=target_number, driver=driver)
            return True
        if command == "inspect":
            await send_inspect_report(target_number=target_number, driver=driver)
            return True
        if command == "ariadne":
            await run_ariadne_daily(target_number=target_number, driver=driver)
            return True
        return False

    # Intercetor de introspecao: se houver pergunta pendente em estado, guarda resposta
    # antes de qualquer passagem ao cerebro.
    if _INTROSPECTION_AVAILABLE:
        try:
            engine = IntrospectionEngine()
            acknowledgement = await asyncio.to_thread(engine.maybe_capture_response, user_text)
            if acknowledgement:
                target = _resolve_target_number(target_number)
                if not target:
                    logger.error("[Introspection] Numero de destino nao configurado para ACK.")
                    return True
                wa = driver or WhatsAppDriver()
                await _send_whatsapp_chunks(wa, target, acknowledgement)
                return True
        except Exception as exc:
            logger.error("[Introspection] Falha no intercetor de respostas: %s", exc, exc_info=True)

    return False


# ---------------------------------------------------------------------------
# CRON DISPATCH + DUPLO GATILHO
# ---------------------------------------------------------------------------

async def execute_scheduled_job(
    job_id: str,
    target_number: str | None = None,
    driver: WhatsAppDriver | None = None,
) -> None:
    if job_id == "morning_briefing":
        await send_morning_briefing(target_number=target_number, driver=driver)
        return
    if job_id == "task_reminder":
        await send_task_reminder(target_number=target_number, driver=driver)
        return
    if job_id == "ariadne":
        await run_ariadne_daily(target_number=target_number, driver=driver)
        return
    if job_id == "fomo_ligeiro":
        await run_fomo_ligeiro(target_number=target_number, driver=driver)
        return
    if job_id == "fomo_pesado":
        await run_fomo_pesado(target_number=target_number, driver=driver)
        return
    if job_id == "hitchens":
        await send_hitchens_challenge(target_number=target_number, driver=driver)
        return
    if job_id == "sunday_debrief":
        await run_sunday_debrief(target_number=target_number, driver=driver)
        return
    if job_id == "identity_abyss":
        await run_identity_abyss(target_number=target_number, driver=driver)
        return
    raise ValueError(f"job_id nao suportado: {job_id}")


async def run_job_with_guard(
    job_id: str,
    source: str,
    target_number: str | None = None,
    driver: WhatsAppDriver | None = None,
) -> bool:
    if job_id not in SUPPORTED_EXTERNAL_JOB_IDS:
        raise ValueError(f"job_id nao suportado: {job_id}")

    already_done = await asyncio.to_thread(has_cron_success_today, job_id)
    if already_done:
        await asyncio.to_thread(register_cron_execution, job_id, f"skipped_{source}")
        logger.info("[CronGuard] Ignorado %s (%s): job ja executado com sucesso hoje.", job_id, source)
        return False

    try:
        await execute_scheduled_job(job_id, target_number=target_number, driver=driver)
        await asyncio.to_thread(register_cron_execution, job_id, f"success_{source}")
        logger.info("[CronGuard] Execucao concluida %s (%s).", job_id, source)
        return True
    except Exception:
        await asyncio.to_thread(register_cron_execution, job_id, f"failed_{source}")
        logger.error("[CronGuard] Falha na execucao %s (%s).", job_id, source, exc_info=True)
        raise


# ---------------------------------------------------------------------------
# SCHEDULER SETUP
# ---------------------------------------------------------------------------

def setup_all_cron_jobs(scheduler, target_number: str | None = None):
    """
    Regista APENAS os jobs de fallback interno (+15min face ao gatilho externo).
    Todos passam pelo semaforo cron_execution_log para evitar duplicados.
    """
    if not hasattr(scheduler, "add_job"):
        raise TypeError("scheduler precisa de implementar add_job().")

    scheduler.add_job(
        lambda: asyncio.run(
            run_job_with_guard(
                "morning_briefing",
                source="fallback",
                target_number=target_number,
            )
        ),
        trigger="cron",
        hour=7,
        minute=15,
        timezone=TIMEZONE,
        id="morning_briefing_fallback",
        replace_existing=True,
    )

    scheduler.add_job(
        lambda: asyncio.run(
            run_job_with_guard(
                "ariadne",
                source="fallback",
                target_number=target_number,
            )
        ),
        trigger="cron",
        hour=16,
        minute=15,
        timezone=TIMEZONE,
        id="ariadne_fallback",
        replace_existing=True,
    )

    scheduler.add_job(
        lambda: asyncio.run(
            run_job_with_guard(
                "task_reminder",
                source="fallback",
                target_number=target_number,
            )
        ),
        trigger="cron",
        hour=14,
        minute=15,
        timezone=TIMEZONE,
        id="task_reminder_fallback",
        replace_existing=True,
    )

    scheduler.add_job(
        lambda: asyncio.run(
            run_job_with_guard(
                "fomo_ligeiro",
                source="fallback",
                target_number=target_number,
            )
        ),
        trigger="cron",
        hour=18,
        minute=45,
        timezone=TIMEZONE,
        id="fomo_ligeiro_fallback",
        replace_existing=True,
    )

    scheduler.add_job(
        lambda: asyncio.run(
            run_job_with_guard(
                "fomo_pesado",
                source="fallback",
                target_number=target_number,
            )
        ),
        trigger="cron",
        day_of_week="sun",
        hour=3,
        minute=15,
        timezone=TIMEZONE,
        id="fomo_pesado_fallback",
        replace_existing=True,
    )

    scheduler.add_job(
        lambda: asyncio.run(
            run_job_with_guard(
                "hitchens",
                source="fallback",
                target_number=target_number,
            )
        ),
        trigger="cron",
        hour=19,
        minute=15,
        timezone=TIMEZONE,
        id="hitchens_fallback",
        replace_existing=True,
    )

    scheduler.add_job(
        lambda: asyncio.run(
            run_job_with_guard(
                "sunday_debrief",
                source="fallback",
                target_number=target_number,
            )
        ),
        trigger="cron",
        day_of_week="sun",
        hour=21,
        minute=15,
        timezone=TIMEZONE,
        id="sunday_debrief_fallback",
        replace_existing=True,
    )

    for job_id in sorted(SUPPORTED_EXTERNAL_JOB_IDS):
        logger.info("[Cronjobs] Trigger externo [%s]: %s", job_id, build_external_cron_link(job_id))

