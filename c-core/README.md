# hwdiscover C Core

Native C rewrite baseline for hardware discovery, policy generation, SQLite persistence, and HTTP API serving.

## Current C Coverage

- scan and export snapshot pipeline.
- serve command with native C HTTP endpoints for health, inventory, rescan, and key policy routes.
- policy command surface for optimize, platform-profile, kconfig, resource-control, bootconfig, secureboot, cpuopt, inputcontrol, networkstack, timecontrol, memoryopt, appcompat, unified-resource, launcher, security, ai, ai-check.
- daemon command family entrypoints for orchestration state payloads.
- command-specific policy heuristics and risk scoring (safety_score, pressure_score, risk_level, tuning hints).

## Build

GCC direct build:

    gcc -std=c11 -Wall -Wextra -Wpedantic -Iinclude src/main.c src/collectors.c src/database.c src/snapshot.c src/policies.c src/api_server.c -lsqlite3 -lws2_32 -o build/hwdiscover-c

Optional CMake build and install:

    cmake -S . -B build
    cmake --build build
    cmake --install build --prefix out

CMake now also emits alias executables:

- hwdiscover
- hwdiscover-config
- hwdiscover-bootconfig
- hwdiscover-secureboot
- hwdiscover-cpuopt
- hwdiscover-inputcontrol
- hwdiscover-memoryopt
- hwdiscover-appcompat
- hwdiscover-unifiedresource
- hwdiscover-universallauncher
- hwdiscover-security
- hwdiscover-ai
- hwdiscover-networkstack
- hwdiscover-timecontrol

## Usage

    ./build/hwdiscover-c scan --db ../hwdiscover.sqlite3
    ./build/hwdiscover-c cpuopt --mode performance --format json
    ./build/hwdiscover-c memoryopt --mode balanced --format text
    ./build/hwdiscover-c serve --host 127.0.0.1 --port 8765 --db ../hwdiscover.sqlite3
    ./build/hwdiscover-c resource-daemon --interval 1 --cycles 3 --mode balanced --goal productivity
    ./build/hwdiscover-c ai-check --format json

## API examples

    GET  /api/v1/health
    GET  /api/v1/inventory
    POST /api/v1/rescan
    GET  /api/v1/platform-profile
    GET  /api/v1/cpu-policy?mode=performance
    GET  /api/v1/memory-policy?mode=balanced
    GET  /api/v1/network-policy?mode=balanced
    GET  /api/v1/security-policy?goal=productivity&mode=balanced
    GET  /api/v1/unified-resource-policy?goal=focus&mode=performance
    GET  /api/v1/ai-assistant?goal=general&mode=balanced&prompt=diagnose

## Scope note

The C rewrite now includes broad CLI/API coverage and installable alias binaries. Full parity still requires ongoing porting of advanced optimizer internals and continuous daemon behavior semantics from Python modules.

Packaging note:
- Python package entrypoint hwdiscover now forwards to the C binary via src/hwdiscover/c_launcher.py.
- Legacy Python CLI remains available as hwdiscover-python.

OpenRouter AI integration (C):
- Set environment variable OPENROUTER_API_KEY with your OpenRouter key.
- Optional: set OPENROUTER_MODEL (default: google/gemma-4-31b-it:free).
- Optional: set OPENROUTER_TIMEOUT_SEC (default 30, valid range 5-180).
- Optional: set OPENROUTER_RETRIES (default 2, valid range 1-5).
- Connectivity check: ./build/hwdiscover-c ai-check --format json
- Example: ./build/hwdiscover-c ai --prompt "diagnose network instability" --goal general --mode balanced --format json