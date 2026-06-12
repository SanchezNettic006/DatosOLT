from __future__ import annotations

import math
from datetime import date

from flask import Flask, render_template, request

from src.config import get_settings
from src.db import get_connection
from src.repositories.onu_historial_repository import ensure_weekly_history_table
from src.web.dashboard_repository import (
    get_available_weeks,
    get_filter_options,
    get_week_rows,
    get_week_rows_total,
)


app = Flask(__name__, template_folder="templates", static_folder="static")
PAGE_SIZE = 20


def _build_page_numbers(page: int, total_pages: int, window: int = 2) -> list[int]:
    if total_pages <= 0:
        return []
    start = max(1, page - window)
    end = min(total_pages, page + window)
    return list(range(start, end + 1))


@app.get("/")
def dashboard():
    settings = get_settings()

    search = request.args.get("q", "").strip()
    week_raw = request.args.get("week", "").strip()
    olt_raw = request.args.get("olt_id", "").strip()
    signal = request.args.get("signal", "").strip()
    page_raw = request.args.get("page", "1").strip()

    try:
        page = max(1, int(page_raw))
    except ValueError:
        page = 1

    with get_connection(settings.db_dsn) as conn:
        ensure_weekly_history_table(conn)
        weeks = get_available_weeks(conn)
        olt_options: list[int] = []
        signal_options: list[str] = []

        selected_week: date | None = None
        if week_raw:
            try:
                selected_week = date.fromisoformat(week_raw)
            except ValueError:
                selected_week = None
        if selected_week is None and weeks:
            selected_week = weeks[0]

        previous_week: date | None = None
        if selected_week and selected_week in weeks:
            idx = weeks.index(selected_week)
            if idx + 1 < len(weeks):
                previous_week = weeks[idx + 1]

        olt_id: int | None = None
        if olt_raw:
            try:
                olt_id = int(olt_raw)
            except ValueError:
                olt_id = None

        rows = []
        total_count = 0
        total_pages = 0
        if selected_week is not None:
            olt_options, signal_options = get_filter_options(conn, selected_week)
            total_count = get_week_rows_total(
                conn=conn,
                selected_week=selected_week,
                search=search,
                olt_id=olt_id,
                signal=signal,
            )
            total_pages = max(1, math.ceil(total_count / PAGE_SIZE)) if total_count > 0 else 1
            if page > total_pages:
                page = total_pages

            rows = get_week_rows(
                conn=conn,
                selected_week=selected_week,
                previous_week=previous_week,
                search=search,
                olt_id=olt_id,
                signal=signal,
                limit=PAGE_SIZE,
                offset=(page - 1) * PAGE_SIZE,
            )

    return render_template(
        "dashboard.html",
        rows=rows,
        weeks=weeks,
        selected_week=selected_week,
        previous_week=previous_week,
        search=search,
        olt_raw=olt_raw,
        signal=signal,
        olt_options=olt_options,
        signal_options=signal_options,
        page=page,
        page_size=PAGE_SIZE,
        total_count=total_count,
        total_pages=total_pages,
        page_numbers=_build_page_numbers(page, total_pages),
        has_prev=(page > 1),
        has_next=(page < total_pages),
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=False)
