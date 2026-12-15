# Changelog

## 0.1.17 — 2026-12-15

Target release: v0.1.17

PyPI OIDC / Publish run: https://github.com/Gruver87/dup-chronoforge/actions/runs/49559025296

Docs ship so PyPI matches GitHub `main`:

- README «5 багов»: plain language (живость / инъекция сбоя / инварианты / история вызовов) — no props/liveness/faults/chaos/DSG-G0 jargon on the product page
- Copy-paste polish: `repro --emit-script`, `verify-bundle`, note on exit `10`
- `examples/README.md` + `examples/histories/` for the five bug demos

No runtime behavior change. Distribution bump only.

## 0.1.16 — 2026-12-15

Product README refactor:

- README → product language for AI-agent developers (catch / shrink / repro)
- MCP default surface = **5 tools** (`run`, `shrink_verify`, `verify_bundle`, `doctor`, `repro`)
- Advanced CLI moved to `docs/ADVANCED_CLI.md`; limits → `docs/LIMITS.md`
- Added `docs/CASSETTE.md`, `docs/CI.md`
- Removed `docs/deliberation/` from the public tree (backed up outside the repo)

Handlers for honesty/version/ledger/case_check remain in code; not listed in default MCP `tools/list`.

## 0.1.15 — 2026-12-15

Wave15 **DSG-G0 + torn + failpoint DSL + secret scan + controls + glossary** (DeepSeek + Qwen Max + principal):

- `history-check --model dsg-g0` — txn ww-only G0 witness; single-op → `unknown` (exit 49)
- `chronoforge controls` — positive G0 / negative / unknown must fire (exit 56 on blind)
- `disk-sim --crash-mode torn` + fsync barrier (no torn after flush)
- `failpoint-order` DSL lite (`before`/`after`/`once`/`nth`)
- `evidence-pack` blocked by heuristic secret scan (exit 55)
- `glossary` / `explain-exit` + FAQ/PURPOSE/GLOSSARY status legend
- `scripts/smoke_clean_venv.py` local wheel smoke (CI job LATER)

Not PASS. Not soak. `ready=false`. G0 lite ≠ Elle-full. torn ≠ bitflip. unknown ≠ ok.

## 0.1.14 — 2026-12-15

Wave14 **cas-register + disk-sim + egress IP pin + evidence tar + FAQ** (DeepSeek + Qwen Max + principal):

- `history-check --model cas-register` (RYW + CAS ok/fail lite); coverage table updated
- `chronoforge disk-sim` — in-process block device write/flush/`drop_pending`/reopen
- `chronoforge egress-pin` — IP-at-connect resolve/compare (+ offline `--compare-only`)
- `chronoforge evidence-pack` / `evidence-verify` — deterministic ustar of a run dir
- `docs/FAQ.md` + PURPOSE micro-nuances 11–15; doctor `--determinism` tips → FAQ
- GAPS: `elle_full_models` / `disk_durability` / `egress_ip_pin` / `unix_portable_tar` → **lite**; `beginner_faq` closed

Not PASS. Not soak. `ready=false`. Sim durability ≠ real fsync. Evidence tar ≠ binary ship. IP pin ≠ TLS pin.

## 0.1.13 — 2026-12-15

Wave13 **envelope + caps + beginner path** (DeepSeek + Qwen Max + principal):

- `envelope` v1 lite — hash + stamp on bundles / `doctor --determinism`
- Fork-lite **caps** (`--max-depth` / `--max-branches`) → exit `48` CAP_EXCEEDED
- `chronoforge quickstart` + `docs/QUICKSTART.md` for post-PyPI newcomers
- `chronoforge history-coverage` + `docs/HISTORY_COVERAGE.md` (honest Elle boundary)
- `honesty --json` → `gap_table` with open|lite|closed
- MCP tools/list contract unittest
- Docs: ENVELOPE.md, PURPOSE micro-nuances 6–10
- **MCP TDQS** — denser Use/Not descriptions, `title` + annotations on all 9 tools (`tests/test_mcp_tdqs.py`)

Not PASS. Not soak. `ready=false`. Distribution listings ≠ readiness. Glama TDQS ≠ PASS.

## 0.1.12 — 2026-12-15

Wave12 **failure_id + history-check + fork-lite** (DeepSeek + Qwen Max + principal):

- `failure_id` / `shrink_hash` on shrink reports
- CLI `history-check` (list-append + rw-register lite); exit 46
- CLI `fork` plan from choices prefix; exit 47
- Cassette save redacts secret-like keys; repro drift → `divergence_point`
- MCP `chronoforge_case_check`
- GAPS: elle/fork lite + triage/redaction closed; full Elle/multiverse LATER
- PyPI path: `.github/workflows/publish.yml` (OIDC Trusted Publisher) + `docs/PYPI.md`
- Author email → `gruver87@users.noreply.github.com` (PyPI metadata)

Not PASS. Not soak. `ready=false`. First PyPI upload is distribution only.

## 0.1.11 — 2026-12-15

Wave11 **replay_contract + pins + failpoints + nextstep** (DeepSeek + Qwen Max + principal):

- Bundles stamp `replay_contract_version=1`; verify soft-warns on legacy
- `chronoforge case pin|check` anti-regression (exit 44)
- Deterministic `failpoints` API; `explore --plan` / MCP run `dry_run` → plan_v1 (exit 45)
- CLI `next_steps` by exit code; `repro --emit-script` (+ MCP `script`)
- GAPS: `replay_contract_v1` / `case_pins` / `failpoints_buggify` closed; Elle/fork LATER

Not PASS. Not soak. `ready=false`.

## 0.1.10 — 2026-12-15

Wave10 **case_id + honesty ledger + import-blackbox** (DeepSeek + Qwen Max + principal):

- File case registry (`.chronoforge/cases/`) — `case_id` on CLI/MCP `run`/`repro`
- Honesty session JSONL ledger + MCP `chronoforge_honesty_ledger`
- CLI `import-blackbox` (offline, dry-run default, `--commit`; no MCP merge)
- Bundle `egress.mode=none` default; `emit_env` lists redacted secret-like *names*
- Doctor `blackbox_bridge.bridge_contract_version`; TROUBLESHOOTING decision table
- GAPS: `blackbox_import_cli` / `case_id_registry` / `honesty_session_ledger` closed

Not PASS. Not soak. `ready=false`.

## 0.1.9 — 2026-12-15

Wave9 **MCP chronoforge_repro + BlackBox sibling** (DeepSeek + Qwen Max + principal):

- MCP tool `chronoforge_repro` (path, emit_env, dry_run, repeat) for Cursor agent fix-loop
- Shared `repro.py` for CLI + MCP; `blackbox_ref` without path → fail-closed
- `docs/BLACKBOX_BRIDGE.md` + dual Cursor example — two MCPs, **no merge**
- GAPS: `mcp_repro_fix_loop` closed; `blackbox_import_cli` open

Not PASS. Not soak. `ready=false`.

## 0.1.8 — 2026-12-15

Wave8 **fail-closed DX contracts** (DeepSeek + Qwen Max + principal):

- Explore `budget_exhausted` → exit 42 + JSON `event`
- `cassette-validate --strict-schema` (exit 74); cassette `schema_version`
- `repro --emit-env`; MCP `chronoforge_version` + unified error `{ok,code,message,hint}`
- GAPS `since`/`fixed_in`; EXIT_CODES.md ↔ code sync test; version drift test
- Beginner 5-minute path RU/EN; PURPOSE Non-goals; timestamped init `.bak`

Not PASS. Not soak. `ready=false`.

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
