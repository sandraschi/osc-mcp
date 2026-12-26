"""The launchers must start the backend the dashboard actually talks to.

fleet-start.config.ps1 pointed at web_sota/backend/server.py (health + logs only), so
every /api/v1 call from the dashboard was a 404 while the health check stayed green.
start.ps1 ran ``python -m oscmcp``, which ignores OSC_MCP_PORT and serves stdio, so the
backend port never opened at all.
"""

import importlib
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]


def _config_value(key: str) -> str | None:
    text = (ROOT / "fleet-start.config.ps1").read_text(encoding="utf-8")
    match = re.search(rf"^\s*{key}\s*=\s*'([^']*)'", text, re.MULTILINE)
    return match.group(1) if match else None


def test_fleet_start_config_serves_the_dashboard_api(monkeypatch):
    work_dir = ROOT / (_config_value("WorkDir") or ".").replace("\\", "/")
    monkeypatch.syspath_prepend(str(work_dir))
    module_name, _, attr = _config_value("UvicornTarget").partition(":")
    client = TestClient(getattr(importlib.import_module(module_name), attr))

    assert client.get(_config_value("HealthPath")).status_code == 200
    for path in ("/api/v1/stats", "/api/v1/tools/", "/api/v1/skills/", "/api/v1/vcv-presets/"):
        assert client.get(path).status_code == 200, path


def test_start_ps1_backend_command_opens_the_port():
    script = (ROOT / "start.ps1").read_text(encoding="utf-8")
    command = re.search(r"^\s*uv run (?:python )?(.+?)\s*$", script, re.MULTILINE).group(1)
    health_path = re.search(r"127\.0\.0\.1:\$BackendPort(/\S*?)\"", script).group(1)

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    process = subprocess.Popen(
        [sys.executable, *command.split()],
        cwd=ROOT,
        env={**os.environ, "OSC_MCP_PORT": str(port), "PYTHONPATH": str(ROOT / "src")},
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}{health_path}", timeout=2) as response:
                    assert response.status == 200
                    return
            except OSError:
                time.sleep(0.25)
        pytest.fail(f"`{command}` never served {health_path} on OSC_MCP_PORT")
    finally:
        process.kill()
        process.wait()
