from unittest.mock import MagicMock, patch

import pytest

from parking_mvp.socrata import SocrataClient


class FakeResponse:
    def __init__(self, status_code=200, payload=None, headers=None):
        self.status_code = status_code
        self._payload = payload if payload is not None else []
        self.headers = headers or {}

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


def test_socrata_pagination_uses_app_token():
    session = MagicMock()
    session.get.side_effect = [
        FakeResponse(payload=[{"a": 1}, {"a": 2}]),
        FakeResponse(payload=[{"a": 3}]),
    ]
    client = SocrataClient(
        "data.seattle.gov", "7c2e-uany", app_token="secret-token", session=session
    )

    pages = list(client.pages(where="paidoccupancy='Y'", limit=2))

    assert pages == [[{"a": 1}, {"a": 2}], [{"a": 3}]]
    first = session.get.call_args_list[0]
    assert first.kwargs["headers"]["X-App-Token"] == "secret-token"
    assert first.kwargs["params"]["$limit"] == "2"
    assert first.kwargs["params"]["$offset"] == "0"
    assert first.kwargs["params"]["$where"] == "paidoccupancy='Y'"
    second = session.get.call_args_list[1]
    assert second.kwargs["params"]["$offset"] == "2"


def test_pagination_stops_on_empty_page():
    session = MagicMock()
    session.get.side_effect = [FakeResponse(payload=[])]
    client = SocrataClient("data.seattle.gov", "7c2e-uany", session=session)

    assert list(client.pages(limit=100)) == []
    assert session.get.call_count == 1


def test_retry_on_429():
    session = MagicMock()
    session.get.side_effect = [
        FakeResponse(status_code=429, headers={"Retry-After": "0.5"}),
        FakeResponse(payload=[{"count": "37"}]),
    ]
    client = SocrataClient("data.seattle.gov", "7c2e-uany", session=session)

    with patch("parking_mvp.socrata.time.sleep") as sleep:
        assert client.count() == 37

    sleep.assert_called_once_with(0.5)
    assert session.get.call_count == 2


def test_count_includes_where():
    session = MagicMock()
    session.get.return_value = FakeResponse(payload=[{"n": "12"}])
    client = SocrataClient("data.sfgov.org", "imvp-dq3v", session=session)

    assert client.count(where="post_id='1'") == 12
    params = session.get.call_args.kwargs["params"]
    assert params["$select"].startswith("count(*)")
    assert params["$where"] == "post_id='1'"


def test_retry_exhausted_raises():
    session = MagicMock()
    session.get.side_effect = [
        FakeResponse(status_code=503),
        FakeResponse(status_code=503),
    ]
    client = SocrataClient(
        "data.seattle.gov", "7c2e-uany", session=session, max_retries=1
    )

    with patch("parking_mvp.socrata.time.sleep"), pytest.raises(RuntimeError):
        client.count()
