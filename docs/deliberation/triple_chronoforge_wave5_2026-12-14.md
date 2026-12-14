# Triple — ChronoForge wave5

DeepSeek + Qwen Max + principal. Theme: **MCP Cursor surface** → v0.1.5.

## Consensus MUST

1. **MCP stdio** JSON-RPC `2024-11-05`: `mcp_server.py` + `chronoforge mcp` + `--selftest`
2. Tools (prefix `chronoforge_`): `run`, `shrink_verify`, `verify_bundle`, `doctor`, `honesty` (capabilities/honesty lite)
3. Every tool payload: `ready: false`, never PASS; default net=`local` (no live egress unless explicit)
4. `server.json` + `glama.json` + `docs/GLAMA.md` + `docs/MCP.md` + README badges + Cursor snippet
5. stdio smoke tests (initialize → list → call)
6. Keep Windows A/B/C install; PEERS gaps table
7. Path hygiene: reject `..` in MCP path args

## Deferred (LATER)

resources/prompts, HTTP transport, single-flight cancel sophistication, Dockerfile.mcp optional later, PyO3 wire, explore tool.
