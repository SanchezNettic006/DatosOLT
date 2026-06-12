from __future__ import annotations

import psycopg
from psycopg.types.json import Json

from src.models import Olt


def upsert_olts(conn: psycopg.Connection, olts: list[Olt]) -> int:
    if not olts:
        return 0

    update_sql = """
    UPDATE olt_lista
    SET
        nombre_olt = %(nombre_olt)s,
        ip_olt = %(ip_olt)s,
        puerto_telnet = %(puerto_telnet)s,
        puerto_snmp = %(puerto_snmp)s,
        fecha_carga = NOW(),
        payload_json = %(payload_json)s
    WHERE id_olt = %(id_olt)s
    """

    insert_sql = """
    INSERT INTO olt_lista (
        id_olt,
        nombre_olt,
        ip_olt,
        puerto_telnet,
        puerto_snmp,
        fecha_carga,
        payload_json
    )
    VALUES (
        %(id_olt)s,
        %(nombre_olt)s,
        %(ip_olt)s,
        %(puerto_telnet)s,
        %(puerto_snmp)s,
        NOW(),
        %(payload_json)s
    )
    """

    rows = [
        {
            "id_olt": olt.smartolt_id,
            "nombre_olt": olt.name,
            "ip_olt": olt.ip,
            "puerto_telnet": str(olt.telnet_port) if olt.telnet_port is not None else None,
            "puerto_snmp": str(olt.snmp_port) if olt.snmp_port is not None else None,
            "payload_json": Json(
                {
                    "id": olt.smartolt_id,
                    "name": olt.name,
                    "olt_hardware_version": olt.olt_hardware_version,
                    "ip": olt.ip,
                    "telnet_port": olt.telnet_port,
                    "snmp_port": olt.snmp_port,
                }
            ),
        }
        for olt in olts
    ]

    written = 0
    with conn.cursor() as cur:
        for row in rows:
            cur.execute(update_sql, row)
            if cur.rowcount == 0:
                cur.execute(insert_sql, row)
            written += 1

    return written
