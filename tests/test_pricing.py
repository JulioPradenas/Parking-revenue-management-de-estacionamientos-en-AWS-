import pandas as pd
import pytest

from parking_mvp.pricing import (
    ChargeRule,
    charge_for_minutes,
    choose_best_price,
    simulate_price_scenarios,
)


def test_per_minute_charge_has_no_rounding():
    rule = ChargeRule(mode="per_minute", unit_price=0.1)
    assert charge_for_minutes(0, rule) == 0.0
    assert charge_for_minutes(17, rule) == pytest.approx(1.7)
    assert charge_for_minutes(35, rule) == pytest.approx(3.5)
    assert charge_for_minutes(60, rule) == pytest.approx(6.0)


def test_blocks_minimum_30_and_increment_10():
    rule = ChargeRule(mode="blocks", unit_price=2.0, initial_minutes=30, block_minutes=10)
    assert charge_for_minutes(0, rule) == 0.0
    assert charge_for_minutes(1, rule) == 2.0
    assert charge_for_minutes(30, rule) == 2.0
    assert charge_for_minutes(35, rule) == 4.0
    assert charge_for_minutes(40, rule) == 4.0
    assert charge_for_minutes(41, rule) == 6.0
    assert charge_for_minutes(60, rule) == 8.0


def test_zero_price_returns_zero():
    per_minute = ChargeRule(mode="per_minute", unit_price=0.0)
    blocks = ChargeRule(mode="blocks", unit_price=0.0)
    assert charge_for_minutes(45, per_minute) == 0.0
    assert charge_for_minutes(45, blocks) == 0.0


def test_rejects_negative_inputs():
    rule = ChargeRule(mode="per_minute", unit_price=0.1)
    with pytest.raises(ValueError):
        charge_for_minutes(-1, rule)
    with pytest.raises(ValueError):
        ChargeRule(mode="per_minute", unit_price=-0.1)
    with pytest.raises(ValueError):
        ChargeRule(mode="blocks", unit_price=1.0, block_minutes=0)
    with pytest.raises(ValueError):
        ChargeRule(mode="invalid", unit_price=1.0)


def test_simulation_revenue_formula():
    hourly = pd.DataFrame(
        {
            "zone_id": ["z1"],
            "hour_ts": pd.to_datetime(["2025-01-01 08:00"]),
            "occupancy_rate": [0.8],
            "base_price": [5.0],
        }
    )

    scenarios = simulate_price_scenarios(hourly, elasticity=1.0, price_multipliers=[1.0, 1.5])

    assert list(scenarios.columns) == [
        "zone_id",
        "hour_ts",
        "price_multiplier",
        "expected_occupancy",
        "expected_revenue",
    ]
    assert len(scenarios) == 2
    base = scenarios[scenarios["price_multiplier"] == 1.0].iloc[0]
    assert base["expected_occupancy"] == pytest.approx(0.8)
    assert base["expected_revenue"] == pytest.approx(4.0)
    raised = scenarios[scenarios["price_multiplier"] == 1.5].iloc[0]
    assert raised["expected_occupancy"] == pytest.approx(0.4)
    assert raised["expected_revenue"] == pytest.approx(3.0)


def test_simulation_clips_occupancy():
    hourly = pd.DataFrame(
        {
            "zone_id": ["z1"],
            "hour_ts": pd.to_datetime(["2025-01-01 08:00"]),
            "occupancy_rate": [0.8],
        }
    )
    scenarios = simulate_price_scenarios(hourly, elasticity=2.0, price_multipliers=[2.0])
    assert scenarios.iloc[0]["expected_occupancy"] == 0.0
    assert scenarios.iloc[0]["expected_revenue"] == 0.0


def test_choose_best_price():
    hourly = pd.DataFrame(
        {
            "zone_id": ["z1", "z2"],
            "hour_ts": pd.to_datetime(["2025-01-01 08:00", "2025-01-01 08:00"]),
            "occupancy_rate": [0.5, 0.9],
            "base_price": [5.0, 5.0],
        }
    )
    scenarios = simulate_price_scenarios(hourly, elasticity=0.5, price_multipliers=[1.0, 1.2, 1.5])

    best = choose_best_price(scenarios)

    assert len(best) == 2
    by_zone = best.set_index("zone_id")
    assert by_zone.loc["z1", "price_multiplier"] == 1.5
    assert by_zone.loc["z2", "price_multiplier"] == 1.5
    for _, row in best.iterrows():
        candidates = scenarios[
            (scenarios["zone_id"] == row["zone_id"]) & (scenarios["hour_ts"] == row["hour_ts"])
        ]
        assert row["expected_revenue"] == candidates["expected_revenue"].max()
