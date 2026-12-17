from pathlib import Path

import pandas as pd
import pytest

from parking_mvp.bigquery_store import (
    BQ_TABLE_MAPPING,
    export_gold_tables,
    load_local_tables,
    load_parquet_to_table,
)


class FakeJob:
    def __init__(self, output_rows):
        self.output_rows = output_rows

    def result(self):
        return self


class FakeQueryResult:
    def __init__(self, df):
        self._df = df

    def to_dataframe(self):
        return self._df


class FakeBQClient:
    def __init__(self):
        self.created_datasets = []
        self.loads = []
        self.queries = []

    def create_dataset(self, dataset_ref, exists_ok=True):
        self.created_datasets.append((dataset_ref, exists_ok))

    def load_table_from_file(self, handle, destination, job_config=None, location="US"):
        self.loads.append((destination, location, handle.read()))
        return FakeJob(output_rows=7)

    def query(self, sql):
        self.queries.append(sql)
        return FakeQueryResult(pd.DataFrame({"zone_id": ["z1"], "n": [1]}))


def test_load_local_tables_maps_files_to_bronze(tmp_path):
    for relative_path in BQ_TABLE_MAPPING:
        path = tmp_path / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"parquet")

    client = FakeBQClient()
    summary = load_local_tables(
        data_dir=tmp_path, project="my-project", location="US", client=client
    )

    assert summary == {
        "bronze_parking.seattle_occupancy_raw": 7,
        "bronze_parking.seattle_blockfaces_raw": 7,
        "bronze_parking.sf_transactions_raw": 7,
        "bronze_parking.sf_meters_raw": 7,
    }
    destinations = [load[0] for load in client.loads]
    assert "my-project.bronze_parking.seattle_occupancy_raw" in destinations
    assert "my-project.bronze_parking.sf_transactions_raw" in destinations
    assert all(load[1] == "US" for load in client.loads)
    assert client.created_datasets


def test_load_local_tables_requires_project_and_files(tmp_path):
    with pytest.raises(ValueError):
        load_local_tables(data_dir=tmp_path, project=None, client=FakeBQClient())
    with pytest.raises(FileNotFoundError):
        load_local_tables(data_dir=tmp_path, project="p", client=FakeBQClient())


def test_export_gold_tables_writes_csv(tmp_path):
    client = FakeBQClient()

    paths = export_gold_tables(
        project="my-project", out_dir=tmp_path, client=client, tables=("dim_zone", "f_sf_sessions")
    )

    assert [path.name for path in paths] == ["dim_zone.csv", "f_sf_sessions.csv"]
    assert all(path.exists() for path in paths)
    assert client.queries == [
        "SELECT * FROM `my-project.gold_parking.dim_zone`",
        "SELECT * FROM `my-project.gold_parking.f_sf_sessions`",
    ]
    assert pd.read_csv(paths[0])["zone_id"].tolist() == ["z1"]


def test_load_parquet_requires_existing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_parquet_to_table(
            Path(tmp_path) / "missing.parquet", "p", "bronze_parking", "t", client=FakeBQClient()
        )
