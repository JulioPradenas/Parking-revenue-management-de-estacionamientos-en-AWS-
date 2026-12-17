from unittest.mock import MagicMock

import pytest

from parking_mvp.text_to_sql import build_prompt, generate_sql, validate_read_only_sql


def test_valid_select_gets_limit():
    result = validate_read_only_sql("SELECT zone_id FROM gold_parking.dim_zone")
    assert result.endswith("LIMIT 1000")


def test_cte_is_allowed():
    sql = (
        "WITH totals AS (SELECT zone_id, COUNT(*) AS n "
        "FROM gold_parking.f_sf_sessions GROUP BY zone_id) "
        "SELECT * FROM totals"
    )
    result = validate_read_only_sql(sql)
    assert result.strip().startswith("WITH")
    assert result.endswith("LIMIT 1000")


def test_existing_limit_is_kept():
    sql = "SELECT * FROM t LIMIT 25"
    assert validate_read_only_sql(sql).strip() == sql


def test_excessive_limit_rejected():
    with pytest.raises(ValueError):
        validate_read_only_sql("SELECT * FROM t LIMIT 1001")


def test_dml_and_multiple_statements_rejected():
    bad_statements = [
        "DELETE FROM gold_parking.f_sf_sessions",
        "UPDATE t SET a = 1",
        "INSERT INTO t VALUES (1)",
        "DROP TABLE t",
        "ALTER TABLE t ADD COLUMN a INT",
        "CREATE TABLE t (a INT)",
        "COPY t FROM 's3://bucket/key'",
        "UNLOAD ('SELECT 1') TO 's3://bucket/key'",
        "CALL some_proc()",
        "MERGE INTO t USING s ON t.id = s.id WHEN MATCHED THEN DELETE",
        "SELECT 1; SELECT 2",
        "SELECT 1; DROP TABLE t",
        "  WITH x AS (SELECT 1) INSERT INTO t SELECT * FROM x",
        "",
    ]
    for sql in bad_statements:
        with pytest.raises(ValueError):
            validate_read_only_sql(sql)


def test_malicious_comments_rejected():
    for sql in (
        "SELECT 1 -- drop table t",
        "/* comment */ SELECT 1",
        "SELECT 1 /* x */ ; DROP TABLE t",
    ):
        with pytest.raises(ValueError):
            validate_read_only_sql(sql)


def test_string_literals_are_ignored_by_keyword_scan():
    sql = "SELECT zone_id FROM gold_parking.dim_zone WHERE zone_name = 'DROP TABLE; COPY'"
    result = validate_read_only_sql(sql)
    assert result.endswith("LIMIT 1000")


def test_build_prompt_contains_question_and_schema():
    prompt = build_prompt(
        "Cual es el ingreso por zona?",
        "gold_parking.f_sf_sessions(zone_id, revenue_usd)",
    )
    assert "Cual es el ingreso por zona?" in prompt
    assert "f_sf_sessions" in prompt
    assert "solo lectura" in prompt


def test_generate_sql_requires_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        generate_sql("cuantas zonas hay?", "gold_parking.dim_zone(zone_id)")


def test_generate_sql_uses_client_and_validates():
    client = MagicMock()
    client.models.generate_content.return_value = MagicMock(
        text="```sql\nSELECT zone_id FROM gold_parking.dim_zone\n```"
    )
    sql = generate_sql(
        "cuantas zonas hay?", "gold_parking.dim_zone(zone_id)", client=client
    )
    assert sql == "SELECT zone_id FROM gold_parking.dim_zone\nLIMIT 1000"


def test_generate_sql_rejects_unsafe_response():
    client = MagicMock()
    client.models.generate_content.return_value = MagicMock(
        text="DROP TABLE gold_parking.dim_zone"
    )
    with pytest.raises(ValueError):
        generate_sql("borra todo", "gold_parking.dim_zone(zone_id)", client=client)
