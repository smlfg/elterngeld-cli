from __future__ import annotations

import calendar
import os
from datetime import date, datetime


def heute() -> date:
    aus_env = os.environ.get("ELTERNGELD_HEUTE")
    if aus_env:
        return date.fromisoformat(aus_env)
    return date.today()


def parse_datum(text: str) -> date:
    return datetime.strptime(text, "%Y-%m-%d").date()


def add_monate(datum: date, monate: int) -> date:
    monat_index = datum.month - 1 + monate
    jahr = datum.year + monat_index // 12
    monat = monat_index % 12 + 1
    tag = min(datum.day, calendar.monthrange(jahr, monat)[1])
    return date(jahr, monat, tag)


def add_jahre(datum: date, jahre: int) -> date:
    jahr = datum.year + jahre
    tag = min(datum.day, calendar.monthrange(jahr, datum.month)[1])
    return date(jahr, datum.month, tag)


def tag_vor(datum: date) -> date:
    return date.fromordinal(datum.toordinal() - 1)


def tag_nach(datum: date) -> date:
    return date.fromordinal(datum.toordinal() + 1)
