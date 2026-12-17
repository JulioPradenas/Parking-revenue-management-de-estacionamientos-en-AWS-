"""Write raw data to Parquet and optionally upload to S3."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


def write_parquet(rows: Iterable[Mapping[str, Any]], path: Path) -> int:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    records = list(rows)
    if not records:
        pq.write_table(pa.table({}), path)
        return 0
    df = pd.DataFrame.from_records(records)
    df.to_parquet(path, index=False, engine="pyarrow")
    return len(df)


def upload_file(
    local_path: Path,
    bucket: str | None,
    key: str,
    s3_client: Any = None,
) -> None:
    if not bucket:
        return
    if s3_client is None:
        import boto3

        s3_client = boto3.client("s3")
    s3_client.upload_file(str(local_path), bucket, key)
