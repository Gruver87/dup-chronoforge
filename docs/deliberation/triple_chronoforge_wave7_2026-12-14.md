# Triple — ChronoForge wave7

DeepSeek + Qwen Max + principal. Theme: **honesty gates + repro** → v0.1.7.

Date note: deliberation files stamped 2026-12-15; commit day may differ.

## Consensus MUST (scoped)

1. `contracts.GAPS` + MCP honesty returns gaps/exit_codes; MCP tools carry `exit_code`/`exit_name`
2. Bundle `schema_version` + fail-closed unknown schema (`BUNDLE_SCHEMA_UNSUPPORTED`)
3. Shrink `--verify` surfaces vacuity; vacuous → exit `VACUOUS`
4. `cassette validate` (structure); `chronoforge repro` one-command from bundle
5. Explore `--budget-steps` (alias of count) recorded in report
6. `init --force` writes `.bak`; docs: DETERMINISM “not deterministic”, BEGINNER ready=false, PURPOSE↔PEERS
7. CI: drop blocking macos (queue hangs workflow) — ubuntu+windows gate; honesty says so; `timeout-minutes`

## Deferred

Full replay-contract object, egress v2 IP-at-connect, canary suite matrix, wheel-only CI, PyPI publish, *nix portable, Rust wire.
