"""/api/logs on the backend the dashboard uses; the Logs page crashed without it."""

import csv
import io

import pytest
from fastapi.testclient import TestClient

from oscmcp.api.main import app


@pytest.fixture
def client():
    with TestClient(app) as c:
        c.delete("/api/logs")
        yield c


def _call(client, name="get_reactive_triggers", **arguments):
    return client.post("/api/v1/tools/call", json={"name": name, "arguments": arguments})


def test_server_start_is_logged():
    with TestClient(app) as c:
        assert c.get("/api/logs", params={"kind": "server"}).json()["entries"][0]["detail"] == "Server started"


def test_tool_calls_are_logged_with_outcome(client):
    _call(client)
    _call(client, name="no_such_tool")
    page = client.get("/api/logs", params={"limit": 50, "offset": 0, "sort": "desc"}).json()

    assert page["total"] == 2
    failed, succeeded = page["entries"]
    assert (failed["level"], failed["kind"]) == ("ERROR", "tool_call")
    assert "no_such_tool" in failed["detail"]
    assert (succeeded["level"], succeeded["meta"]["tool"]) == ("INFO", "get_reactive_triggers")


def test_paging_filters_and_tail(client):
    for _ in range(3):
        _call(client)
    _call(client, name="no_such_tool")
    get = lambda **p: client.get("/api/logs", params=p).json()  # noqa: E731

    assert len(get(limit=2)["entries"]) == 2
    assert len(get(limit=2, offset=3)["entries"]) == 1
    assert get(level="ERROR")["total"] == 1
    assert get(search="NO_SUCH")["total"] == 1
    newest, second = get(limit=2)["entries"]
    assert [e["id"] for e in get(after_id=second["id"])["entries"]] == [newest["id"]]


def test_export_and_clear(client):
    _call(client)
    exported = client.get("/api/logs/export", params={"format": "csv"})
    assert "attachment" in exported.headers["content-disposition"]
    assert len(list(csv.DictReader(io.StringIO(exported.text)))) == 1
    assert len(client.get("/api/logs/export").json()) == 1

    assert client.delete("/api/logs").json()["success"] is True
    assert client.get("/api/logs/stats").json()["total"] == 0
