# Glama MCP listing

ChronoForge exposes an MCP stdio server (`chronoforge mcp`) for agents.

## Repo files Glama expects

| File | Role |
|------|------|
| [`glama.json`](../glama.json) | Maintainers (`Gruver87`) |
| [`server.json`](../server.json) | MCP registry metadata |
| `LICENSE` (MIT) | Recognized license |
| README | MCP tools + Cursor snippet |

## Submit / claim (operator)

1. Sign in at https://glama.ai with GitHub (`Gruver87`).
2. https://glama.ai/mcp/servers → **Add MCP Server**
3. Repo: `https://github.com/Gruver87/dup-chronoforge`
4. Display name: `DUP ChronoForge`
5. Short description: `Deterministic agent-stack simulator MCP — run, shrink --verify, verify-bundle. ready=false. Not PASS.`
6. After index: **Claim ownership** (personal repo + `glama.json`).

Expected listing URL once indexed:

https://glama.ai/mcp/servers/Gruver87/dup-chronoforge

## Local smoke

```powershell
cd D:\DUP_Projects\dup-chronoforge
pip install -e .
chronoforge mcp --selftest
```

## Honesty

Glama score / badges ≠ PASS ≠ soak. Do not claim a Glama grade until a fresh scan is on the listing.
