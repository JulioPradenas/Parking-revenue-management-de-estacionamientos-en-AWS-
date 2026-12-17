"""Local ingestion pipeline: Socrata sample -> Parquet -> hourly aggregates."""

from __future__ import annotations

import os
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pandas as pd

from parking_mvp.aggregate import aggregate_seattle_hourly, aggregate_sf_sessions
from parking_mvp.config import Settings
from parking_mvp.ingest import upload_file, write_parquet
from parking_mvp.selection import build_where, select_ids
from parking_mvp.socrata import SocrataClient

SEATTLE_DOMAIN = "data.seattle.gov"
SEATTLE_DATASET = "7c2e-uany"
SF_DOMAIN = "data.sfgov.org"
SF_TRANSACTIONS_DATASET = "imvp-dq3v"
SF_METERS_DATASET = "8vzz-qzz9"

SEATTLE_SELECT = (
    "occupancydatetime,sourceelementkey,paidoccupancy,parkingspacecount,"
    "paidparkingarea,blockfacename,sideofstreet"
)
SEATTLE_DISCOVERY_SELECT = "sourceelementkey,paidparkingarea,blockfacename,sideofstreet"
SF_TX_SELECT = "post_id,session_start_dt,session_end_dt,gross_paid_amt,meter_event_type"
SF_METERS_SELECT = "post_id,analysis_neighborhood,street_name,street_num,active_meter_flag"


def latest_timestamp(client: SocrataClient, time_column: str) -> pd.Timestamp:
    page = next(
        client.pages(order=f"{time_column} DESC", select=time_column, limit=1),
        [],
    )
    if not page:
        raise ValueError(f"no rows found for {client.dataset_id}")
    return pd.to_datetime(page[0][time_column])


def discover_seattle_blockfaces(
    client: SocrataClient,
    reference_end: pd.Timestamp,
    n_blockfaces: int,
    seed: int,
    n_areas: int = 5,
    discovery_rows: int = 5_000,
) -> pd.DataFrame:
    if n_blockfaces < 2:
        raise ValueError("seattle sample requires at least 2 blockfaces")
    day_start = (reference_end - pd.Timedelta(days=1)).normalize()
    day_end = day_start + pd.Timedelta(days=1)
    where = (
        f"occupancydatetime >= '{day_start.isoformat()}' "
        f"AND occupancydatetime < '{day_end.isoformat()}'"
    )
    page = next(
        client.pages(where=where, select=SEATTLE_DISCOVERY_SELECT, limit=discovery_rows),
        [],
    )
    if not page:
        raise ValueError("no Seattle rows in discovery day")
    inventory = pd.DataFrame.from_records(page).drop_duplicates("sourceelementkey")
    inventory = inventory.rename(
        columns={
            "sourceelementkey": "blockface_id",
            "paidparkingarea": "zone_id",
            "blockfacename": "blockface_name",
            "sideofstreet": "side_of_street",
        }
    )
    counts = inventory.groupby("zone_id").size().reset_index(name="n")
    counts = counts.sort_values(["n", "zone_id"], ascending=[False, True])
    chosen_areas = counts.head(n_areas)["zone_id"].tolist()
    if len(chosen_areas) < 1:
        raise ValueError("no tariff areas found for Seattle discovery day")

    base, remainder = divmod(n_blockfaces, len(chosen_areas))
    selected_frames: list[pd.DataFrame] = []
    selected_ids: set[str] = set()
    for index, area in enumerate(chosen_areas):
        quota = base + (1 if index < remainder else 0)
        if quota == 0:
            continue
        pool = sorted(
            inventory.loc[inventory["zone_id"] == area, "blockface_id"].astype(str)
        )
        take = min(quota, len(pool))
        if take == 0:
            continue
        picked = select_ids(pool, take, seed + index)
        selected_ids.update(picked)
        selected_frames.append(inventory[inventory["blockface_id"].isin(picked)])

    result = pd.concat(selected_frames, ignore_index=True) if selected_frames else pd.DataFrame()
    if len(result) < n_blockfaces:
        remaining_pool = inventory[~inventory["blockface_id"].isin(selected_ids)]
        missing = n_blockfaces - len(result)
        if len(remaining_pool) < missing:
            raise ValueError(
                f"requested {n_blockfaces} blockfaces but only "
                f"{len(result) + len(remaining_pool)} available"
            )
        extra_ids = select_ids(
            sorted(remaining_pool["blockface_id"].astype(str)), missing, seed + 999
        )
        result = pd.concat(
            [result, remaining_pool[remaining_pool["blockface_id"].isin(extra_ids)]],
            ignore_index=True,
        )
    result = result.drop_duplicates("blockface_id").sort_values(
        ["zone_id", "blockface_id"]
    ).reset_index(drop=True)
    return result[["blockface_id", "zone_id", "blockface_name", "side_of_street"]]


def select_sf_meters(
    inventory_df: pd.DataFrame,
    n_meters: int,
    seed: int,
    n_neighborhoods: int = 5,
) -> pd.DataFrame:
    if n_meters < 2:
        raise ValueError("SF sample requires at least 2 meters")
    required = {"post_id", "analysis_neighborhood"}
    missing = required - set(inventory_df.columns)
    if missing:
        raise ValueError(f"missing inventory columns: {sorted(missing)}")
    data = inventory_df.dropna(subset=["post_id", "analysis_neighborhood"]).copy()
    data["post_id"] = data["post_id"].astype(str)
    data = data.drop_duplicates("post_id")
    counts = (
        data.groupby("analysis_neighborhood")["post_id"]
        .nunique()
        .reset_index(name="n")
        .sort_values(["n", "analysis_neighborhood"], ascending=[False, True])
    )
    chosen = counts.head(n_neighborhoods)["analysis_neighborhood"].tolist()
    available = data["analysis_neighborhood"].isin(chosen).sum()
    if available < n_meters:
        raise ValueError(
            f"requested {n_meters} meters but top {len(chosen)} neighborhoods only have {available}"
        )
    base, remainder = divmod(n_meters, len(chosen))
    frames = []
    for index, neighborhood in enumerate(chosen):
        quota = base + (1 if index < remainder else 0)
        if quota == 0:
            continue
        pool = sorted(
            data.loc[data["analysis_neighborhood"] == neighborhood, "post_id"].unique()
        )
        picked = select_ids(pool, quota, seed + index)
        frames.append(data[data["post_id"].isin(picked)])
    result = pd.concat(frames, ignore_index=True)
    result = result.rename(
        columns={
            "analysis_neighborhood": "zone_id",
            "street_name": "street_name",
            "street_num": "street_num",
        }
    )
    columns = [
        col
        for col in ("post_id", "zone_id", "street_name", "street_num", "active_meter_flag")
        if col in result.columns
    ]
    return result[columns].sort_values(["zone_id", "post_id"]).reset_index(drop=True)


def fetch_sf_inventory(client: SocrataClient) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for page in client.pages(select=SF_METERS_SELECT, order="post_id", limit=50_000):
        rows.extend(page)
    if not rows:
        raise ValueError("SF meter inventory is empty")
    return pd.DataFrame.from_records(rows)


def download_seattle_occupancy(
    client: SocrataClient,
    blockface_ids: Sequence[str],
    start: pd.Timestamp,
    end: pd.Timestamp,
) -> pd.DataFrame:
    if len(blockface_ids) < 2:
        raise ValueError("seattle download requires at least 2 blockfaces")
    where = build_where("sourceelementkey", blockface_ids, "occupancydatetime", start, end)
    rows: list[dict[str, Any]] = []
    for page in client.pages(
        where=where, select=SEATTLE_SELECT, order="occupancydatetime", limit=50_000
    ):
        rows.extend(page)
    if not rows:
        raise ValueError("no Seattle occupancy rows returned for the selected window")
    return pd.DataFrame.from_records(rows)


def download_sf_transactions(
    client: SocrataClient,
    meter_ids: Sequence[str],
    start: pd.Timestamp,
    end: pd.Timestamp,
) -> pd.DataFrame:
    if len(meter_ids) < 2:
        raise ValueError("SF download requires at least 2 meters")
    where = build_where("post_id", meter_ids, "session_start_dt", start, end)
    rows: list[dict[str, Any]] = []
    for page in client.pages(
        where=where, select=SF_TX_SELECT, order="session_start_dt", limit=50_000
    ):
        rows.extend(page)
    if not rows:
        raise ValueError("no SF transaction rows returned for the selected window")
    return pd.DataFrame.from_records(rows)


def _default_clients(app_token: str | None) -> tuple[SocrataClient, SocrataClient, SocrataClient]:
    return (
        SocrataClient(SEATTLE_DOMAIN, SEATTLE_DATASET, app_token=app_token),
        SocrataClient(SF_DOMAIN, SF_TRANSACTIONS_DATASET, app_token=app_token),
        SocrataClient(SF_DOMAIN, SF_METERS_DATASET, app_token=app_token),
    )


def run_ingest(
    settings: Settings,
    output_dir: Path = Path("data"),
    upload: bool = False,
    app_token: str | None = None,
    seattle_client: SocrataClient | None = None,
    sf_client: SocrataClient | None = None,
    inventory_client: SocrataClient | None = None,
) -> dict[str, Any]:
    output_dir = Path(output_dir)
    if app_token is None:
        app_token = os.environ.get("SOCRATA_APP_TOKEN") or None
    if seattle_client is None and sf_client is None and inventory_client is None:
        seattle_client, sf_client, inventory_client = _default_clients(app_token)
    else:
        if seattle_client is None or sf_client is None or inventory_client is None:
            raise ValueError("provide all three clients or none")
    bucket = settings.s3_bucket if upload else None
    prefix = settings.s3_prefix.rstrip("/")
    summary: dict[str, Any] = {}

    seattle_end = latest_timestamp(seattle_client, "occupancydatetime")
    seattle_start = seattle_end - pd.Timedelta(days=settings.seattle_days)
    blockfaces = discover_seattle_blockfaces(
        seattle_client,
        reference_end=seattle_end,
        n_blockfaces=settings.seattle_blockfaces,
        seed=settings.random_seed,
    )
    seattle_raw = download_seattle_occupancy(
        seattle_client,
        blockfaces["blockface_id"].tolist(),
        seattle_start,
        seattle_end + pd.Timedelta(seconds=1),
    )
    seattle_raw_path = output_dir / "raw" / "seattle" / "occupancy.parquet"
    blockfaces_path = output_dir / "raw" / "seattle" / "blockfaces.parquet"
    seattle_rows = write_parquet(seattle_raw.to_dict("records"), seattle_raw_path)
    write_parquet(blockfaces.to_dict("records"), blockfaces_path)
    seattle_hourly = aggregate_seattle_hourly(seattle_raw)
    if seattle_hourly.empty:
        raise ValueError("Seattle hourly aggregation is empty; check source columns")
    seattle_hourly_path = output_dir / "aggregated" / "seattle_occupancy_hourly.parquet"
    write_parquet(seattle_hourly.to_dict("records"), seattle_hourly_path)
    for local_path, key in (
        (seattle_raw_path, f"{prefix}/raw/seattle/occupancy.parquet"),
        (blockfaces_path, f"{prefix}/raw/seattle/blockfaces.parquet"),
        (seattle_hourly_path, f"{prefix}/aggregated/seattle_occupancy_hourly.parquet"),
    ):
        upload_file(local_path, bucket, key)
    summary["seattle"] = {
        "rows": seattle_rows,
        "blockfaces": len(blockfaces),
        "hourly_rows": len(seattle_hourly),
        "start": str(seattle_start),
        "end": str(seattle_end),
        "path": str(seattle_raw_path),
    }

    inventory = fetch_sf_inventory(inventory_client)
    meters = select_sf_meters(
        inventory,
        n_meters=settings.sf_meters,
        seed=settings.random_seed,
    )
    sf_end = latest_timestamp(sf_client, "session_start_dt")
    sf_start = sf_end - pd.DateOffset(months=settings.sf_months)
    transactions = download_sf_transactions(
        sf_client,
        meters["post_id"].tolist(),
        sf_start,
        sf_end + pd.Timedelta(seconds=1),
    )
    sf_raw_path = output_dir / "raw" / "sf" / "transactions.parquet"
    meters_path = output_dir / "raw" / "sf" / "meters.parquet"
    sf_rows = write_parquet(transactions.to_dict("records"), sf_raw_path)
    write_parquet(meters.to_dict("records"), meters_path)
    sessions = aggregate_sf_sessions(
        transactions,
        meters[["post_id", "zone_id"]],
    )
    if sessions.empty:
        raise ValueError("SF sessions aggregation is empty; check meters and transactions")
    sessions_path = output_dir / "aggregated" / "sf_sessions.parquet"
    write_parquet(sessions.to_dict("records"), sessions_path)
    for local_path, key in (
        (sf_raw_path, f"{prefix}/raw/sf/transactions.parquet"),
        (meters_path, f"{prefix}/raw/sf/meters.parquet"),
        (sessions_path, f"{prefix}/aggregated/sf_sessions.parquet"),
    ):
        upload_file(local_path, bucket, key)
    summary["sf"] = {
        "rows": sf_rows,
        "meters": len(meters),
        "sessions": len(sessions),
        "start": str(sf_start),
        "end": str(sf_end),
        "path": str(sf_raw_path),
    }
    return summary
