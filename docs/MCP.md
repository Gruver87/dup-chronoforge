# ChronoForge MCP

`ready=false`. Matching `trace_hash` ≠ PASS / ≠ soak.

## Cursor / Claude Desktop

### Linux / macOS (after `./install.sh`)

`install.sh` prints an absolute-path snippet. Typical shape:

```json
{
  "mcpServers": {
    "chronoforge": {
      "command": "/ABS/PATH/dup-chronoforge/.venv/bin/chronoforge",
      "args": ["mcp"]
    }
  }
}
```

GUI apps often **do not** inherit shell `PATH` — prefer the absolute `.venv/bin/chronoforge`.

### Any OS (chronoforge on PATH)

```json
{
  "mcpServers": {
    "chronoforge": {
      "command": "chronoforge",
      "args": ["mcp"]
    }
  }
}
```

### Windows (checkout without global install)

```json
{
  "mcpServers": {
    "chronoforge": {
      "command": "python",
      "args": ["scripts/mcp_server.py"],
      "cwd": "D:/DUP_Projects/dup-chronoforge"
    }
  }
}
```

Example file: [`examples/cursor-mcp.json`](../examples/cursor-mcp.json).

## Tools

| Tool | Maps to | Notes |
|------|---------|--------|
| `chronoforge_run` | `run` | default `net=local`; no hybrid/live via MCP |
| `chronoforge_shrink_verify` | `shrink --verify` | `verified` ≠ PASS |
| `chronoforge_verify_bundle` | `verify-bundle` | fingerprint/schema only |
| `chronoforge_doctor` | `doctor` | dual-run / env snapshot (+ platform) |
| `chronoforge_honesty` | `honesty` | capabilities matrix |
| `chronoforge_version` | `version` | package + schema versions |
| `chronoforge_repro` | `repro` | **agent fix-loop** — recheck bundle after code edit (`case_id` optional) |
| `chronoforge_honesty_ledger` | (sessions JSONL) | read honesty observation journal |

Errors use `{ok:false, code, message, hint}` (+ `exit_code` / `exit_name`).

## Cursor fix-loop

1. `chronoforge_run` `{ "seed":"7", "buggy":true, "out":"runs/bug" }`  
2. Edit the agent / SUT  
3. `chronoforge_repro` `{ "path":"runs/bug", "emit_env":true, "repeat":2 }`  
4. If `same_trace_hash` is still `true` and `check.ok` is `false` — bug still there  

`dry_run:true` returns the plan (seed / expected hash) without executing.

**BlackBox:** separate MCP — [`BLACKBOX_BRIDGE.md`](BLACKBOX_BRIDGE.md). Never merge tool lists.

## Self-test (no Cursor)

```bash
chronoforge mcp --selftest
# or: python scripts/mcp_server.py --selftest
```

## Boundaries

- No file delete tools.
- Paths with `..` rejected.
- Live egress / hybrid **not** exposed on MCP in 0.1.x.
- Every tool JSON includes `ready: false`.
