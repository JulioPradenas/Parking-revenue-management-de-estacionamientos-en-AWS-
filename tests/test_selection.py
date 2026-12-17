from datetime import date, datetime

import pytest

from parking_mvp.selection import build_where, select_ids


def test_select_ids_is_deterministic():
    ids = [f"bf-{i}" for i in range(50)]
    first = select_ids(ids, 10, seed=42)
    second = select_ids(list(reversed(ids)) + ids, 10, seed=42)
    assert first == second
    assert len(first) == 10
    assert len(set(first)) == 10
    assert first == sorted(first)
    assert select_ids(ids, 10, seed=7) != first


def test_select_ids_rejects_too_many():
    with pytest.raises(ValueError):
        select_ids(["a", "b"], 3, seed=42)


def test_build_where_quotes_strings_and_dates():
    clause = build_where(
        "blockface_id",
        ["a'b", "c"],
        "occupancydatetime",
        datetime(2025, 1, 1, 0, 0),
        datetime(2025, 4, 1, 0, 0),
    )
    assert clause == (
        "blockface_id IN ('a''b', 'c') "
        "AND occupancydatetime >= '2025-01-01T00:00:00' "
        "AND occupancydatetime < '2025-04-01T00:00:00'"
    )


def test_build_where_accepts_dates():
    clause = build_where("post_id", ["1"], "session_start_dt", date(2025, 1, 1), date(2025, 7, 1))
    assert "session_start_dt >= '2025-01-01T00:00:00'" in clause
    assert "session_start_dt < '2025-07-01T00:00:00'" in clause


def test_build_where_requires_ids():
    with pytest.raises(ValueError):
        build_where("post_id", [], "session_start_dt", date(2025, 1, 1), date(2025, 7, 1))
