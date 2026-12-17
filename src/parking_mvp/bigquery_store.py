"""BigQuery Sandbox helpers: load local Parquet and export gold tables for Tableau.

Works with BigQuery Sandbox (no billing account): only DDL, batch loads and
SELECT queries are used; no DML, streaming or scheduled queries.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from parking_mvp.export_tableau import DEFAULT_EXPORT_DIR, export_tableau

BQ_TABLE_MAPPING = {
    Path("raw/seattle/occupancy.parquet"): ("bronze_parking", "seattle_occupancy_raw"),
    Path("raw/seattle/blockfaces.parquet"): ("bronze_parking", "seattle_blockfaces_raw"),
    Path("raw/sf/transactions.parquet"): ("bronze_parking", "sf_transactions_raw"),
    Path("raw/sf/meters.parquet"): ("bronze_parking", "sf_meters_raw"),
}
GOLD_TABLES = (
    "dim_calendar",
    "dim_zone",
    "f_occupancy_hourly",
    "f_sf_sessions",
)


def _require_bigquery() -> Any:
    try:
        from google.cloud import bigquery
    except ImportError as exc:
        raise RuntimeError(
            'google-cloud-bigquery is not installed; run: pip install -e ".[bigquery]"'
        ) from exc
    return bigquery


def _resolve_client(client: Any, project: str) -> tuple[Any, Any]:
    if client is not None:
        try:
            from google.cloud import bigquery as bq_module
        except ImportError:
            bq_module = None
        return client, bq_module
    bigquery = _require_bigquery()
    return bigquery.Client(project=project), bigquery


def load_parquet_to_table(
    local_path: Path,
    project: str,
    dataset_id: str,
    table_id: str,
    client: Any = None,
    location: str = "US",
) -> int:
    path = Path(local_path)
    if not path.exists():
        raise FileNotFoundError(f"local parquet not found: {path}")
    client, bigquery = _resolve_client(client, project)
    dataset_ref = f"{project}.{dataset_id}"
    if bigquery is not None:
        dataset = bigquery.Dataset(dataset_ref)
        dataset.location = location
        client.create_dataset(dataset, exists_ok=True)
    else:
        client.create_dataset(dataset_ref, exists_ok=True)
    job_config = None
    if bigquery is not None:
        job_config = bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.PARQUET,
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
            autodetect=True,
        )
    with path.open("rb") as handle:
        job = client.load_table_from_file(
            handle,
            f"{project}.{dataset_id}.{table_id}",
            job_config=job_config,
            location=location,
        )
        job.result()
    return int(getattr(job, "output_rows", 0) or 0)


def load_local_tables(
    data_dir: Path = Path("data"),
    project: str | None = None,
    location: str = "US",
    client: Any = None,
) -> dict[str, int]:
    if not project:
        raise ValueError("BIGQUERY_PROJECT or --project is required")
    summary: dict[str, int] = {}
    for relative_path, (dataset_id, table_id) in BQ_TABLE_MAPPING.items():
        path = Path(data_dir) / relative_path
        rows = load_parquet_to_table(
            path,
            project=project,
            dataset_id=dataset_id,
            table_id=table_id,
            client=client,
            location=location,
        )
        summary[f"{dataset_id}.{table_id}"] = rows
    return summary


def export_gold_tables(
    project: str | None,
    out_dir: Path = DEFAULT_EXPORT_DIR,
    client: Any = None,
    tables: tuple[str, ...] = GOLD_TABLES,
) -> list[Path]:
    if not project:
        raise ValueError("BIGQUERY_PROJECT or --project is required")
    client, _ = _resolve_client(client, project)
    paths: list[Path] = []
    for table in tables:
        sql = f"SELECT * FROM `{project}.gold_parking.{table}`"
        df = client.query(sql).to_dataframe()
        if not isinstance(df, pd.DataFrame):
            df = pd.DataFrame(df)
        paths.append(export_tableau(df, Path(out_dir), table))
    return paths
