"""Hourly aggregation for Seattle occupancy and SF meter sessions."""

from __future__ import annotations

import pandas as pd

SEATTLE_COLUMNS = [
    "blockface_id",
    "hour_ts",
    "occupancy_rate",
    "paid_spaces",
    "samples",
]
SF_COLUMNS = [
    "meter_id",
    "zone_id",
    "hour_ts",
    "duration_min",
    "revenue_usd",
]


def aggregate_seattle_hourly(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=SEATTLE_COLUMNS)
    data = df.copy()
    data["blockface_id"] = data["sourceelementkey"].astype(str)
    data["hour_ts"] = pd.to_datetime(data["occupancydatetime"]).dt.floor("h")
    paid = pd.to_numeric(data["paidoccupancy"], errors="coerce")
    spaces = pd.to_numeric(data["parkingspacecount"], errors="coerce")
    data = data.assign(paid=paid, spaces=spaces)
    data = data[data["spaces"].notna() & (data["spaces"] > 0) & data["paid"].notna()]
    if data.empty:
        return pd.DataFrame(columns=SEATTLE_COLUMNS)
    data["occupancy_rate"] = (data["paid"] / data["spaces"]).clip(lower=0.0)
    result = (
        data.groupby(["blockface_id", "hour_ts"], as_index=False)
        .agg(
            occupancy_rate=("occupancy_rate", "mean"),
            paid_spaces=("paid", "mean"),
            samples=("paid", "size"),
        )
        .sort_values(["blockface_id", "hour_ts"])
        .reset_index(drop=True)
    )
    return result[SEATTLE_COLUMNS]


def aggregate_sf_sessions(df: pd.DataFrame, meters: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=SF_COLUMNS)
    data = df.copy()
    start = pd.to_datetime(data["session_start_dt"])
    end = pd.to_datetime(data["session_end_dt"])
    data["hour_ts"] = start.dt.floor("h")
    data["duration_min"] = (end - start).dt.total_seconds() / 60.0
    data["revenue_usd"] = pd.to_numeric(data["gross_paid_amt"], errors="coerce")
    data["post_id"] = data["post_id"].astype(str)

    zones = meters[["post_id", "zone_id"]].drop_duplicates("post_id").copy()
    zones["post_id"] = zones["post_id"].astype(str)
    merged = data.merge(zones, on="post_id", how="inner")
    merged = merged[
        merged["duration_min"].notna()
        & (merged["duration_min"] > 0)
        & merged["revenue_usd"].notna()
        & (merged["revenue_usd"] >= 0)
    ]
    if merged.empty:
        return pd.DataFrame(columns=SF_COLUMNS)
    result = merged.rename(columns={"post_id": "meter_id"})
    result = result.sort_values(["meter_id", "hour_ts"]).reset_index(drop=True)
    return result[SF_COLUMNS]
