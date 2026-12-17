from unittest.mock import MagicMock, patch

import pytest

from parking_mvp.warehouse import execute_statement


def test_execute_statement_polls_until_finished():
    client = MagicMock()
    client.execute_statement.return_value = {"Id": "stmt-1"}
    client.describe_statement.side_effect = [
        {"Status": "PENDING"},
        {"Status": "STARTED"},
        {
            "Status": "FINISHED",
            "HasResultSet": True,
        },
    ]
    client.get_statement_result.return_value = {
        "ColumnMetadata": [{"name": "n"}],
        "Records": [[{"longValue": 3}]],
    }

    with patch("parking_mvp.warehouse.time.sleep") as sleep:
        rows = execute_statement(
            "SELECT 1", "wg", "parking", "us-east-1", client=client, sleep=0.01
        )

    assert rows == [{"n": 3}]
    assert sleep.call_count == 2
    client.execute_statement.assert_called_once_with(
        Database="parking", WorkgroupName="wg", Sql="SELECT 1"
    )


def test_execute_statement_without_result_set():
    client = MagicMock()
    client.execute_statement.return_value = {"Id": "stmt-2"}
    client.describe_statement.return_value = {"Status": "FINISHED", "HasResultSet": False}

    rows = execute_statement(
        "CREATE TABLE x (a INT)", "wg", "parking", "us-east-1", client=client
    )
    assert rows == []
    client.get_statement_result.assert_not_called()


def test_raises_on_failed_statement():
    client = MagicMock()
    client.execute_statement.return_value = {"Id": "stmt-3"}
    client.describe_statement.return_value = {"Status": "FAILED", "Error": "syntax error"}

    with pytest.raises(RuntimeError, match="syntax error"):
        execute_statement("BAD SQL", "wg", "parking", "us-east-1", client=client)
