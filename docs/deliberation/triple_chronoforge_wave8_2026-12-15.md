# Triple — ChronoForge wave8

DeepSeek + Qwen Max + principal. Theme: **fail-closed DX contracts** → v0.1.8.

## Consensus MUST

1. Explore budget exhausted → exit `BUDGET_EXHAUSTED` (+ JSON event)
2. `cassette-validate --strict-schema` (schema_version mismatch)
3. `repro --emit-env` environment snapshot
4. MCP `chronoforge_version` + unified error `{ok,code,message,hint}`
5. `contracts.GAPS` fields `since` / `fixed_in`; exit-codes.md ↔ code sync test
6. Beginner 5-minute path; init `.bak` timestamped; version drift test

## Deferred

Full envelope tripwires, corpus fingerprint suite, egress IP-pin, PyPI publish, macOS CI.
