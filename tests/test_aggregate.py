import pandas as pd

from parking_mvp.aggregate import aggregate_seattle_hourly, aggregate_sf_sessions


def test_seattle_aggregation_grain():
    df = pd.DataFrame(
        {
            "sourceelementkey": ["81421", "81421", "81421", "45825"],
            "occupancydatetime": [
                "2025-06-10T15:54:00.000",
                "2025-06-10T15:10:00.000",
                "2025-06-10T16:05:00.000",
                "2025-06-10T15:00:00.000",
            ],
            "paidoccupancy": ["7", "3", "8", "0"],
            "parkingspacecount": ["11", "5", "8", "0"],
        }
    )

    result = aggregate_seattle_hourly(df)

    assert list(result.columns) == [
        "blockface_id",
        "hour_ts",
        "occupancy_rate",
        "paid_spaces",
        "samples",
    ]
    assert len(result) == 2
    row = result[
        (result["blockface_id"] == "81421")
        & (result["hour_ts"] == pd.Timestamp("2025-06-10 15:00:00"))
    ].iloc[0]
    assert row["samples"] == 2
    assert row["paid_spaces"] == 5.0
    assert abs(row["occupancy_rate"] - ((7 / 11 + 3 / 5) / 2)) < 1e-9
    assert result["blockface_id"].tolist() == ["81421", "81421"]


def test_sf_duration_and_revenue():
    df = pd.DataFrame(
        {
            "post_id": ["612-14260", "612-14260"],
            "session_start_dt": ["2017-01-06T12:52:02.000", "2017-01-06T13:10:00.000"],
            "session_end_dt": ["2017-01-06T13:22:02.000", "2017-01-06T13:40:00.000"],
            "gross_paid_amt": ["2.5", "4.0"],
        }
    )
    meters = pd.DataFrame(
        {"post_id": ["612-14260"], "zone_id": ["polk_1400"]}
    )

    result = aggregate_sf_sessions(df, meters)

    assert list(result.columns) == [
        "meter_id",
        "zone_id",
        "hour_ts",
        "duration_min",
        "revenue_usd",
    ]
    assert len(result) == 2
    first = result.iloc[0]
    assert first["meter_id"] == "612-14260"
    assert first["zone_id"] == "polk_1400"
    assert first["hour_ts"] == pd.Timestamp("2017-01-06 12:00:00")
    assert first["duration_min"] == 30.0
    assert first["revenue_usd"] == 2.5


def test_sf_drops_unmatched_and_invalid_sessions():
    df = pd.DataFrame(
        {
            "post_id": ["m1", "unknown", "m1"],
            "session_start_dt": [
                "2017-01-06T12:00:00.000",
                "2017-01-06T12:00:00.000",
                "2017-01-06T14:00:00.000",
            ],
            "session_end_dt": [
                "2017-01-06T12:30:00.000",
                "2017-01-06T12:30:00.000",
                "2017-01-06T13:50:00.000",
            ],
            "gross_paid_amt": ["2.5", "1.0", "3.0"],
        }
    )
    meters = pd.DataFrame({"post_id": ["m1"], "zone_id": ["z1"]})

    result = aggregate_sf_sessions(df, meters)

    assert len(result) == 1
    assert result.iloc[0]["duration_min"] == 30.0
