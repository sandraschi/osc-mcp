"""Dashboard chat, model list and stats: these returned 404 or hardcoded placeholders."""

import json
import re
import threading
import tomllib
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import oscmcp
from oscmcp.api.main import app
from oscmcp.api.v1.endpoints import llm
from oscmcp.osc.client import OSCClient

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def engine(monkeypatch):
    """A local OpenAI-compatible server standing in for Ollama; LM Studio is not running."""
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def _reply(self, status, payload):
            body = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            self._reply(200, {"data": [{"id": "nomic-embed-text"}, {"id": "tiny:1b"}]})

        def do_POST(self):
            request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append(request)
            if request["model"] == "broken":
                self._reply(500, {"error": {"message": "out of memory"}})
            else:
                self._reply(200, {"choices": [{"message": {"content": "pong"}}]})

        def log_message(self, *_args):
            pass

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    monkeypatch.setattr(
        llm, "ENGINES", {"ollama": f"http://127.0.0.1:{httpd.server_port}", "lm_studio": "http://127.0.0.1:1"}
    )
    yield seen
    httpd.shutdown()
    httpd.server_close()


def _chat(client, **body):
    return client.post("/api/v1/llm/chat", json={"messages": [{"role": "user", "content": "ping"}], **body})


def test_providers_list_chat_models_only(client, engine):
    assert client.get("/api/v1/llm/providers").json() == {"ollama": [{"name": "tiny:1b"}], "lm_studio": []}


def test_chat_uses_requested_model(client, engine):
    reply = _chat(client, provider="ollama", model="other:7b").json()
    assert (reply["response"], reply["model"]) == ("pong", "other:7b")
    assert engine[0]["messages"] == [{"role": "user", "content": "ping"}]


def test_chat_defaults_to_first_chat_model(client, engine):
    assert _chat(client).json()["model"] == "tiny:1b"


def test_chat_errors_say_what_is_wrong(client, engine):
    offline = _chat(client, provider="lm_studio")
    assert offline.status_code == 503
    assert "lm_studio" in offline.json()["detail"]
    failed = _chat(client, model="broken")
    assert failed.status_code == 502
    assert "out of memory" in failed.json()["detail"]
    assert _chat(client, provider="nope").status_code == 422


def test_stats_are_measured(client):
    before = client.get("/api/v1/stats").json()
    sender = OSCClient("127.0.0.1", 9)
    sender.send("/x", 1)
    sender.close()
    after = client.get("/api/v1/stats").json()

    assert after["messages_sent"] == before["messages_sent"] + 1
    assert after["uptime_seconds"] >= 0
    assert after["targets"]["supercollider"]["port"] == 57110
    assert {t["status"] for t in after["targets"].values()} <= {"running", "installed", "not_installed"}


def test_version_is_the_same_everywhere(client):
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    version = project["project"]["version"]
    found = {
        "oscmcp.__version__": oscmcp.__version__,
        "tool.fastmcp": project["tool"]["fastmcp"]["version"],
        "health": client.get("/api/v1/health").json()["version"],
        "diagnostics": client.get("/api/v1/diagnostics").json()["version"],
        "capabilities": client.get("/api/v1/capabilities").json()["version"],
    }
    for name in ("manifest.json", "mcpb/manifest.json", "glama.json", "native/tauri.conf.json"):
        found[name] = json.loads((ROOT / name).read_text(encoding="utf-8"))["version"]
    for name in ("mcpb/pyproject.toml", "native/Cargo.toml"):
        found[name] = re.search(r'(?m)^version = "(.+)"', (ROOT / name).read_text(encoding="utf-8"))[1]
    assert found == dict.fromkeys(found, version)
