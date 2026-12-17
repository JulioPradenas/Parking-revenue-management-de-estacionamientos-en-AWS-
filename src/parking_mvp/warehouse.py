"""Redshift Data API helper with bounded polling."""

from __future__ import annotations

import time
from typing import Any

import boto3

TERMINAL_FAILURES = {"FAILED", "ABORTED"}
VALUE_KEYS = ("stringValue", "longValue", "doubleValue", "booleanValue")


def _field_value(field: dict[str, Any]) -> Any:
    if field.get("isNull"):
        return None
    for key in VALUE_KEYS:
        if key in field:
            return field[key]
    return None


def _fetch_results(client: Any, statement_id: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    next_token: str | None = None
    while True:
        params: dict[str, Any] = {"Id": statement_id}
        if next_token:
            params["NextToken"] = next_token
        result = client.get_statement_result(**params)
        columns = [col["name"] for col in result.get("ColumnMetadata", [])]
        for record in result.get("Records", []):
            values = [_field_value(field) for field in record]
            rows.append(dict(zip(columns, values)))
        next_token = result.get("NextToken")
        if not next_token:
            return rows


def execute_statement(
    sql: str,
    workgroup: str,
    database: str,
    region: str,
    client: Any = None,
    sleep: float = 1.0,
    max_attempts: int = 120,
) -> list[dict[str, Any]]:
    if client is None:
        client = boto3.client("redshift-data", region_name=region)
    response = client.execute_statement(
        Database=database,
        WorkgroupName=workgroup,
        Sql=sql,
    )
    statement_id = response["Id"]
    for _ in range(max_attempts):
        description = client.describe_statement(Id=statement_id)
        status = description["Status"]
        if status == "FINISHED":
            if description.get("HasResultSet"):
                return _fetch_results(client, statement_id)
            return []
        if status in TERMINAL_FAILURES:
            error = description.get("Error", "")
            raise RuntimeError(f"Redshift statement {statement_id} {status}: {error}")
        time.sleep(sleep)
    raise TimeoutError(
        f"Redshift statement {statement_id} did not finish after {max_attempts} polls"
    )
