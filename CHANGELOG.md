# Changelog

## 0.1.7 — 2026-12-15

Wave7 **honesty gates + repro** (DeepSeek + Qwen Max + principal):

- `contracts.GAPS` + MCP/CLI honesty exposes gaps + exit_codes; MCP `exit_code`/`exit_name`
- Bundle `schema_version` + fail-closed unsupported schema (exit 72)
- Shrink `--verify` rejects vacuous re-exec (exit 20); cassette structural validate (exit 73)
- `chronoforge repro` one-command from bundle; explore `--budget-steps`
- `init --force` writes `.bak` (unless `--no-backup`)
- Docs: DETERMINISM “not deterministic”, BEGINNER ready=false, PURPOSE↔PEERS
- CI: ubuntu+windows gate + timeouts; macOS not a release gate (runner queue honesty)

Not PASS. Not soak. `ready=false`.

## 0.1.6 — 2026-12-14

Wave6 **cross-platform install** (DeepSeek + Qwen Max + principal):

- `install.sh` for Linux/macOS (venv + wrapper `chronoforge.sh` + MCP absolute path snippet)
- Keep Windows A/B (`install.bat`, exe/zip); Universal C (pip/uvx) first in docs
- CI matrix: ubuntu + windows + macos (Python 3.12 + ubuntu 3.11)
- `.gitattributes` LF/CRLF hygiene; `doctor --determinism` reports OS/arch + install channels
- Honesty `platforms` block; MCP docs per-OS
- *nix portable tar = LATER (`scripts/build_portable.sh` exits 70, not shipped)

Not PASS. Not soak. `ready=false`.

## 0.1.5 — 2026-12-14

Wave5 **MCP Cursor surface** (DeepSeek + Qwen Max + principal):

- `chronoforge mcp` stdio JSON-RPC `2024-11-05` + `--selftest`
- Tools: `chronoforge_run`, `chronoforge_shrink_verify`, `chronoforge_verify_bundle`, `chronoforge_doctor`, `chronoforge_honesty`
- `server.json`, `glama.json`, `docs/MCP.md`, `docs/GLAMA.md`, README badges + Cursor snippet
- Path traversal rejected; MCP net limited to `local|replay` (no hybrid/live)
- PEERS gaps table; Windows A/B/C install unchanged
- `scripts/mcp_server.py` + console script `dup-chronoforge-mcp`

Not PASS. Not soak. `ready=false`.

## 0.1.4 — 2026-12-14

Wave4 **Windows pack + peer map** (DeepSeek + Qwen Max + principal):

- Roomba-style install: `install.bat`, `scripts/install_windows.ps1`, `build_exe.ps1`, `smoke_exe.ps1`, `build_zip.ps1`
- PyInstaller entry (`scripts/entrypoint.py` + `launcher.py`); optional `pip install -e ".[pack]"`
- Docs: `INSTALL.md`, `PEERS.md`; README A/B/C; BEGINNER install pointer
- `chronoforge init --force` (skip existing unless forced)
- Shrink `--verify` negative coverage in tests
- SmartScreen / unsigned PE honesty in INSTALL
- CLI stdout UTF-8 / replace for Windows cp125x + PyInstaller (≠ in JSON)

Not PASS. Not soak. `ready=false`.

## 0.1.3 — 2026-12-14

Wave3 **Verdict Integrity** (DeepSeek + Qwen Max + principal):

- Vacuity ledger on `check_run` + `--strict` → exit 20
- Drift classification (`DRIFT_*`) on replay / fingerprint
- `doctor --determinism` envelope/env snapshot
- `shrink --verify` re-exec failure signature (+ choice diff)
- `chronoforge init` starter scaffold
- `chronoforge verify-bundle`
- `--format ndjson` on key commands
- Exit-code taxonomy v1 (`docs/EXIT_CODES.md`)
- Docs: `DETERMINISM.md`, PURPOSE micro-nuances; honesty: crash_restart/durability/vacuity
- Rust crate remains **experimental skeleton** (not wired)

Not PASS. Not soak.

## 0.1.2 — 2026-12-14

Hybrid net, ChoiceLog, liveness, Rust skeleton, honesty.html.

## 0.1.1 — 2026-12-14

Doctor, bundle, explore, explain, beginner docs.

## 0.1.0 — 2026-12-14

Initial public kernel.
