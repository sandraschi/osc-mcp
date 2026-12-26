"""The installed app's port is written in several places that must agree.

It must also differ from the dev backend's: the app kills old copies of itself and takes
its port at launch.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def test_native_port_is_consistent_and_not_the_dev_port():
    rust = _read("native/src/backend.rs")
    port = int(re.search(r"BACKEND_PORT: u16 = (\d+)", rust)[1])
    csp = json.loads(_read("native/tauri.conf.json"))["app"]["security"]["csp"]

    assert {int(p) for p in re.findall(r"127\.0\.0\.1:(\d+)", csp)} == {port}
    assert json.loads(_read("scripts/cua-nsis-config.json"))["backend_port"] == port
    assert port != int(re.search(r"BackendPort\s*=\s*(\d+)", _read("fleet-start.config.ps1"))[1])
    assert "OwningProcess" not in rust, "must not kill whatever program holds the port"


def test_dashboard_takes_its_backend_address_from_one_place():
    pages = [p for p in (ROOT / "web_sota" / "src").rglob("*") if p.suffix in {".ts", ".tsx"}]
    offenders = [p.name for p in pages if re.search(r"http://(localhost|127\.0\.0\.1):10767", p.read_text("utf-8"))]
    assert offenders == ["api.ts"]
