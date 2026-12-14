# ChronoForge MCP

`ready=false`. Matching `trace_hash` ≠ PASS / ≠ soak.

## Cursor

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

Checkout without install:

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

## Tools

| Tool | Maps to | Notes |
|------|---------|--------|
| `chronoforge_run` | `run` | default `net=local`; no hybrid/live via MCP |
| `chronoforge_shrink_verify` | `shrink --verify` | `verified` ≠ PASS |
| `chronoforge_verify_bundle` | `verify-bundle` | fingerprint/schema only |
| `chronoforge_doctor` | `doctor` | dual-run / env snapshot |
| `chronoforge_honesty` | `honesty` | capabilities matrix |

## Self-test (no Cursor)

```bash
chronoforge mcp --selftest
# or: python scripts/mcp_server.py --selftest
```

## Boundaries

- No file delete tools.
- Paths with `..` rejected.
- Live egress / hybrid **not** exposed on MCP in 0.1.5.
- Every tool JSON includes `ready: false`.
