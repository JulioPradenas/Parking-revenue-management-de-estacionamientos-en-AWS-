"""Forecast and pricing scenario pipeline on top of gold hourly occupancy."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from parking_mvp.bigquery_store import load_parquet_to_table
from parking_mvp.export_tableau import export_tableau
from parking_mvp.forecast import train_quantile_forecast
from parking_mvp.ingest import write_parquet
from parking_mvp.pricing import choose_best_price, simulate_price_scenarios

DEFAULT_ELASTICITY = 0.5
DEFAULT_BASE_PRICE_USD = 3.0
DEFAULT_PRICE_MULTIPLIERS = (0.8, 1.0, 1.2, 1.5)


def prepare_zone_hourly(hourly_df: pd.DataFrame) -> pd.DataFrame:
    required = {"zone_id", "hour_ts", "occupancy_rate"}
    missing = required - set(hourly_df.columns)
    if missing:
        raise ValueError(f"missing required columns: {sorted(missing)}")
    data = hourly_df.copy()
    data["hour_ts"] = pd.to_datetime(data["hour_ts"])
    data["zone_id"] = data["zone_id"].astype(str)
    data["occupancy_rate"] = pd.to_numeric(data["occupancy_rate"], errors="coerce")
    data = data.dropna(subset=["zone_id", "hour_ts", "occupancy_rate"])
    aggregated = (
        data.groupby(["zone_id", "hour_ts"], as_index=False)["occupancy_rate"]
        .mean()
        .sort_values(["zone_id", "hour_ts"])
        .reset_index(drop=True)
    )
    return aggregated


def build_forecast(
    hourly_df: pd.DataFrame,
    holdout_days: int = 14,
    quantiles: tuple[float, ...] = (0.1, 0.5, 0.9),
    seed: int = 42,
) -> tuple[pd.DataFrame, dict[str, float]]:
    zone_hourly = prepare_zone_hourly(hourly_df)
    return train_quantile_forecast(
        zone_hourly, holdout_days=holdout_days, quantiles=quantiles, seed=seed
    )


def build_price_scenarios(
    hourly_df: pd.DataFrame,
    elasticity: float = DEFAULT_ELASTICITY,
    price_multipliers: tuple[float, ...] = DEFAULT_PRICE_MULTIPLIERS,
    base_price: float = DEFAULT_BASE_PRICE_USD,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    zone_hourly = prepare_zone_hourly(hourly_df)
    zone_hourly["base_price"] = base_price
    scenarios = simulate_price_scenarios(
        zone_hourly, elasticity=elasticity, price_multipliers=price_multipliers
    )
    best = choose_best_price(scenarios)
    return scenarios, best


def load_hourly_with_zones(data_dir: Path) -> pd.DataFrame:
    data_dir = Path(data_dir)
    hourly_path = data_dir / "aggregated" / "seattle_occupancy_hourly.parquet"
    blockfaces_path = data_dir / "raw" / "seattle" / "blockfaces.parquet"
    if not hourly_path.exists():
        raise FileNotFoundError(f"hourly aggregates not found: {hourly_path}")
    if not blockfaces_path.exists():
        raise FileNotFoundError(f"blockface mapping not found: {blockfaces_path}")
    hourly = pd.read_parquet(hourly_path)
    blockfaces = pd.read_parquet(blockfaces_path)
    hourly["blockface_id"] = hourly["blockface_id"].astype(str)
    blockfaces["blockface_id"] = blockfaces["blockface_id"].astype(str)
    merged = hourly.merge(
        blockfaces[["blockface_id", "zone_id"]].drop_duplicates("blockface_id"),
        on="blockface_id",
        how="left",
    )
    if merged["zone_id"].isna().any():
        missing = merged.loc[merged["zone_id"].isna(), "blockface_id"].unique().tolist()
        raise ValueError(f"blockfaces without zone mapping: {missing}")
    return merged


def run_analytics(
    data_dir: Path = Path("data"),
    export_dir: Path = Path("exports") / "tableau",
    project: str | None = None,
    location: str = "US",
    client: Any = None,
    holdout_days: int = 14,
    seed: int = 42,
    elasticity: float = DEFAULT_ELASTICITY,
    base_price: float = DEFAULT_BASE_PRICE_USD,
) -> dict[str, Any]:
    data_dir = Path(data_dir)
    export_dir = Path(export_dir)
    gold_dir = data_dir / "gold"
    hourly = load_hourly_with_zones(data_dir)

    forecast, metrics = build_forecast(
        hourly, holdout_days=holdout_days, seed=seed
    )
    if forecast.empty:
        raise ValueError("forecast is empty")
    scenarios, best = build_price_scenarios(hourly, elasticity=elasticity, base_price=base_price)
    if scenarios.empty or best.empty:
        raise ValueError("price scenarios are empty")

    outputs = {
        "occupancy_forecast": forecast,
        "price_scenarios": scenarios,
        "price_recommendations": best,
    }
    summary: dict[str, Any] = {
        "forecast_metrics": metrics,
        "assumptions": {
            "elasticity": elasticity,
            "base_price_usd": base_price,
            "price_multipliers": list(DEFAULT_PRICE_MULTIPLIERS),
            "causal_claim": False,
        },
        "tables": {},
    }
    for name, frame in outputs.items():
        parquet_path = gold_dir / f"{name}.parquet"
        rows = write_parquet(frame.to_dict("records"), parquet_path)
        csv_path = export_tableau(frame, export_dir, name)
        table_info: dict[str, Any] = {
            "rows": rows,
            "parquet": str(parquet_path),
            "csv": str(csv_path),
        }
        if project:
            table_info["bigquery_rows"] = load_parquet_to_table(
                parquet_path,
                project=project,
                dataset_id="gold_parking",
                table_id=name,
                client=client,
                location=location,
            )
        summary["tables"][name] = table_info

    metrics_path = gold_dir / "forecast_metrics.json"
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    summary["metrics_path"] = str(metrics_path)
    return summary
