"""Deterministic sample selection and SoQL filter construction."""

from __future__ import annotations

import random
from collections.abc import Sequence
from datetime import date, datetime


def select_ids(ids: Sequence[str], n: int, seed: int) -> list[str]:
    unique = sorted(set(ids))
    if n < 0:
        raise ValueError("n must be non-negative")
    if n > len(unique):
        raise ValueError(f"requested {n} ids but only {len(unique)} available")
    rng = random.Random(seed)
    return sorted(rng.sample(unique, n))


def _soql_literal(value: str | date | datetime) -> str:
    if isinstance(value, datetime):
        text = value.isoformat()
    elif isinstance(value, date):
        text = f"{value.isoformat()}T00:00:00"
    else:
        text = str(value)
    return "'" + text.replace("'", "''") + "'"


def build_where(
    id_column: str,
    ids: Sequence[str],
    time_column: str,
    start: str | date | datetime,
    end: str | date | datetime,
) -> str:
    if not ids:
        raise ValueError("ids must not be empty")
    id_list = ", ".join(_soql_literal(value) for value in ids)
    return (
        f"{id_column} IN ({id_list}) "
        f"AND {time_column} >= {_soql_literal(start)} "
        f"AND {time_column} < {_soql_literal(end)}"
    )
