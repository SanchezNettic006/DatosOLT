from __future__ import annotations

from src.config import get_settings
from src.db import get_connection
from src.repositories.olt_repository import upsert_olts
from src.smartolt_client import SmartOltClient


def main() -> None:
    settings = get_settings()

    client = SmartOltClient(
        base_url=settings.smartolt_base_url,
        api_key=settings.smartolt_api_key,
        api_key_header=settings.smartolt_api_key_header,
        timeout_seconds=settings.smartolt_timeout_seconds,
    )

    olts = client.get_olts()

    with get_connection(settings.db_dsn) as conn:
        processed = upsert_olts(conn, olts)

    print(f"OLTs obtenidas: {len(olts)}")
    print(f"Filas procesadas: {processed}")


if __name__ == "__main__":
    main()
