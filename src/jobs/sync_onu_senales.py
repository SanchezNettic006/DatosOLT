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
MAX_CALLS_PER_SECOND = 8.0
JITTER_MAX_SECONDS = 0.06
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
    base_delay = 1.0 / MAX_CALLS_PER_SECOND
    time.sleep(base_delay + random.uniform(0.0, JITTER_MAX_SECONDS))


def _is_rate_limit_error(message: str) -> bool:
    lower = message.lower()
    return (
        "429" in message
        or ("403" in message and "forbidden" in lower)
        or "temporarily blocked" in lower
        or "rate limit" in lower
    )


def _get_pon_targets(conn) -> list[tuple[int, int, int]]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT DISTINCT id_olt, tarjeta, puerto_pon
            FROM olt_puerto_detalle
            WHERE tipo_pon IS NOT NULL
              AND tarjeta IS NOT NULL
              AND puerto_pon IS NOT NULL
            ORDER BY id_olt, tarjeta, puerto_pon
            """
        )
        rows = cur.fetchall()

    targets: list[tuple[int, int, int]] = []
    for id_olt, tarjeta, puerto_pon in rows:
        try:
            targets.append((int(id_olt), int(tarjeta), int(puerto_pon)))
        except (TypeError, ValueError):
            continue

    return targets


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
        targets = _get_pon_targets(conn)
        total_calls = 0
        total_onus = 0
        total_rows = 0
        failed_targets: list[tuple[int, int, int, str]] = []

        logger.info("Inicio sync ONU senales. objetivos=%s", len(targets))
        logger.info(
            "Control API activo: max_calls_per_second=%s, jitter_max_seconds=%s",
            MAX_CALLS_PER_SECOND,
            JITTER_MAX_SECONDS,
        )

        for olt_id, board, port in targets:
            attempts = 0
            while attempts < 2:
                try:
                    _paced_sleep()
                    total_calls += 1
                    with conn.transaction():
                        signals = client.get_onus_signals(olt_id=olt_id, board=board, port=port)
                        total_onus += len(signals)
                        total_rows += upsert_onu_signals_current(conn, signals)
                    break
                except Exception as exc:
                    attempts += 1
                    message = str(exc)
                    if _is_rate_limit_error(message) and attempts < 2:
                        logger.warning(
                            "Rate limit detectado en olt_id=%s board=%s port=%s. Esperando %s s y reintentando.",
                            olt_id,
                            board,
                            port,
                            BLOCK_BACKOFF_SECONDS,
                        )
                        time.sleep(BLOCK_BACKOFF_SECONDS)
                        continue

                    failed_targets.append((olt_id, board, port, message))
                    logger.error(
                        "Error en objetivo olt_id=%s board=%s port=%s: %s",
                        olt_id,
                        board,
                        port,
                        exc,
                    )
                    break

    duration_seconds = round(time.perf_counter() - started, 2)
    logger.info("Objetivos PON procesados: %s", len(targets))
    logger.info("Llamadas a endpoint: %s", total_calls)
    logger.info("ONUs recibidas: %s", total_onus)
    logger.info("Filas ONU procesadas: %s", total_rows)
    logger.info("Objetivos con error: %s", len(failed_targets))
    logger.info("Duracion (s): %s", duration_seconds)
    logger.info("Archivo de log: %s", log_path)

    if failed_targets:
        logger.info("Detalle de errores (maximo 10):")
        for olt_id, board, port, err in failed_targets[:10]:
            logger.info("- olt_id=%s, board=%s, port=%s: %s", olt_id, board, port, err)


if __name__ == "__main__":
    main()
