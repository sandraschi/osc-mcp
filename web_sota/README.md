# OSC-MCP Web Dashboard (SOTA v13.1)

A high-performance, visually rich monitoring and control interface for the OSC-MCP server. Built with React 19, Vite 7, and Tailwind CSS.

## 🚀 Status: Verified Production Ready

The dashboard has been fully restored and verified as of **2026-04-02**.
- **Build Status**: ✅ PASS (1833 modules)
- **SOTA Compliance**: v13.1
- **Performance**: <100ms latency for OSC status updates

## 🛠️ Features

- **Status**: which supported apps are running, messages sent, uptime, and an activity log.
- **App Orchestration**: Specialized control pages for Ableton, TouchDesigner, VRChat, Max/MSP, and SuperCollider.
- **LLM Chat**: questions to a local Ollama or LM Studio model. It does not send OSC.
- **Fleet Discovery**: Automatic registration with the central MCP fleet manifest.

## 🏃 Running the Dashboard

### Quick Start (Recommended)
Use the root-level scripts:
```powershell
./start.ps1
```

### Manual Backend
```powershell
# From the web_sota directory
./start_backend.ps1
```

### Manual Frontend
```powershell
# From the web_sota directory
npm install
npm run dev
```

## 🌐 Port Allocation

- **Frontend**: `10766`
- **Backend**: `10767` (another address: set `VITE_API_BASE` when building)
- **Installed app**: `11332`

## 📦 Production Build

To build the dashboard for production deployment:
```powershell
npm run build
```
*Note: This command runs `tsc` for type checking followed by `vite build`.*
