import numpy as np
import pandas as pd
import pytest

from parking_mvp.forecast import make_features, train_quantile_forecast


def _hourly_frame(days=40, zones=("z1", "z2")):
    timestamps = pd.date_range("2025-01-01", periods=days * 24, freq="h")
    frames = []
    for zone_index, zone in enumerate(zones):
        hours = timestamps.hour.to_numpy()
        pattern = (hours + 1) / 25.0 * (0.6 + 0.2 * zone_index)
        frames.append(
            pd.DataFrame(
                {
                    "zone_id": zone,
                    "hour_ts": timestamps,
                    "occupancy_rate": pattern,
                }
            )
        )
    return pd.concat(frames, ignore_index=True)


def test_make_features_lags_without_future_leakage():
    df = pd.DataFrame(
        {
            "zone_id": ["z1", "z1", "z1", "z2"],
            "hour_ts": pd.to_datetime(
                [
                    "2025-01-01 00:00",
                    "2025-01-01 01:00",
                    "2025-01-01 02:00",
                    "2025-01-01 00:00",
                ]
            ),
            "occupancy_rate": [0.1, 0.2, 0.3, 0.9],
        }
    )

    result = make_features(df)

    assert {"hour", "dayofweek", "is_weekend", "lag_1", "lag_24", "lag_168"}.issubset(
        result.columns
    )
    z1 = result[result["zone_id"] == "z1"].reset_index(drop=True)
    assert z1.loc[0, "lag_1"] != z1.loc[0, "lag_1"]  # NaN
    assert z1.loc[1, "lag_1"] == pytest.approx(0.1)
    assert z1.loc[2, "lag_1"] == pytest.approx(0.2)
    z2 = result[result["zone_id"] == "z2"].reset_index(drop=True)
    assert z2.loc[0, "lag_1"] != z2.loc[0, "lag_1"]


def test_holdout_uses_last_days():
    df = _hourly_frame(days=30)
    max_ts = df["hour_ts"].max()

    result, _ = train_quantile_forecast(df, holdout_days=14)

    assert result["hour_ts"].max() == max_ts
    assert result["hour_ts"].min() >= max_ts - pd.Timedelta(days=14)
    expected_rows = (df["hour_ts"] >= max_ts - pd.Timedelta(days=14)).sum()
    assert len(result) == expected_rows
    assert list(result.columns) == ["zone_id", "hour_ts", "p10", "p50", "p90"]


def test_quantiles_are_ordered():
    df = _hourly_frame(days=30)
    rng = np.random.default_rng(0)
    df["occupancy_rate"] = np.clip(
        df["occupancy_rate"].to_numpy() + rng.normal(0, 0.05, len(df)), 0, 1
    )

    result, _ = train_quantile_forecast(df, holdout_days=7)

    assert (result["p10"] <= result["p50"]).all()
    assert (result["p50"] <= result["p90"]).all()


def test_perfect_forecast_metrics():
    df = _hourly_frame(days=30)

    result, metrics = train_quantile_forecast(df, holdout_days=14)

    assert not result.empty
    assert metrics["mae"] == pytest.approx(0.0, abs=1e-9)
    assert metrics["pinball_loss"] == pytest.approx(0.0, abs=1e-9)
    assert metrics["coverage"] == pytest.approx(1.0)


def test_rejects_missing_columns():
    with pytest.raises(ValueError):
        make_features(pd.DataFrame({"zone_id": ["z1"], "hour_ts": ["2025-01-01"]}))
