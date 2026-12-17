import json

import pandas as pd
import pytest

from parking_mvp.analytics import (
    build_forecast,
    build_price_scenarios,
    prepare_zone_hourly,
    run_analytics,
)


def _hourly_frames():
    timestamps = pd.date_range("2025-12-01", periods=30 * 24, freq="h")
    rows = []
    for zone_index, zone in enumerate(["z1", "z2"]):
        for timestamp in timestamps:
            rows.append(
                {
                    "zone_id": zone,
                    "blockface_id": f"{zone}-bf",
                    "hour_ts": timestamp,
                    "occupancy_rate": (timestamp.hour + 1) / 25.0 * (0.6 + 0.2 * zone_index),
                }
            )
    return pd.DataFrame(rows)


def _write_local_inputs(tmp_path):
    hourly = _hourly_frames()
    aggregated = hourly[["blockface_id", "hour_ts", "occupancy_rate"]].copy()
    agg_path = tmp_path / "aggregated" / "seattle_occupancy_hourly.parquet"
    agg_path.parent.mkdir(parents=True, exist_ok=True)
    aggregated.to_parquet(agg_path, index=False)
    blockfaces = pd.DataFrame(
        {
            "blockface_id": ["z1-bf", "z2-bf"],
            "zone_id": ["z1", "z2"],
            "blockface_name": ["A", "B"],
            "side_of_street": ["N", "S"],
        }
    )
    bf_path = tmp_path / "raw" / "seattle" / "blockfaces.parquet"
    bf_path.parent.mkdir(parents=True, exist_ok=True)
    blockfaces.to_parquet(bf_path, index=False)
    return aggregated


class FakeBQClient:
    def __init__(self):
        self.created = []
        self.loads = []

    def create_dataset(self, dataset_ref, exists_ok=True):
        self.created.append(dataset_ref)

    def load_table_from_file(self, handle, destination, job_config=None, location="US"):
        self.loads.append((destination, location, handle.read()))
        return self

    def result(self):
        return self

    output_rows = 5


def test_prepare_zone_hourly_aggregates_blockfaces():
    df = pd.DataFrame(
        {
            "zone_id": ["z1", "z1", "z2"],
            "hour_ts": pd.to_datetime(
                ["2025-12-01 10:00", "2025-12-01 10:00", "2025-12-01 10:00"]
            ),
            "occupancy_rate": [0.2, 0.4, 0.6],
        }
    )
    result = prepare_zone_hourly(df)
    assert len(result) == 2
    assert result.loc[result["zone_id"] == "z1", "occupancy_rate"].iloc[0] == pytest.approx(0.3)


def test_build_forecast_quantiles_ordered():
    hourly = prepare_zone_hourly(_hourly_frames())
    forecast, metrics = build_forecast(hourly, holdout_days=14)
    assert list(forecast.columns) == ["zone_id", "hour_ts", "p10", "p50", "p90"]
    assert (forecast["p10"] <= forecast["p50"]).all()
    assert (forecast["p50"] <= forecast["p90"]).all()
    assert {"mae", "pinball_loss", "coverage"} == set(metrics)


def test_build_price_scenarios_and_best():
    hourly = prepare_zone_hourly(_hourly_frames())
    scenarios, best = build_price_scenarios(hourly, elasticity=0.5, base_price=3.0)
    assert list(scenarios.columns) == [
        "zone_id",
        "hour_ts",
        "price_multiplier",
        "expected_occupancy",
        "expected_revenue",
    ]
    assert len(best) == hourly["zone_id"].nunique() * hourly["hour_ts"].nunique()
    assert set(scenarios["price_multiplier"]) == {0.8, 1.0, 1.2, 1.5}


def test_run_analytics_local_and_uploads(tmp_path):
    _write_local_inputs(tmp_path)
    export_dir = tmp_path / "exports"
    client = FakeBQClient()

    summary = run_analytics(
        data_dir=tmp_path,
        export_dir=export_dir,
        project="test-project",
        client=client,
    )

    assert summary["forecast_metrics"]["mae"] >= 0
    assert set(summary["tables"]) == {
        "occupancy_forecast",
        "price_scenarios",
        "price_recommendations",
    }
    for name in summary["tables"]:
        assert (tmp_path / "gold" / f"{name}.parquet").exists()
        assert (export_dir / f"{name}.csv").exists()
    destinations = [load[0] for load in client.loads]
    assert "test-project.gold_parking.occupancy_forecast" in destinations
    assert "test-project.gold_parking.price_scenarios" in destinations
    metrics = json.loads((tmp_path / "gold" / "forecast_metrics.json").read_text())
    assert "pinball_loss" in metrics
