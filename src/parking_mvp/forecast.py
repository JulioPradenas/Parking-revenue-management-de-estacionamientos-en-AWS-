"""Probabilistic hourly occupancy forecasting with temporal backtesting."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = {"zone_id", "hour_ts", "occupancy_rate"}
FEATURE_COLUMNS = [
    "hour",
    "dayofweek",
    "is_weekend",
    "lag_1",
    "lag_24",
    "lag_168",
    "rolling_mean_24",
    "rolling_mean_168",
]


def _validate(df: pd.DataFrame) -> None:
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"missing required columns: {sorted(missing)}")
    if df.empty:
        raise ValueError("input dataframe is empty")


def _quantile_column(quantile: float) -> str:
    return f"p{int(round(quantile * 100))}"


def make_features(df: pd.DataFrame) -> pd.DataFrame:
    _validate(df)
    data = df.copy()
    data["hour_ts"] = pd.to_datetime(data["hour_ts"])
    data = data.sort_values(["zone_id", "hour_ts"]).reset_index(drop=True)
    data["hour"] = data["hour_ts"].dt.hour
    data["dayofweek"] = data["hour_ts"].dt.day_of_week
    data["is_weekend"] = (data["dayofweek"] >= 5).astype(int)
    grouped = data.groupby("zone_id", sort=False)["occupancy_rate"]
    data["lag_1"] = grouped.shift(1)
    data["lag_24"] = grouped.shift(24)
    data["lag_168"] = grouped.shift(168)
    for window in (24, 168):
        data[f"rolling_mean_{window}"] = grouped.transform(
            lambda series: series.shift(1).rolling(window, min_periods=1).mean()
        )
    return data


def _baseline_predictions(
    train: pd.DataFrame,
    test: pd.DataFrame,
    quantiles: Sequence[float],
) -> pd.DataFrame:
    qnames = [_quantile_column(q) for q in quantiles]
    qlist = list(quantiles)
    train_hours = train["hour_ts"].dt.hour
    table = (
        train.groupby([train["zone_id"], train_hours.rename("hour")])["occupancy_rate"]
        .quantile(qlist)
        .unstack()
        .reset_index()
    )
    table.columns = ["zone_id", "hour", *qnames]

    zone_table = (
        train.groupby("zone_id")["occupancy_rate"]
        .quantile(qlist)
        .unstack()
    )
    zone_table.columns = qnames
    global_values = train["occupancy_rate"].quantile(qlist)

    predicted = pd.DataFrame(
        {"zone_id": test["zone_id"].to_numpy(), "hour": test["hour_ts"].dt.hour.to_numpy()}
    ).merge(table, on=["zone_id", "hour"], how="left")

    for qname, q in zip(qnames, qlist):
        zone_fallback = test["zone_id"].map(zone_table[qname]).to_numpy()
        values = predicted[qname].to_numpy(copy=True)
        values = np.where(np.isnan(values), zone_fallback, values)
        values = np.where(np.isnan(values), global_values[q], values)
        predicted[qname] = np.clip(values, 0.0, 1.0)

    matrix = predicted[qnames].to_numpy(dtype=float)
    matrix.sort(axis=1)
    return pd.DataFrame(matrix, columns=qnames)


def _lgbm_predictions(
    features: pd.DataFrame,
    train_mask: pd.Series,
    test_mask: pd.Series,
    quantiles: Sequence[float],
    seed: int,
) -> pd.DataFrame | None:
    try:
        from lightgbm import LGBMRegressor
    except ImportError:
        return None
    qnames = [_quantile_column(q) for q in quantiles]
    train = features[train_mask].dropna(subset=["occupancy_rate"])
    test = features[test_mask]
    columns = [c for c in FEATURE_COLUMNS if c in features.columns]
    predictions = np.zeros((len(test), len(quantiles)))
    for index, q in enumerate(quantiles):
        model = LGBMRegressor(
            objective="quantile",
            alpha=q,
            n_estimators=200,
            learning_rate=0.05,
            random_state=seed,
            verbosity=-1,
        )
        model.fit(train[columns], train["occupancy_rate"])
        predictions[:, index] = model.predict(test[columns])
    predictions.sort(axis=1)
    return pd.DataFrame(predictions, columns=qnames, index=test.index)


def _compute_metrics(
    actual: np.ndarray,
    predictions: pd.DataFrame,
    quantiles: Sequence[float],
) -> dict[str, float]:
    qnames = [_quantile_column(q) for q in quantiles]
    values = predictions[qnames].to_numpy(dtype=float)
    losses = []
    for index, q in enumerate(quantiles):
        diff = actual - values[:, index]
        losses.append(float(np.mean(np.maximum(q * diff, (q - 1) * diff))))
    median_index = qnames.index(_quantile_column(0.5)) if _quantile_column(0.5) in qnames else 0
    mae = float(np.mean(np.abs(actual - values[:, median_index])))
    low = values.min(axis=1)
    high = values.max(axis=1)
    coverage = float(np.mean((actual >= low) & (actual <= high)))
    return {
        "mae": mae,
        "pinball_loss": float(np.mean(losses)),
        "coverage": coverage,
    }


def train_quantile_forecast(
    df: pd.DataFrame,
    holdout_days: int = 14,
    quantiles: Sequence[float] = (0.1, 0.5, 0.9),
    seed: int = 42,
) -> tuple[pd.DataFrame, dict[str, float]]:
    _validate(df)
    if holdout_days <= 0:
        raise ValueError("holdout_days must be positive")
    ordered_quantiles = sorted(quantiles)
    qnames = [_quantile_column(q) for q in ordered_quantiles]

    data = df.copy()
    data["hour_ts"] = pd.to_datetime(data["hour_ts"])
    data = data.sort_values(["zone_id", "hour_ts"]).reset_index(drop=True)

    holdout_start = data["hour_ts"].max() - pd.Timedelta(days=holdout_days)
    train_mask = data["hour_ts"] < holdout_start
    test_mask = data["hour_ts"] >= holdout_start
    if not train_mask.any():
        raise ValueError("not enough history for the requested holdout_days")
    if not test_mask.any():
        raise ValueError("holdout window has no rows")

    train = data[train_mask]
    test = data[test_mask]

    features = make_features(data)
    model_predictions = _lgbm_predictions(
        features, train_mask, test_mask, ordered_quantiles, seed
    )
    if model_predictions is not None:
        predictions = model_predictions.reset_index(drop=True)
    else:
        predictions = _baseline_predictions(train, test, ordered_quantiles)

    result = pd.concat(
        [test[["zone_id", "hour_ts"]].reset_index(drop=True), predictions[qnames]], axis=1
    )
    metrics = _compute_metrics(
        test["occupancy_rate"].to_numpy(dtype=float), predictions, ordered_quantiles
    )
    return result, metrics
