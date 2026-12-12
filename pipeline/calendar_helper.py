"""Real calendar data generator for the UNVERCO planner.

Produces month/week/day structures for a given year, with Sunday-first grid
alignment and ISO-ish week numbering (Sun-Sat weeks that intersect the year).
"""
from datetime import date, timedelta


def _to_sun_first(weekday_mon_first: int) -> int:
    """Convert Python weekday (Mon=0..Sun=6) to Sun=0..Sat=6."""
    return (weekday_mon_first + 1) % 7


def build_year_context(year: int, L: dict) -> dict:
    """Build full calendar context for one year, using locale L for names.

    Returns dict with:
        year, months (12), weeks (52 or 53), days (365 or 366), total_days, total_weeks
    """
    import calendar as _c

    # Months (12)
    jan1_of_year = date(year, 1, 1)
    months = []
    for m in range(12):
        first = date(year, m + 1, 1)
        start_wday = _to_sun_first(first.weekday())  # Sun=0
        days_in_m = _c.monthrange(year, m + 1)[1]
        cells = [None] * start_wday + list(range(1, days_in_m + 1))
        cells += [None] * (42 - len(cells))
        first_doy = (first - jan1_of_year).days + 1
        months.append({
            "year": year,
            "idx": m,
            "num": m + 1,
            "name": L["months"][m],
            "days_in_month": days_in_m,
            "cells": cells,
            "first_doy": first_doy,
            "id": f"month-{year}-{m + 1:02d}",
        })

    # Weeks: Sunday-start weeks that contain at least one day of this year
    jan1 = date(year, 1, 1)
    dec31 = date(year, 12, 31)
    first_week_start = jan1 - timedelta(days=_to_sun_first(jan1.weekday()))
    weeks = []
    w_start = first_week_start
    w_idx = 0
    while w_start <= dec31:
        w_end = w_start + timedelta(days=6)
        if w_end >= jan1 and w_start <= dec31:
            w_idx += 1
            week_days = []
            for i in range(7):
                dt = w_start + timedelta(days=i)
                in_year = dt.year == year
                doy = (dt - jan1).days + 1 if in_year else None
                week_days.append({
                    "day_num": dt.day,
                    "month_num": dt.month,
                    "day_name": L["days"][_to_sun_first(dt.weekday())],
                    "in_year": in_year,
                    "doy": doy,
                    "day_id": f"day-{year}-{doy:03d}" if doy else None,
                })
            abbr = L.get("months_abbr", L["months"])  # fallback to full name
            weeks.append({
                "year": year,
                "num": w_idx,
                "start_str": f"{w_start.day} {abbr[w_start.month - 1]}",
                "end_str": f"{w_end.day} {abbr[w_end.month - 1]}",
                "days": week_days,
                "id": f"week-{year}-{w_idx:02d}",
            })
        w_start = w_end + timedelta(days=1)

    # Days (365 or 366)
    days = []
    d = jan1
    doy = 1
    while d <= dec31:
        days.append({
            "year": year,
            "doy": doy,
            "day_num": d.day,
            "date_iso": d.isoformat(),
            "date_label": f"{d.day} {L['months'][d.month - 1]} {year}",
            "weekday_name": L["days"][_to_sun_first(d.weekday())],
            "month_name": L["months"][d.month - 1],
            "month_num": d.month,
            "id": f"day-{year}-{doy:03d}",
            "month_id": f"month-{year}-{d.month:02d}",
        })
        d += timedelta(days=1)
        doy += 1

    # Day-of-year -> week number lookup (for cross-linking)
    doy_to_week = {}
    for w in weeks:
        for wd in w["days"]:
            if wd["in_year"]:
                doy_to_week[wd["doy"]] = w["num"]
    for day in days:
        day["week_num"] = doy_to_week.get(day["doy"])
        day["week_id"] = f"week-{year}-{day['week_num']:02d}" if day["week_num"] else None

    return {
        "year": year,
        "months": months,
        "weeks": weeks,
        "days": days,
        "total_days": len(days),
        "total_weeks": len(weeks),
    }
