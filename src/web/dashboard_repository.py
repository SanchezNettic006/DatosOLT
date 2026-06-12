from __future__ import annotations

from datetime import date
from typing import Any

import psycopg


def get_available_weeks(conn: psycopg.Connection) -> list[date]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT DISTINCT snapshot_week
            FROM onu_senal_historial_semanal
            ORDER BY snapshot_week DESC
            """
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_week_rows(
    conn: psycopg.Connection,
    selected_week: date,
    previous_week: date | None,
    search: str,
    olt_id: int | None,
    signal: str,
    limit: int = 20,
    offset: int = 0,
) -> list[dict[str, Any]]:
    params: dict[str, Any] = {
        "selected_week": selected_week,
        "previous_week": previous_week,
        "search": f"%{search.strip()}%" if search else "%%",
        "limit": limit,
        "offset": offset,
    }

    extra_filters: list[str] = []
    if olt_id is not None:
        extra_filters.append("h.id_olt = %(olt_id)s")
        params["olt_id"] = olt_id
    if signal:
        extra_filters.append("h.senal_principal ILIKE %(signal)s")
        params["signal"] = f"%{signal.strip()}%"

    filter_sql = ""
    if extra_filters:
        filter_sql = " AND " + " AND ".join(extra_filters)

    sql = f"""
    SELECT
        h.id_unico_externo,
        h.numero_serie,
        h.id_olt,
        h.tarjeta,
        h.puerto,
        h.onu,
        h.id_zona,
        h.nombre,
        h.senal_1310,
        h.senal_principal,
        h.senal_1490,
        h.snapshot_week,
        p.senal_principal AS prev_senal_principal,
        p.senal_1310 AS prev_senal_1310,
        p.senal_1490 AS prev_senal_1490,
        p.snapshot_week AS prev_snapshot_week
    FROM onu_senal_historial_semanal h
    LEFT JOIN onu_senal_historial_semanal p
      ON p.id_unico_externo = h.id_unico_externo
     AND p.snapshot_week = %(previous_week)s
    WHERE h.snapshot_week = %(selected_week)s
      AND (
            h.id_unico_externo ILIKE %(search)s
         OR h.numero_serie ILIKE %(search)s
         OR h.nombre ILIKE %(search)s
      )
      {filter_sql}
    ORDER BY h.id_olt, h.tarjeta, h.puerto, h.onu
    LIMIT %(limit)s
    OFFSET %(offset)s
    """

    with conn.cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()

    result: list[dict[str, Any]] = []
    for row in rows:
        result.append(
            {
                "id_unico_externo": row[0],
                "numero_serie": row[1],
                "id_olt": row[2],
                "tarjeta": row[3],
                "puerto": row[4],
                "onu": row[5],
                "id_zona": row[6],
                "nombre": row[7],
                "senal_1310": row[8],
                "senal_principal": row[9],
                "senal_1490": row[10],
                "snapshot_week": row[11],
                "prev_senal_principal": row[12],
                "prev_senal_1310": row[13],
                "prev_senal_1490": row[14],
                "prev_snapshot_week": row[15],
            }
        )

    return result


def get_week_rows_total(
    conn: psycopg.Connection,
    selected_week: date,
    search: str,
    olt_id: int | None,
    signal: str,
) -> int:
    params: dict[str, Any] = {
        "selected_week": selected_week,
        "search": f"%{search.strip()}%" if search else "%%",
    }

    extra_filters: list[str] = []
    if olt_id is not None:
        extra_filters.append("h.id_olt = %(olt_id)s")
        params["olt_id"] = olt_id
    if signal:
        extra_filters.append("h.senal_principal ILIKE %(signal)s")
        params["signal"] = f"%{signal.strip()}%"

    filter_sql = ""
    if extra_filters:
        filter_sql = " AND " + " AND ".join(extra_filters)

    sql = f"""
    SELECT COUNT(*)
    FROM onu_senal_historial_semanal h
    WHERE h.snapshot_week = %(selected_week)s
      AND (
            h.id_unico_externo ILIKE %(search)s
         OR h.numero_serie ILIKE %(search)s
         OR h.nombre ILIKE %(search)s
      )
      {filter_sql}
    """

    with conn.cursor() as cur:
        cur.execute(sql, params)
        return int(cur.fetchone()[0])


def get_filter_options(conn: psycopg.Connection, selected_week: date) -> tuple[list[int], list[str]]:
        with conn.cursor() as cur:
                cur.execute(
                        """
                        SELECT DISTINCT id_olt
                        FROM onu_senal_historial_semanal
                        WHERE snapshot_week = %(selected_week)s
                            AND id_olt IS NOT NULL
                        ORDER BY id_olt
                        """,
                        {"selected_week": selected_week},
                )
                olt_rows = cur.fetchall()

                cur.execute(
                        """
                        SELECT DISTINCT senal_principal
                        FROM onu_senal_historial_semanal
                        WHERE snapshot_week = %(selected_week)s
                            AND senal_principal IS NOT NULL
                            AND senal_principal <> ''
                        ORDER BY senal_principal
                        """,
                        {"selected_week": selected_week},
                )
                signal_rows = cur.fetchall()

        olt_options = [int(row[0]) for row in olt_rows]
        signal_options = [str(row[0]) for row in signal_rows]
        return olt_options, signal_options
