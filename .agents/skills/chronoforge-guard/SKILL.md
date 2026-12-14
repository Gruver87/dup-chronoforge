---
name: chronoforge-guard
description: >-
  DUP ChronoForge honesty + fix-loop protocol for agent logic, MCP tools, and
  bug fixes. Use when editing sim/agent code, calling chronoforge_* MCP tools,
  shrinking failures, or bridging from dup-blackbox. ready=false always.
license: MIT
compatibility: Local; sibling of dup-blackbox (no MCP tool merge).
metadata:
  author: dup-labs
  version: "0.1.12"
  product: dup-chronoforge
---

# ChronoForge guard (DUP Labs)

## When to Use

- Editing agent / DST / MCP logic in `dup-chronoforge`
- Fixing a bug found by `run` / `shrink` / `explore`
- Replaying a saved bundle or `case_id` after a code change
- Linking a `dup-blackbox` recording into ChronoForge (sibling bridge only)

## Required protocol

### a) Before finishing a fix

1. Call MCP **`chronoforge_doctor`** (or CLI `chronoforge doctor --determinism`) and confirm `ready=false`.
2. If a failing bundle / `out` / **`case_id`** exists, call **`chronoforge_repro`**
   (`path` or `case_id`; optional `emit_env`, `repeat`, `emit_script`).
3. Read `same_trace_hash` / `check` — **not** a PASS badge.  
   `same_trace_hash=true` after an alleged fix usually means the bug **still** reproduces.

### b) New failure → shrink + verify

1. MCP **`chronoforge_shrink_verify`** (or CLI `chronoforge shrink --verify`).
2. MCP **`chronoforge_verify_bundle`** on the run dir / `bundle.json`.
3. Optionally pin: `chronoforge case pin <case_id> --expect fail` then `case check`.

### c) BlackBox sibling bridge (no merge)

- ChronoForge MCP must **not** expose `blackbox_*` tools; BlackBox must **not** embed ChronoForge tools.
- With a local BlackBox artifact:  
  `chronoforge import-blackbox --artifact PATH [--ref ID]` (dry-run) → `--commit` only when intentional.
- `blackbox_ref` alone without `path`/`case_id` → `blackbox_ref_unresolved` (fail-closed).  
  See `docs/BLACKBOX_BRIDGE.md`.

### d) Honesty contract (non-negotiable)

- Machine field **`ready` is always `false`**.
- Never write **PASS**, soak, «агент безопасен», «production-ready», or audit claims from `trace_hash` / green CI / matching hashes.
- Matching `trace_hash` means **these bytes of a run were reproduced** under this envelope — observation only.
- Prefer `next_steps` in JSON and `docs/TROUBLESHOOTING.md` over invented success language.

## Quick commands

```powershell
$env:PYTHONHASHSEED=0
chronoforge mcp --selftest
chronoforge doctor --determinism
chronoforge run --seed 7 --buggy --out runs/fail
chronoforge shrink --seed 7 --by send --verify
chronoforge repro runs/fail --emit-env --emit-script
chronoforge case pin <case_id> --expect fail
chronoforge import-blackbox --artifact path\to\recording.jsonl
```

## Refuse

- Merging BlackBox tools into ChronoForge MCP (or the reverse)
- Claiming PASS / soak / audited from ChronoForge output
- Hand-editing `bundle.json` to force green
- Inventing hypervisor / disk-fault coverage that GAPS still mark open

## See also

- `docs/BEGINNER.md` · `docs/MCP.md` · `docs/BLACKBOX_BRIDGE.md` · `docs/TROUBLESHOOTING.md`
- MCP config: `.cursor/mcp.json` (server `chronoforge`, sibling `blackbox`)
