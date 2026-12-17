from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DBT = ROOT / "dbt" / "parking"

REQUIRED_MODELS = [
    "models/staging/stg_seattle_occupancy.sql",
    "models/staging/stg_sf_transactions.sql",
    "models/staging/stg_sf_meters.sql",
    "models/intermediate/int_occupancy_hourly.sql",
    "models/marts/f_occupancy_hourly.sql",
    "models/marts/f_sf_sessions.sql",
    "models/marts/dim_calendar.sql",
    "models/marts/dim_zone.sql",
]


def test_dbt_project_contract():
    project = yaml.safe_load((DBT / "dbt_project.yml").read_text())
    assert project["name"] == "parking"
    assert project["profile"] == "parking"
    models = project["models"]["parking"]
    assert models["staging"]["+materialized"] == "view"
    assert models["intermediate"]["+materialized"] == "table"
    assert models["marts"]["+materialized"] == "table"
    assert models["marts"]["+schema"] == "gold_parking"
    assert (DBT / "profiles.yml.example").exists()
    assert (DBT / "macros" / "generate_schema_name.sql").exists()


def test_required_model_files_exist():
    for relative in REQUIRED_MODELS:
        path = DBT / relative
        assert path.exists(), relative
        sql = path.read_text().upper()
        assert "SELECT" in sql
        assert "INSERT " not in sql and "DELETE " not in sql and "UPDATE " not in sql


def test_schema_names():
    sql = (ROOT / "sql" / "redshift" / "00_schemas.sql").read_text().lower()
    for schema in ("bronze_parking", "silver_parking", "gold_parking"):
        assert f"create schema if not exists {schema}" in sql


def test_quality_tests_declared():
    schema_files = list((DBT / "models").rglob("schema.yml"))
    assert len(schema_files) >= 3
    declared = []
    for path in schema_files:
        doc = yaml.safe_load(path.read_text())
        assert doc["version"] == 2
        for model in doc.get("models", []):
            for column in model.get("columns", []):
                for test in column.get("tests", []):
                    declared.append((model["name"], column["name"], test))
    assert ("stg_seattle_occupancy", "occupancy_ts", "not_null") in declared
    assert ("stg_sf_meters", "zone_id", "not_null") in declared
    assert ("f_sf_sessions", "revenue_usd", "not_null") in declared
    assert ("dim_calendar", "date_day", "unique") in declared


def test_models_use_bigquery_dialect():
    profiles = (DBT / "profiles.yml.example").read_text()
    assert "type: bigquery" in profiles
    assert "method: oauth" in profiles
    seattle = (DBT / "models/staging/stg_seattle_occupancy.sql").read_text()
    assert "SAFE_DIVIDE" in seattle
    sf = (DBT / "models/staging/stg_sf_transactions.sql").read_text()
    assert "TIMESTAMP_DIFF" in sf
    calendar = (DBT / "models/marts/dim_calendar.sql").read_text()
    assert "GENERATE_DATE_ARRAY" in calendar
    intermediate = (DBT / "models/intermediate/int_occupancy_hourly.sql").read_text()
    assert "TIMESTAMP_TRUNC" in intermediate
