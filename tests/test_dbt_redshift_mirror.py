from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DBT = ROOT / "dbt" / "parking_redshift"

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


def test_redshift_project_contract():
    project = yaml.safe_load((DBT / "dbt_project.yml").read_text())
    assert project["name"] == "parking_redshift"
    assert project["profile"] == "parking_redshift"
    models = project["models"]["parking_redshift"]
    assert models["staging"]["+materialized"] == "view"
    assert models["intermediate"]["+materialized"] == "table"
    assert models["marts"]["+schema"] == "gold_parking"


def test_redshift_models_use_redshift_dialect():
    for relative in REQUIRED_MODELS:
        path = DBT / relative
        assert path.exists(), relative
        sql = path.read_text().upper()
        assert "SELECT" in sql
        assert "INSERT " not in sql and "DELETE " not in sql and "UPDATE " not in sql
    sf_sql = (DBT / "models/staging/stg_sf_transactions.sql").read_text().upper()
    assert "DATEDIFF(" in sf_sql
    hourly_sql = (DBT / "models/intermediate/int_occupancy_hourly.sql").read_text().upper()
    assert "DATE_TRUNC('HOUR'" in hourly_sql
    calendar_sql = (DBT / "models/marts/dim_calendar.sql").read_text().upper()
    assert "WITH RECURSIVE" in calendar_sql
    profiles = (DBT / "profiles.yml.example").read_text()
    assert "type: redshift" in profiles
    assert "REDSHIFT_HOST" in profiles


def test_redshift_schema_tests_declared():
    schema_files = list((DBT / "models").rglob("schema.yml"))
    assert len(schema_files) == 3
    declared = []
    for path in schema_files:
        doc = yaml.safe_load(path.read_text())
        for model in doc.get("models", []):
            for column in model.get("columns", []):
                for test in column.get("tests", []):
                    declared.append((model["name"], column["name"], test))
    assert ("stg_sf_meters", "zone_id", "not_null") in declared
    assert ("f_sf_sessions", "revenue_usd", "not_null") in declared
    assert ("dim_calendar", "date_day", "unique") in declared


def test_redshift_sql_files_exist():
    assert (ROOT / "sql" / "redshift" / "00_schemas.sql").exists()
    bronze_sql = (ROOT / "sql" / "redshift" / "01_bronze_tables.sql").read_text().lower()
    assert "create table if not exists bronze_parking.seattle_occupancy_raw" in bronze_sql
    assert "create table if not exists bronze_parking.sf_meters_raw" in bronze_sql
