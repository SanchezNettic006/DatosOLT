from __future__ import annotations

import logging
import random
import time
from datetime import datetime
from pathlib import Path

from src.config import get_settings
from src.db import get_connection
from src.repositories.onu_senal_repository import upsert_onu_signals_current
from src.smartolt_client import SmartOltClient


LOG_RETENTION_DAYS = 30
LOG_KEEP_MAX_FILES = 60
JITTER_MAX_SECONDS = 1.5
BLOCK_BACKOFF_SECONDS = 12


def _cleanup_old_logs(logs_dir: Path, retention_days: int, keep_max_files: int) -> None:
    now = time.time()
    max_age_seconds = retention_days * 24 * 60 * 60

    files = sorted(
        logs_dir.glob("sync_onu_senales_*.log"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )

    for file_path in files:
        file_age_seconds = now - file_path.stat().st_mtime
        if file_age_seconds > max_age_seconds:
            file_path.unlink(missing_ok=True)

    files = sorted(
        logs_dir.glob("sync_onu_senales_*.log"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for file_path in files[keep_max_files:]:
        file_path.unlink(missing_ok=True)


def _build_logger() -> tuple[logging.Logger, Path]:
    logs_dir = Path("logs") / "sync_onu_senales"
    logs_dir.mkdir(parents=True, exist_ok=True)
    _cleanup_old_logs(logs_dir, LOG_RETENTION_DAYS, LOG_KEEP_MAX_FILES)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = logs_dir / f"sync_onu_senales_{timestamp}.log"

    logger = logging.getLogger(f"sync_onu_senales.{timestamp}")
    logger.propagate = False

    logger.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger, log_path


def _paced_sleep() -> None:
    time.sleep(random.uniform(0.0, JITTER_MAX_SECONDS))


def _is_rate_limit_error(message: str) -> bool:
    lower = message.lower()
    return (
        "429" in message
        or ("403" in message and "forbidden" in lower)
        or "temporarily blocked" in lower
        or "rate limit" in lower
    )


def _get_olt_ids(conn) -> list[int]:
    with conn.cursor() as cur:
        cur.execute("SELECT id_olt FROM olt_lista ORDER BY id_olt")
        rows = cur.fetchall()
    return [int(row[0]) for row in rows]


def main() -> None:
    logger, log_path = _build_logger()
    started = time.perf_counter()
    settings = get_settings()

    client = SmartOltClient(
        base_url=settings.smartolt_base_url,
        api_key=settings.smartolt_api_key,
        api_key_header=settings.smartolt_api_key_header,
        timeout_seconds=settings.smartolt_timeout_seconds,
    )

    with get_connection(settings.db_dsn) as conn:
        olt_ids = _get_olt_ids(conn)
        total_calls = 0
        total_onus = 0
        total_rows = 0
        failed_olts: list[tuple[int, str]] = []

        logger.info("Inicio sync ONU senales. OLTs=%s", len(olt_ids))
        logger.info("Jitter entre llamadas: max=%ss", JITTER_MAX_SECONDS)

        for olt_id in olt_ids:
            attempts = 0
            while attempts < 2:
                try:
                    _paced_sleep()
                    total_calls += 1
                    with conn.transaction():
                        signals = client.get_onus_signals(olt_id=olt_id)
                        total_onus += len(signals)
                        total_rows += upsert_onu_signals_current(conn, signals)
                    logger.info("olt_id=%s procesada. ONUs=%s", olt_id, len(signals))
                    break
                except Exception as exc:
                    attempts += 1
                    message = str(exc)
                    if _is_rate_limit_error(message) and attempts < 2:
                        logger.warning(
                            "Rate limit detectado en olt_id=%s. Esperando %s s y reintentando.",
                            olt_id,
                            BLOCK_BACKOFF_SECONDS,
                        )
                        time.sleep(BLOCK_BACKOFF_SECONDS)
                        continue

                    failed_olts.append((olt_id, message))
                    logger.error("Error en olt_id=%s: %s", olt_id, exc)
                    break

    duration_seconds = round(time.perf_counter() - started, 2)
    logger.info("OLTs procesadas: %s", len(olt_ids))
    logger.info("Llamadas a endpoint: %s", total_calls)
    logger.info("ONUs recibidas: %s", total_onus)
    logger.info("Filas ONU procesadas: %s", total_rows)
    logger.info("OLTs con error: %s", len(failed_olts))
    logger.info("Duracion (s): %s", duration_seconds)
    logger.info("Archivo de log: %s", log_path)

    if failed_olts:
        logger.info("Detalle de errores:")
        for olt_id, err in failed_olts:
            logger.info("- olt_id=%s: %s", olt_id, err)


if __name__ == "__main__":
    main()
