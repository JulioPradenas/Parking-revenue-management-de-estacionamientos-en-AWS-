from unittest.mock import patch

import pandas as pd

from parking_mvp.ai_service import answer_question


class FakeResult:
    total_bytes_processed = 123

    def __iter__(self):
        return iter([{"total_zones": 10}])


class FakeQuery:
    def result(self):
        return FakeResult()


class FakeBQClient:
    def __init__(self):
        self.sql = None

    def query(self, sql, **kwargs):
        self.sql = sql
        self.job_config = kwargs.get("job_config")
        return FakeQuery()


def test_answer_question_returns_sql_and_rows():
    client = FakeBQClient()
    with patch(
        "parking_mvp.ai_service.generate_sql",
        return_value="SELECT COUNT(*) AS total_zones FROM gold_parking.dim_zone\nLIMIT 1000",
    ):
        result = answer_question("¿Cuántas zonas hay?", project="p", client=client)

    assert result["sql"].startswith("SELECT COUNT")
    assert result["rows"] == [{"total_zones": 10}]
    assert result["row_count"] == 1
    assert client.sql is not None


def test_answer_question_requires_project():
    try:
        answer_question("hola", project="", client=FakeBQClient())
    except ValueError as exc:
        assert "project" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_answer_question_with_pandas_friendly_rows():
    client = FakeBQClient()
    with patch("parking_mvp.ai_service.generate_sql", return_value="SELECT 1\nLIMIT 1000"):
        result = answer_question("pregunta", project="p", client=client)
    assert pd.DataFrame(result["rows"]).shape == (1, 1)
