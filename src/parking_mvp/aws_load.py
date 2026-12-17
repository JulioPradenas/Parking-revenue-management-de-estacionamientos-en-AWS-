"""Upload local raw Parquet to S3 and COPY into Redshift bronze tables."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from parking_mvp.config import Settings
from parking_mvp.ingest import upload_file
from parking_mvp.warehouse import execute_statement

REDSHIFT_TABLE_MAPPING = {
    Path("raw/seattle/occupancy.parquet"): (
        "bronze_parking.seattle_occupancy_raw",
        "raw/seattle/occupancy.parquet",
    ),
    Path("raw/seattle/blockfaces.parquet"): (
        "bronze_parking.seattle_blockfaces_raw",
        "raw/seattle/blockfaces.parquet",
    ),
    Path("raw/sf/transactions.parquet"): (
        "bronze_parking.sf_transactions_raw",
        "raw/sf/transactions.parquet",
    ),
    Path("raw/sf/meters.parquet"): (
        "bronze_parking.sf_meters_raw",
        "raw/sf/meters.parquet",
    ),
}


def copy_statement(table: str, s3_uri: str, iam_role: str, region: str) -> str:
    return (
        f"COPY {table}\n"
        f"FROM '{s3_uri}'\n"
        f"IAM_ROLE '{iam_role}'\n"
        f"FORMAT AS PARQUET\n"
        f"REGION '{region}';"
    )


def truncate_statement(table: str) -> str:
    return f"TRUNCATE TABLE {table};"


def load_local_tables_to_redshift(
    settings: Settings,
    data_dir: Path = Path("data"),
    client: Any = None,
    uploader: Callable[..., None] = upload_file,
    sql_runner: Callable[[str], Any] | None = None,
    sleep: float = 1.0,
) -> dict[str, int]:
    if not settings.s3_bucket:
        raise ValueError("S3_BUCKET is required")
    if not settings.redshift_workgroup:
        raise ValueError("REDSHIFT_WORKGROUP is required")
    if not settings.redshift_iam_role:
        raise ValueError("REDSHIFT_IAM_ROLE is required")
    data_dir = Path(data_dir)
    prefix = settings.s3_prefix.rstrip("/")

    def default_runner(sql: str) -> Any:
        return execute_statement(
            sql,
            workgroup=settings.redshift_workgroup or "",
            database=settings.redshift_database,
            region=settings.aws_region,
            client=client,
            sleep=sleep,
        )

    runner = sql_runner or default_runner
    summary: dict[str, int] = {}
    for relative_path, (table, key_suffix) in REDSHIFT_TABLE_MAPPING.items():
        local_path = data_dir / relative_path
        if not local_path.exists():
            raise FileNotFoundError(f"local parquet not found: {local_path}")
        key = f"{prefix}/{key_suffix}"
        uploader(local_path, settings.s3_bucket, key)
        s3_uri = f"s3://{settings.s3_bucket}/{key}"
        runner(truncate_statement(table))
        result = runner(
            copy_statement(
                table,
                s3_uri,
                settings.redshift_iam_role,
                settings.aws_region,
            )
        )
        summary[table] = len(result) if isinstance(result, list) else 0
    return summary
