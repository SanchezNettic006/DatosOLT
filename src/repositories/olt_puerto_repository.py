from __future__ import annotations

import psycopg
from psycopg.types.json import Json

from src.models import OltPonPortDetail


def upsert_olt_pon_ports_details(conn: psycopg.Connection, details: list[OltPonPortDetail]) -> int:
    if not details:
        return 0

    update_sql = """
    UPDATE olt_puerto_detalle
    SET
        tipo_pon = %(tipo_pon)s,
        estado_admin = %(estado_admin)s,
        estado_funcionamiento = %(estado_funcionamiento)s,
        rango_minimo = %(rango_minimo)s,
        rango_maximo = %(rango_maximo)s,
        tx_power = %(tx_power)s,
        cantidad_onu = %(cantidad_onu)s,
        onus_activos = %(onus_activos)s,
        media_de_senal = %(media_de_senal)s,
        fecha_carga = NOW(),
        payload_json = %(payload_json)s
    WHERE id_olt = %(id_olt)s
      AND tarjeta = %(tarjeta)s
      AND COALESCE(puerto_pon, '__NULL__') = COALESCE(%(puerto_pon)s, '__NULL__')
    """

    insert_sql = """
    INSERT INTO olt_puerto_detalle (
        id_olt,
        tarjeta,
        puerto_pon,
        tipo_pon,
        estado_admin,
        estado_funcionamiento,
        rango_minimo,
        rango_maximo,
        tx_power,
        cantidad_onu,
        onus_activos,
        media_de_senal,
        fecha_carga,
        payload_json
    )
    VALUES (
        %(id_olt)s,
        %(tarjeta)s,
        %(puerto_pon)s,
        %(tipo_pon)s,
        %(estado_admin)s,
        %(estado_funcionamiento)s,
        %(rango_minimo)s,
        %(rango_maximo)s,
        %(tx_power)s,
        %(cantidad_onu)s,
        %(onus_activos)s,
        %(media_de_senal)s,
        NOW(),
        %(payload_json)s
    )
    """

    rows = [_to_row(detail) for detail in details]

    written = 0
    with conn.cursor() as cur:
        for row in rows:
            cur.execute(update_sql, row)
            if cur.rowcount == 0:
                cur.execute(insert_sql, row)
            written += 1

    return written


def _to_row(detail: OltPonPortDetail) -> dict[str, object]:
    return {
        "id_olt": detail.olt_id,
        "tarjeta": detail.board,
        "puerto_pon": detail.pon_port,
        "tipo_pon": detail.pon_type,
        "estado_admin": detail.admin_status,
        "estado_funcionamiento": detail.operational_status,
        "rango_minimo": detail.min_range,
        "rango_maximo": detail.max_range,
        "tx_power": detail.tx_power,
        "cantidad_onu": detail.onus_count,
        "onus_activos": detail.online_onus_count,
        "media_de_senal": detail.average_signal,
        "payload_json": Json(
            {
                "olt_id": detail.olt_id,
                "board": detail.board,
                "pon_port": detail.pon_port,
                "pon_type": detail.pon_type,
                "admin_status": detail.admin_status,
                "operational_status": detail.operational_status,
                "min_range": detail.min_range,
                "max_range": detail.max_range,
                "tx_power": detail.tx_power,
                "onus_count": detail.onus_count,
                "online_onus_count": detail.online_onus_count,
                "average_signal": detail.average_signal,
            }
        ),
    }
