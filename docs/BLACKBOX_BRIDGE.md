# ChronoForge ↔ DUP BlackBox (sibling bridge)

`ready=false`. Matching `trace_hash` ≠ PASS / ≠ soak.

## Rule: two MCPs, no merge

| Product | Role |
|---------|------|
| **ChronoForge** | Deterministic agent-stack sim — `run` / `shrink_verify` / **`repro`** |
| **BlackBox** [`dup-blackbox`](https://github.com/Gruver87/dup-blackbox) | Local flight recorder for multi-MCP sessions |

ChronoForge **never** calls BlackBox tools. BlackBox **never** embeds ChronoForge tools.  
Cursor loads **both** servers if you want recording + DST — separate processes, separate lists.

## Cursor (dual)

```json
{
  "mcpServers": {
    "chronoforge": {
      "command": "chronoforge",
      "args": ["mcp"]
    },
    "blackbox": {
      "command": "uvx",
      "args": ["--from", "dup-blackbox", "dup-blackbox-mcp"]
    }
  }
}
```

Also: [`examples/cursor-mcp.dup-labs.example.json`](../examples/cursor-mcp.dup-labs.example.json).

## Agent fix-loop (ChronoForge only)

1. `chronoforge_run` with `buggy=true` → save `out` / bundle  
2. Edit agent code  
3. `chronoforge_repro` with `path=<that out>` (+ optional `emit_env`, `repeat`)  
4. Read `same_trace_hash` / `check` — **not** a PASS badge  

If you pass `blackbox_ref` without `path`, ChronoForge returns `blackbox_ref_unresolved` (fail-closed). Resolve the recording to a ChronoForge bundle yourself.

## Bridge version

`bridge_contract_version: 1` (`cf-bb/1`) — opaque ref hygiene + offline CLI import.

```text
chronoforge import-blackbox --artifact PATH [--ref ID] [--out DIR]   # dry-run
chronoforge import-blackbox --artifact PATH --commit                 # write provenance
```

ChronoForge still **does not** call BlackBox tools. Import copies local JSON/JSONL provenance only — not a cassette conversion, not PASS.
