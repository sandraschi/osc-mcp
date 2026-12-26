# Installation

> **First time?** Complete [docs/ONBOARDING.md](docs/ONBOARDING.md) before expecting
> any of the wrapped apps (Ableton, TouchDesigner, VRChat, VCV Rack, SuperCollider,
> Max/MSP, Resolume, QLab, Pure Data, OBS) to actually respond to calls.

## 🚀 Quick Start (recommended)

```powershell
# Install just if you don't have it
winget install Casey.Just    # Windows
# scoop install just          # Windows (alternative)
# brew install just           # macOS
# sudo apt install just       # Debian/Ubuntu
# cargo install just          # Linux (Rust)

git clone https://github.com/sandraschi/osc-mcp
cd osc-mcp
just
```

The interactive recipe dashboard opens in your browser. From there:

```powershell
just bootstrap   # install all dependencies
just serve       # start the MCP server (stdio)
.\start.ps1      # start the dashboard and its backend
```

> **Why not `pip install`?** MCP servers bundle webapps, configs, project scaffolding, and tooling that a flat Python package can't deliver. PyPI offers no safety advantage — it doesn't audit packages either. `just` gives you the complete, ready-to-run stack.

---

## 🐌 Traditional Setup

If you prefer not to use `just`:

1. Install [Python 3.13+](https://python.org) and [uv](https://docs.astral.sh/uv/)
2. Clone and enter the repo:
   ```powershell
   git clone https://github.com/sandraschi/osc-mcp
   cd osc-mcp
   ```
3. Install dependencies:
   ```powershell
   uv sync --all-extras
   ```
4. Start the server:
   ```powershell
   # stdio mode (for MCP clients like Claude Desktop)
   uv run python -m oscmcp

   # Web dashboard: backend on 10767, frontend on 10766
   .\start.ps1
   ```
5. Open `http://localhost:10766`.

---

## ❓ Troubleshooting

| Issue | Fix |
|---|---|
| `just` not found | Install via `winget install Casey.Just`, `scoop install just`, or `brew install just` |
| Port conflict | Run `.\start.ps1` again: it frees ports 10766 and 10767 before starting |
| Dependencies out of sync | `uv sync --all-extras` |
| Something else | [Open a GitHub issue](https://github.com/sandraschi/osc-mcp/issues) |

---

*See the main [README](README.md) for feature overview and documentation.*
