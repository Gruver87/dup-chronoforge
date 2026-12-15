# Quickstart — 5 minutes (beginner)

Install (pick one):

```bash
pip install dup-chronoforge
# or from a checkout:
pip install -e .
```

Set a stable hash seed (recommended):

```bash
# bash
export PYTHONHASHSEED=0
# PowerShell
$env:PYTHONHASHSEED=0
```

Run the offline demo:

```bash
chronoforge quickstart --out ./cf_quickstart
chronoforge doctor --determinism
chronoforge honesty --json
chronoforge history-coverage
```

You should see `ready: false` everywhere. That is the contract — not a bug.

| Next | Command |
|------|---------|
| Reproduce a run | `chronoforge repro ./cf_quickstart` |
| Shrink a buggy seed | `chronoforge shrink --seed 7 --by send --verify` |
| MCP self-test | `chronoforge mcp --selftest` |

## Who this is for / not for

See [`PURPOSE.md`](PURPOSE.md) and [`FAQ.md`](FAQ.md). Short version: local Python agent DST — not Antithesis, not Elle-full, not PASS.

## Glama / Serverdex / PyPI

Listings and `pip install` are **distribution**. They never upgrade `ready` to true.
