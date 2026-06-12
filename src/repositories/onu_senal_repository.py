from __future__ import annotations

import psycopg
from psycopg.types.json import Json

from src.models import OnuSignalCurrent


def upsert_onu_signals_current(conn: psycopg.Connection, signals: list[OnuSignalCurrent]) -> int:
    if not signals:
        return 0

    update_sql = """
    UPDATE onu_senal_actual
    SET
        id_unico_externo = %(id_unico_externo)s,
        numero_serie = %(numero_serie)s,
        id_olt = %(id_olt)s,
        tarjeta = %(tarjeta)s,
        puerto = %(puerto)s,
        onu = %(onu)s,
        id_zona = %(id_zona)s,
        nombre = %(nombre)s,
        direccion = %(direccion)s,
        contacto = %(contacto)s,
        id_odb = %(id_odb)s,
        senal_1310 = %(senal_1310)s,
        senal_principal = %(senal_principal)s,
        senal_1490 = %(senal_1490)s,
        fecha_carga = NOW(),
        payload_json = %(payload_json)s
    WHERE id_unico_externo = %(id_unico_externo)s
       OR (
            id_olt = %(id_olt)s
        AND tarjeta = %(tarjeta)s
        AND puerto = %(puerto)s
        AND COALESCE(onu, -1) = COALESCE(%(onu)s, -1)
       )
    """

    insert_sql = """
    INSERT INTO onu_senal_actual (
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
    VALUES (
        %(id_unico_externo)s,
        %(numero_serie)s,
        %(id_olt)s,
        %(tarjeta)s,
        %(puerto)s,
        %(onu)s,
        %(id_zona)s,
        %(nombre)s,
        %(direccion)s,
        %(contacto)s,
        %(id_odb)s,
        %(senal_1310)s,
        %(senal_principal)s,
        %(senal_1490)s,
        NOW(),
        %(payload_json)s
    )
    """

    rows = [_to_row(signal) for signal in signals]

    written = 0
    with conn.cursor() as cur:
        for row in rows:
            cur.execute(update_sql, row)
            if cur.rowcount == 0:
                cur.execute(insert_sql, row)
            written += 1

    return written


def _to_row(signal: OnuSignalCurrent) -> dict[str, object]:
    return {
        "id_unico_externo": signal.unique_external_id,
        "numero_serie": signal.sn,
        "id_olt": signal.olt_id,
        "tarjeta": signal.board,
        "puerto": signal.port,
        "onu": signal.onu,
        "id_zona": str(signal.zone_id) if signal.zone_id is not None else None,
        "nombre": signal.name,
        "direccion": signal.address,
        "contacto": signal.contact,
        "id_odb": signal.odb_id,
        "senal_1310": signal.signal_1310,
        "senal_principal": signal.signal,
        "senal_1490": signal.signal_1490,
        "payload_json": Json(
            {
                "unique_external_id": signal.unique_external_id,
                "sn": signal.sn,
                "olt_id": signal.olt_id,
                "board": signal.board,
                "port": signal.port,
                "onu": signal.onu,
                "zone_id": signal.zone_id,
                "name": signal.name,
                "address": signal.address,
                "contact": signal.contact,
                "odb_id": signal.odb_id,
                "signal_1310": signal.signal_1310,
                "signal": signal.signal,
                "signal_1490": signal.signal_1490,
            }
        ),
    }
