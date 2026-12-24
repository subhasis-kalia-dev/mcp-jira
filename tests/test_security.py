import os
import sys

import pytest
from starlette.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import server  # noqa: E402

TOKEN = "t" * 40
INIT = {
    "jsonrpc": "2.0", "id": 1, "method": "initialize",
    "params": {"protocolVersion": "2025-03-26", "capabilities": {},
               "clientInfo": {"name": "test", "version": "1"}},
}
ACCEPT = {"Accept": "application/json, text/event-stream"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(server, "MCP_AUTH_TOKEN", TOKEN)
    with TestClient(server.build_app(), base_url="http://localhost:8000") as c:
        yield c


@pytest.mark.parametrize("header", [None, "", "Bearer", "Bearer wrong", TOKEN, f"Basic {TOKEN}", f"Bearer {TOKEN}x"])
def test_rejects_missing_or_wrong_token(client, header):
    headers = dict(ACCEPT, **({} if header is None else {"Authorization": header}))
    assert client.post("/mcp", json=INIT, headers=headers).status_code == 401


def test_accepts_correct_token(client):
    r = client.post("/mcp", json=INIT, headers={**ACCEPT, "Authorization": f"Bearer {TOKEN}"})
    assert r.status_code == 200 and "Jira MCP Server" in r.text


def test_unknown_host_is_rejected(client):
    r = client.post("/mcp", json=INIT, headers={**ACCEPT, "Authorization": f"Bearer {TOKEN}", "Host": "evil.example"})
    assert r.status_code in (403, 421)


@pytest.mark.parametrize("token", ["", "short"])
def test_will_not_start_without_a_strong_token(monkeypatch, token):
    monkeypatch.setattr(server, "MCP_AUTH_TOKEN", token)
    with pytest.raises(ValueError):
        server.build_app()


@pytest.mark.parametrize("key", ["../../myself", "ABC-1/../../user", "ABC-1?expand=x", "ABC", "", "ABC-1\n"])
def test_bad_issue_keys_never_reach_jira(monkeypatch, key):
    monkeypatch.setattr(server.requests, "get", lambda *a, **k: pytest.fail("called Jira"))
    assert server.get_jira_issue(key).startswith("Invalid issue key")


def test_valid_issue(monkeypatch):
    class R:
        status_code = 200

        def json(self):
            return {"key": "ABC-1", "fields": {"summary": "Hello", "labels": ["x"]}}

    monkeypatch.setattr(server.requests, "get", lambda *a, **k: R())
    text = server.get_jira_issue("ABC-1")
    assert "Summary: Hello" in text and "Labels: x\nPriority" in text
