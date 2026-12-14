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
