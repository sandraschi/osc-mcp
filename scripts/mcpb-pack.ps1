# Entry point of `just mcpb-pack` (scripts/just/fleet.just); the full pipeline is mcpb/pack.ps1.
$ErrorActionPreference = "Stop"
& (Join-Path $PSScriptRoot "..\mcpb\pack.ps1")
