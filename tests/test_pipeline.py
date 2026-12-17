from dataclasses import replace

import pandas as pd
import pytest

from parking_mvp.config import load_settings
from parking_mvp.pipeline import discover_seattle_blockfaces, run_ingest, select_sf_meters


class FakeClient:
    def __init__(self, pages):
        self._pages = pages
        self.calls = []
        self.dataset_id = "fake"

    def pages(self, where=None, select=None, order=None, limit=50_000):
        self.calls.append(
            {"where": where, "select": select, "order": order, "limit": limit}
        )
        yield from self._pages(where, select, order, limit)


def _seattle_discovery_rows():
    rows = []
    for area_index, area in enumerate(
        ["Uptown", "Belltown", "First Hill", "Ballard", "Fremont", "Capitol Hill"]
    ):
        for block_index in range(20 - area_index):
            rows.append(
                {
                    "sourceelementkey": f"{area_index}-{block_index}",
                    "paidparkingarea": area,
                    "blockfacename": f"STREET {area_index}-{block_index}",
                    "sideofstreet": "N",
                }
            )
    return rows


def test_discover_seattle_blockfaces_is_deterministic_and_stratified():
    rows = _seattle_discovery_rows()
    client = FakeClient(lambda *args: [rows])

    first = discover_seattle_blockfaces(
        client, pd.Timestamp("2025-12-31 21:59:00"), n_blockfaces=10, seed=42
    )
    second = discover_seattle_blockfaces(
        client, pd.Timestamp("2025-12-31 21:59:00"), n_blockfaces=10, seed=42
    )

    assert first.equals(second)
    assert len(first) == 10
    assert first["zone_id"].nunique() == 5
    assert "Capitol Hill" not in set(first["zone_id"])
    assert list(first.columns) == [
        "blockface_id",
        "zone_id",
        "blockface_name",
        "side_of_street",
    ]


def test_discover_seattle_rejects_tiny_sample():
    client = FakeClient(lambda *args: [_seattle_discovery_rows()])
    with pytest.raises(ValueError):
        discover_seattle_blockfaces(
            client, pd.Timestamp("2025-12-31"), n_blockfaces=1, seed=42
        )


def test_select_sf_meters_is_deterministic_and_stratified():
    neighborhoods = [
        "Financial District",
        "Mission",
        "SoMa",
        "Tenderloin",
        "Chinatown",
        "Bayview",
    ]
    rows = [
        {
            "post_id": f"{neighborhood[:3]}-{index}",
            "analysis_neighborhood": neighborhood,
            "street_name": "MARKET ST",
            "street_num": str(index),
            "active_meter_flag": "M",
        }
        for neighborhood_index, neighborhood in enumerate(neighborhoods)
        for index in range(60 - neighborhood_index * 5)
    ]
    inventory = pd.DataFrame(rows)

    first = select_sf_meters(inventory, n_meters=25, seed=42)
    second = select_sf_meters(inventory, n_meters=25, seed=42)

    assert first.equals(second)
    assert len(first) == 25
    assert first["zone_id"].nunique() == 5
    assert "Bayview" not in set(first["zone_id"])
    with pytest.raises(ValueError):
        select_sf_meters(inventory, n_meters=251, seed=42)


def test_run_ingest_local_writes_parquet(tmp_path):
    settings = replace(
        load_settings(environ={}),
        seattle_days=30,
        seattle_blockfaces=10,
        sf_months=6,
        sf_meters=240,
    )
    discovery_rows = _seattle_discovery_rows()
    seattle_rows = [
        {
            "occupancydatetime": f"2025-12-31T10:0{index % 10}:00.000",
            "sourceelementkey": f"0-{index % 2}",
            "paidoccupancy": "3",
            "parkingspacecount": "10",
            "paidparkingarea": "Uptown",
            "blockfacename": "STREET",
            "sideofstreet": "N",
        }
        for index in range(12)
    ]

    def seattle_pages(where, select, order, limit):
        if select == "occupancydatetime":
            return [[{"occupancydatetime": "2025-12-31T21:59:00.000"}]]
        if where and "occupancydatetime >=" in where and "sourceelementkey IN" not in where:
            return [discovery_rows]
        return [seattle_rows]

    inventory_rows = [
        {
            "post_id": f"{neighborhood}-{index}",
            "analysis_neighborhood": neighborhood,
            "street_name": "ST",
            "street_num": str(index),
            "active_meter_flag": "M",
        }
        for neighborhood in ["N1", "N2", "N3", "N4", "N5", "N6"]
        for index in range(60)
    ]
    inventory = pd.DataFrame(inventory_rows)
    chosen_post = select_sf_meters(inventory, n_meters=240, seed=42)["post_id"].tolist()[0]

    def sf_pages(where, select, order, limit):
        if order == "session_start_dt DESC":
            return [[{"session_start_dt": "2026-12-16T22:00:00.000"}]]
        if select and "analysis_neighborhood" in select:
            return [inventory.to_dict("records")]
        return [
            [
                {
                    "post_id": chosen_post,
                    "session_start_dt": "2026-12-16T12:00:00.000",
                    "session_end_dt": "2026-12-16T12:30:00.000",
                    "gross_paid_amt": "2.5",
                    "meter_event_type": "NS",
                }
            ]
        ]

    sf_client = FakeClient(sf_pages)
    inventory_client = FakeClient(sf_pages)
    seattle_client = FakeClient(seattle_pages)

    summary = run_ingest(
        settings,
        output_dir=tmp_path,
        upload=False,
        seattle_client=seattle_client,
        sf_client=sf_client,
        inventory_client=inventory_client,
    )

    assert summary["seattle"]["rows"] == 12
    assert summary["seattle"]["blockfaces"] == 10
    assert summary["sf"]["rows"] == 1
    assert summary["sf"]["meters"] == 240
    for relative in (
        "raw/seattle/occupancy.parquet",
        "raw/seattle/blockfaces.parquet",
        "aggregated/seattle_occupancy_hourly.parquet",
        "raw/sf/transactions.parquet",
        "raw/sf/meters.parquet",
        "aggregated/sf_sessions.parquet",
    ):
        assert (tmp_path / relative).exists()
    hourly = pd.read_parquet(tmp_path / "aggregated" / "seattle_occupancy_hourly.parquet")
    assert len(hourly) > 0
    sessions = pd.read_parquet(tmp_path / "aggregated" / "sf_sessions.parquet")
    assert sessions.iloc[0]["duration_min"] == 30.0
    assert sessions.iloc[0]["revenue_usd"] == 2.5
