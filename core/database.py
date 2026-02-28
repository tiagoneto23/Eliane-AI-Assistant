import logging
import os
import sqlite3
import sys
from datetime import datetime
from typing import Any

import pytz

logger = logging.getLogger(__name__)

LOCAL_FALLBACK_DB = "data/eliane_local.db"
LISBON_TZ = pytz.timezone("Europe/Lisbon")
CLOUD_SOURCE_NAME = "Turso Cloud"
LOCAL_SOURCE_NAME = f"Base de Dados Local ({LOCAL_FALLBACK_DB})"


def _ensure_local_parent(path: str) -> None:
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)


def _connect_turso(url: str, token: str | None = None) -> Any:
    """
    Cria conexao para Turso/libSQL com assinatura resiliente.

    Tentativas de assinatura suportadas:
    - libsql.connect(url, auth_token=...)
    - libsql.connect(url, authToken=...)
    - libsql.connect(url)
    """
    import libsql  # type: ignore

    attempts: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
    if token:
        attempts.append(((url,), {"auth_token": token}))
        attempts.append(((url,), {"authToken": token}))
    attempts.append(((url,), {}))

    last_exc: Exception | None = None
    for args, kwargs in attempts:
        try:
            conn = libsql.connect(*args, **kwargs)
            try:
                conn.row_factory = sqlite3.Row
            except Exception:
                pass
            return conn
        except Exception as exc:  # pragma: no cover
            last_exc = exc
            continue

    raise RuntimeError(f"Nao foi possivel conectar ao Turso: {last_exc}")


def _connect_local(path: str = LOCAL_FALLBACK_DB) -> sqlite3.Connection:
    _ensure_local_parent(path)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def _today_lisbon_str() -> str:
    return datetime.now(LISBON_TZ).strftime("%Y-%m-%d")


def _ensure_shared_tables(conn: Any) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS cron_execution_log (
            job_id TEXT NOT NULL,
            execution_date TEXT NOT NULL,
            status TEXT NOT NULL
        )
        """
    )
    conn.commit()


def _connect_with_source() -> tuple[Any, str]:
    turso_url = os.getenv("TURSO_DATABASE_URL", "").strip()
    turso_token = os.getenv("TURSO_AUTH_TOKEN", "").strip() or None

    if turso_url and turso_token:
        try:
            conn = _connect_turso(turso_url, turso_token)
            return conn, CLOUD_SOURCE_NAME
        except Exception as exc:
            logger.error(
                "[Database] Falha ao ligar Turso (%s). A usar fallback local em %s.",
                exc,
                LOCAL_FALLBACK_DB,
                exc_info=True,
            )
    else:
        logger.warning(
            "[Database] TURSO_DATABASE_URL/TURSO_AUTH_TOKEN em falta. A usar fallback local."
        )

    return _connect_local(LOCAL_FALLBACK_DB), LOCAL_SOURCE_NAME


def _safe_terminal_print(preferred: str, fallback: str) -> None:
    try:
        print(preferred)
    except UnicodeEncodeError:
        try:
            sys.stdout.write(fallback + "\n")
        except Exception:
            logger.info(fallback)


def get_db_client() -> Any:
    """
    Retorna uma conexao de BD pronta para uso.

    Prioridade:
    1) Turso (se TURSO_DATABASE_URL existir)
    2) Fallback local em data/eliane_local.db
    """
    conn, source_name = _connect_with_source()
    if source_name == CLOUD_SOURCE_NAME:
        _safe_terminal_print(
            "[DATABASE] ☁️ Conectado ao Turso Cloud",
            "[DATABASE] Conectado ao Turso Cloud",
        )
    else:
        _safe_terminal_print(
            "[DATABASE] ⚠️ Falha na Cloud. Ativando Base de Dados Local....",
            "[DATABASE] Falha na Cloud. Ativando Base de Dados Local....",
        )
    _ensure_shared_tables(conn)
    return conn


def get_db_source_name() -> str:
    conn: Any | None = None
    try:
        conn, source_name = _connect_with_source()
        return source_name
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def has_cron_success_today(job_id: str, execution_date: str | None = None) -> bool:
    date_key = execution_date or _today_lisbon_str()
    with get_db_client() as conn:
        row = conn.execute(
            """
            SELECT 1
            FROM cron_execution_log
            WHERE job_id = ?
              AND execution_date = ?
              AND status LIKE 'success_%'
            LIMIT 1
            """,
            (job_id, date_key),
        ).fetchone()
    return bool(row)


def register_cron_execution(job_id: str, status: str, execution_date: str | None = None) -> None:
    date_key = execution_date or _today_lisbon_str()
    with get_db_client() as conn:
        conn.execute(
            """
            INSERT INTO cron_execution_log (job_id, execution_date, status)
            VALUES (?, ?, ?)
            """,
            (job_id, date_key, status),
        )
        conn.commit()
