from __future__ import annotations

from datetime import date, timedelta

import psycopg


def get_week_start(day: date | None = None) -> date:
    current = day or date.today()
    return current - timedelta(days=current.weekday())


def ensure_weekly_history_table(conn: psycopg.Connection) -> None:
    sql = """
    CREATE TABLE IF NOT EXISTS onu_senal_historial_semanal (
        id BIGSERIAL PRIMARY KEY,
        snapshot_week DATE NOT NULL,
        id_unico_externo VARCHAR(120) NOT NULL,
        numero_serie VARCHAR(120),
        id_olt INTEGER,
        tarjeta INTEGER,
        puerto INTEGER,
        onu INTEGER,
        id_zona VARCHAR(120),
        nombre VARCHAR(200),
        direccion VARCHAR(250),
        contacto VARCHAR(120),
        id_odb VARCHAR(120),
        senal_1310 VARCHAR(40),
        senal_principal VARCHAR(40),
        senal_1490 VARCHAR(40),
        fecha_carga TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        payload_json JSONB,
        CONSTRAINT uq_onu_historial_week_ext UNIQUE (snapshot_week, id_unico_externo)
    )
    """

    with conn.cursor() as cur:
        cur.execute(sql)


def snapshot_current_to_week(conn: psycopg.Connection, snapshot_week: date) -> int:
    sql = """
    INSERT INTO onu_senal_historial_semanal (
        snapshot_week,
        id_unico_externo,
        numero_serie,
        id_olt,
        tarjeta,
        puerto,
        onu,
        id_zona,
        nombre,
        direccion,
        contacto,
        id_odb,
        senal_1310,
        senal_principal,
        senal_1490,
        fecha_carga,
        payload_json
    )
    SELECT
        %(snapshot_week)s,
        a.id_unico_externo,
        a.numero_serie,
        a.id_olt,
        a.tarjeta,
        a.puerto,
        a.onu,
        a.id_zona,
        a.nombre,
        a.direccion,
        a.contacto,
        a.id_odb,
        a.senal_1310,
        a.senal_principal,
        a.senal_1490,
        NOW(),
        a.payload_json
    FROM onu_senal_actual a
    ON CONFLICT (snapshot_week, id_unico_externo)
    DO UPDATE SET
        numero_serie = EXCLUDED.numero_serie,
        id_olt = EXCLUDED.id_olt,
        tarjeta = EXCLUDED.tarjeta,
        puerto = EXCLUDED.puerto,
        onu = EXCLUDED.onu,
        id_zona = EXCLUDED.id_zona,
        nombre = EXCLUDED.nombre,
        direccion = EXCLUDED.direccion,
        contacto = EXCLUDED.contacto,
        id_odb = EXCLUDED.id_odb,
        senal_1310 = EXCLUDED.senal_1310,
        senal_principal = EXCLUDED.senal_principal,
        senal_1490 = EXCLUDED.senal_1490,
        fecha_carga = NOW(),
        payload_json = EXCLUDED.payload_json
    """

    with conn.cursor() as cur:
        cur.execute(sql, {"snapshot_week": snapshot_week})
        cur.execute(
            """
            SELECT COUNT(*)
            FROM onu_senal_historial_semanal
            WHERE snapshot_week = %(snapshot_week)s
            """,
            {"snapshot_week": snapshot_week},
        )
        total = cur.fetchone()[0]
    return int(total)
