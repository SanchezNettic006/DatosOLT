""" Job para sincronizar los puertos PON de las OLTs desde SmartOLT a la base de datos local."""

from __future__ import annotations # Para permitir anotaciones de tipo más flexibles (Python 3.7+)

# estos importe sirven para que el job se pueda ejecutar desde la línea de comandos sin problemas de importación,
from src.config import get_settings 
from src.db import get_connection
from src.repositories.olt_puerto_repository import upsert_olt_pon_ports_details
from src.smartolt_client import SmartOltClient

# Función auxiliar para obtener la lista de IDs de OLTs desde la base de datos
def _get_olt_ids(conn) -> list[int]:
    with conn.cursor() as cur:
        cur.execute("SELECT id_olt FROM olt_lista ORDER BY id_olt")
        rows = cur.fetchall()
    return [int(row[0]) for row in rows]


def main() -> None:
    settings = get_settings() # Cargar la configuración desde el archivo .env 

    # Crear una instancia del cliente de SmartOLT con la configuración cargada
    client = SmartOltClient(
        base_url=settings.smartolt_base_url,
        api_key=settings.smartolt_api_key,
        api_key_header=settings.smartolt_api_key_header,
        timeout_seconds=settings.smartolt_timeout_seconds,
    )

    with get_connection(settings.db_dsn) as conn:
        olt_ids = _get_olt_ids(conn)
        total_ports = 0
        total_rows = 0

        for olt_id in olt_ids:
            details = client.get_olt_pon_ports_details(olt_id)
            total_ports += len(details)
            total_rows += upsert_olt_pon_ports_details(conn, details)

    print(f"OLTs procesadas: {len(olt_ids)}")
    print(f"Puertos PON recibidos: {total_ports}")
    print(f"Filas puerto procesadas: {total_rows}")


if __name__ == "__main__":
    main()
