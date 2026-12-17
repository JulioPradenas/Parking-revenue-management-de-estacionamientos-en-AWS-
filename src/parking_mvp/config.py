"""Configuration loaded from environment variables with safe defaults."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    aws_region: str
    aws_profile: str | None
    s3_bucket: str | None
    s3_prefix: str
    redshift_workgroup: str | None
    redshift_database: str
    redshift_iam_role: str | None
    seattle_days: int
    seattle_blockfaces: int
    sf_months: int
    sf_meters: int
    random_seed: int
    bigquery_project: str | None
    bigquery_location: str


def _optional(env: Mapping[str, str], key: str) -> str | None:
    value = env.get(key, "").strip()
    return value or None


def _int_in_range(
    env: Mapping[str, str], key: str, default: int, low: int, high: int
) -> int:
    raw = env.get(key, "").strip()
    value = default if raw == "" else int(raw)
    if not low <= value <= high:
        raise ValueError(f"{key}={value} must be between {low} and {high}")
    return value


def _read_dotenv(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            values[key] = value
    return values


def load_dotenv_into_environ(path: Path = Path(".env")) -> None:
    for key, value in _read_dotenv(path).items():
        os.environ.setdefault(key, value)


def load_settings(environ: Mapping[str, str] | None = None) -> Settings:
    if environ is None:
        env: Mapping[str, str] = {**_read_dotenv(Path(".env")), **os.environ}
    else:
        env = environ
    return Settings(
        aws_region=env.get("AWS_REGION", "us-east-1").strip() or "us-east-1",
        aws_profile=_optional(env, "AWS_PROFILE"),
        s3_bucket=_optional(env, "S3_BUCKET"),
        s3_prefix=env.get("S3_PREFIX", "parking-mvp").strip() or "parking-mvp",
        redshift_workgroup=_optional(env, "REDSHIFT_WORKGROUP"),
        redshift_database=env.get("REDSHIFT_DATABASE", "parking").strip() or "parking",
        redshift_iam_role=_optional(env, "REDSHIFT_IAM_ROLE"),
        seattle_days=_int_in_range(env, "SEATTLE_DAYS", 90, 30, 120),
        seattle_blockfaces=_int_in_range(env, "SEATTLE_BLOCKFACES", 40, 10, 80),
        sf_months=_int_in_range(env, "SF_MONTHS", 6, 2, 12),
        sf_meters=_int_in_range(env, "SF_METERS", 150, 20, 300),
        random_seed=_int_in_range(env, "RANDOM_SEED", 42, 0, 2**31 - 1),
        bigquery_project=_optional(env, "BIGQUERY_PROJECT"),
        bigquery_location=env.get("BIGQUERY_LOCATION", "US").strip() or "US",
    )
