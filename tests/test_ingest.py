from unittest.mock import MagicMock

import pandas as pd

from parking_mvp.ingest import upload_file, write_parquet


def test_write_parquet_returns_row_count(tmp_path):
    path = tmp_path / "nested" / "part-0.parquet"
    rows = [{"id": "a", "value": 1}, {"id": "b", "value": 2}]

    count = write_parquet(rows, path)

    assert count == 2
    assert path.exists()
    result = pd.read_parquet(path)
    assert result["id"].tolist() == ["a", "b"]
    assert result["value"].tolist() == [1, 2]


def test_write_parquet_empty(tmp_path):
    path = tmp_path / "empty.parquet"
    assert write_parquet([], path) == 0
    assert path.exists()


def test_upload_file_skips_without_bucket(tmp_path):
    path = tmp_path / "data.parquet"
    path.write_bytes(b"x")
    client = MagicMock()

    upload_file(path, None, "key.parquet", s3_client=client)
    upload_file(path, "", "key.parquet", s3_client=client)

    client.upload_file.assert_not_called()


def test_upload_file_calls_s3_client(tmp_path):
    path = tmp_path / "data.parquet"
    path.write_bytes(b"x")
    client = MagicMock()

    upload_file(path, "my-bucket", "parking-mvp/data.parquet", s3_client=client)

    client.upload_file.assert_called_once_with(
        str(path), "my-bucket", "parking-mvp/data.parquet"
    )
