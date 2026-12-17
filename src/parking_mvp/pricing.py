"""Parametrized charge rules and tariff scenarios.

These rules illustrate charging scenarios compatible with Ley 20.967
(minimum initial charge of 30 minutes and increments of at least 10 minutes).
They are not legal advice; validate the legal text before real-world use.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

import pandas as pd

SCENARIO_COLUMNS = [
    "zone_id",
    "hour_ts",
    "price_multiplier",
    "expected_occupancy",
    "expected_revenue",
]


@dataclass(frozen=True)
class ChargeRule:
    mode: Literal["per_minute", "blocks"]
    unit_price: float
    initial_minutes: int = 30
    block_minutes: int = 10

    def __post_init__(self) -> None:
        if self.mode not in ("per_minute", "blocks"):
            raise ValueError(f"unsupported mode: {self.mode}")
        if self.unit_price < 0:
            raise ValueError("unit_price must be non-negative")
        if self.initial_minutes <= 0:
            raise ValueError("initial_minutes must be positive")
        if self.block_minutes <= 0:
            raise ValueError("block_minutes must be positive")


def charge_for_minutes(minutes: int, rule: ChargeRule) -> float:
    if minutes < 0:
        raise ValueError("minutes must be non-negative")
    if minutes == 0 or rule.unit_price == 0:
        return 0.0
    if rule.mode == "per_minute":
        return minutes * rule.unit_price
    if minutes <= rule.initial_minutes:
        return rule.unit_price
    remaining = minutes - rule.initial_minutes
    extra_blocks = math.ceil(remaining / rule.block_minutes)
    return rule.unit_price * (1 + extra_blocks)


def simulate_price_scenarios(
    hourly_df: pd.DataFrame,
    elasticity: float,
    price_multipliers: Sequence[float],
) -> pd.DataFrame:
    required = {"zone_id", "hour_ts", "occupancy_rate"}
    missing = required - set(hourly_df.columns)
    if missing:
        raise ValueError(f"missing required columns: {sorted(missing)}")
    if elasticity < 0:
        raise ValueError("elasticity must be non-negative")
    if not price_multipliers:
        raise ValueError("price_multipliers must not be empty")
    if any(multiplier < 0 for multiplier in price_multipliers):
        raise ValueError("price_multipliers must be non-negative")

    base = hourly_df.copy()
    if "base_price" not in base.columns:
        base["base_price"] = 1.0
    base["hour_ts"] = pd.to_datetime(base["hour_ts"])

    frames = []
    for multiplier in price_multipliers:
        scenario = base[["zone_id", "hour_ts", "occupancy_rate", "base_price"]].copy()
        scenario["price_multiplier"] = float(multiplier)
        adjusted = scenario["occupancy_rate"] * (
            1.0 - elasticity * (float(multiplier) - 1.0)
        )
        scenario["expected_occupancy"] = adjusted.clip(0.0, 1.0)
        scenario["expected_revenue"] = (
            scenario["expected_occupancy"] * scenario["base_price"] * float(multiplier)
        )
        frames.append(scenario)
    scenarios = pd.concat(frames, ignore_index=True)
    return scenarios[SCENARIO_COLUMNS].sort_values(
        ["zone_id", "hour_ts", "price_multiplier"]
    ).reset_index(drop=True)


def choose_best_price(scenarios: pd.DataFrame) -> pd.DataFrame:
    missing = set(SCENARIO_COLUMNS) - set(scenarios.columns)
    if missing:
        raise ValueError(f"missing required columns: {sorted(missing)}")
    ordered = scenarios.sort_values(
        ["zone_id", "hour_ts", "expected_revenue", "price_multiplier"],
        ascending=[True, True, False, True],
    )
    best = ordered.drop_duplicates(subset=["zone_id", "hour_ts"], keep="first")
    return best[SCENARIO_COLUMNS].sort_values(["zone_id", "hour_ts"]).reset_index(drop=True)
