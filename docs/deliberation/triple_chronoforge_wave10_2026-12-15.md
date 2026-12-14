# Triple — ChronoForge wave10

DeepSeek + Qwen Max + principal. Theme: **case_id + ledger + blackbox import CLI** → v0.1.10.

## Consensus MUST (scoped)

1. File case registry (`.chronoforge/cases/`) + `case_id` on run/repro
2. Honesty session JSONL ledger + MCP `chronoforge_honesty_ledger` (read-only)
3. `import-blackbox` CLI (offline, dry-run default, fail-closed)
4. Bundle `egress.mode=none` default; `emit_env` lists redacted secret-like *names*
5. `bridge_contract_version` in BLACKBOX_BRIDGE + doctor field
6. TROUBLESHOOTING decision table; CI invariant no `blackbox_*` tools in ChronoForge MCP

## Deferred

Full hash-chain ledger, varied_env envelope, egress IP-pin, corpus shrink certificate, PyPI publish.
