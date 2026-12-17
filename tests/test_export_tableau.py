import pandas as pd

from parking_mvp.export_tableau import export_tableau, export_tables


def test_export_tableau_writes_csv(tmp_path):
    df = pd.DataFrame(
        {
            "zone_id": ["Peña", "Mercado"],
            "revenue_usd": [12.5, 7.0],
        }
    )

    path = export_tableau(df, tmp_path / "exports", "f_sf_sessions")

    assert path == tmp_path / "exports" / "f_sf_sessions.csv"
    assert path.exists()
    raw = path.read_text(encoding="utf-8")
    assert "Peña" in raw
    result = pd.read_csv(path)
    pd.testing.assert_frame_equal(result, df)


def test_export_tables_writes_each_table(tmp_path):
    tables = {
        "dim_zone": pd.DataFrame({"zone_id": ["z1"]}),
        "f_occupancy_hourly": pd.DataFrame({"zone_id": ["z1"], "occupancy_rate": [0.5]}),
    }

    paths = export_tables(tables, tmp_path)

    assert sorted(path.name for path in paths) == ["dim_zone.csv", "f_occupancy_hourly.csv"]
