from dataclasses import replace

import pytest

from parking_mvp.aws_load import (
    REDSHIFT_TABLE_MAPPING,
    copy_statement,
    load_local_tables_to_redshift,
    truncate_statement,
)
from parking_mvp.config import load_settings


def _settings():
    return replace(
        load_settings(environ={}),
        s3_bucket="parking-mvp-bucket",
        s3_prefix="parking-mvp",
        redshift_workgroup="parking-mvp-wg",
        redshift_database="parking",
        redshift_iam_role="arn:aws:iam::123456789012:role/parking-mvp-redshift-s3-read",
        aws_region="us-east-1",
    )


def _write_inputs(tmp_path):
    for relative in REDSHIFT_TABLE_MAPPING:
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"parquet")


def test_copy_and_truncate_statements():
    assert truncate_statement("bronze_parking.sf_meters_raw") == (
        "TRUNCATE TABLE bronze_parking.sf_meters_raw;"
    )
    sql = copy_statement(
        "bronze_parking.sf_meters_raw",
        "s3://bucket/parking-mvp/raw/sf/meters.parquet",
        "arn:aws:iam::123456789012:role/role",
        "us-east-1",
    )
    assert "COPY bronze_parking.sf_meters_raw" in sql
    assert "FROM 's3://bucket/parking-mvp/raw/sf/meters.parquet'" in sql
    assert "IAM_ROLE 'arn:aws:iam::123456789012:role/role'" in sql
    assert "FORMAT AS PARQUET" in sql
    assert "REGION 'us-east-1'" in sql


def test_load_local_tables_uploads_and_runs_copy(tmp_path):
    _write_inputs(tmp_path)
    uploads = []
    statements = []

    def uploader(local_path, bucket, key):
        uploads.append((str(local_path), bucket, key))

    def runner(sql):
        statements.append(sql)
        return []

    summary = load_local_tables_to_redshift(
        _settings(),
        data_dir=tmp_path,
        uploader=uploader,
        sql_runner=runner,
    )

    assert len(uploads) == 4
    assert len(statements) == 8
    assert "bronze_parking.seattle_occupancy_raw" in summary
    assert "bronze_parking.sf_transactions_raw" in summary
    keys = [item[2] for item in uploads]
    assert "parking-mvp/raw/seattle/occupancy.parquet" in keys
    assert "parking-mvp/raw/sf/meters.parquet" in keys
    assert all(key.startswith("parking-mvp/raw/") for key in keys)
    copy_sql = [sql for sql in statements if sql.startswith("COPY")]
    assert len(copy_sql) == 4
    expected_uri = "s3://parking-mvp-bucket/parking-mvp/raw/sf/meters.parquet"
    assert any(expected_uri in sql for sql in copy_sql)


def test_load_local_tables_validates_required_settings(tmp_path):
    _write_inputs(tmp_path)
    settings = replace(load_settings(environ={}), s3_bucket=None)
    with pytest.raises(ValueError, match="S3_BUCKET"):
        load_local_tables_to_redshift(settings, data_dir=tmp_path)
    settings = replace(_settings(), redshift_iam_role=None)
    with pytest.raises(ValueError, match="REDSHIFT_IAM_ROLE"):
        load_local_tables_to_redshift(settings, data_dir=tmp_path)


def test_load_local_tables_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_local_tables_to_redshift(
            _settings(),
            data_dir=tmp_path,
            uploader=lambda *args: None,
            sql_runner=lambda *args: [],
        )
