"""Este script se encarga de tomar un snapshot semanal de los datos actuales de las ONUs y almacenarlos
 en una tabla de historial semanal."""
from __future__ import annotations 
from datetime import date

from src.config import get_settings
from src.db import get_connection
from src.repositories.onu_historial_repository import (
    ensure_weekly_history_table,
    get_week_start,
    snapshot_current_to_week,
)


def main() -> None:
    settings = get_settings()  # variables del sistema como db_dsn, smartolt_api_key, etc
    week_start = get_week_start(date.today()) # obtiene el lunes de la semana actual

    with get_connection(settings.db_dsn) as conn: # obtiene una conexión a la base de datos usando el DSN configurado
        ensure_weekly_history_table(conn) # se asegura de que la tabla de historial semanal exista, si no la crea
        rows = snapshot_current_to_week(conn, week_start) # realiza el snapshot de los datos actuales a la semana especificada

    print(f"Semana snapshot: {week_start}")
    print(f"Filas historiales procesadas: {rows}")


if __name__ == "__main__":
    main()
