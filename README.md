# DUP ChronoForge

[![DUP ChronoForge MCP server – card on Glama](https://glama.ai/mcp/servers/Gruver87/dup-chronoforge/badges/card.svg)](https://glama.ai/mcp/servers/Gruver87/dup-chronoforge)
[![DUP ChronoForge MCP server – quality and maintenance score on Glama](https://glama.ai/mcp/servers/Gruver87/dup-chronoforge/badges/score.svg)](https://glama.ai/mcp/servers/Gruver87/dup-chronoforge)
[![PyPI](https://img.shields.io/pypi/v/dup-chronoforge.svg)](https://pypi.org/project/dup-chronoforge/)
[![DUP ChronoForge — listed on Serverdex](https://serverdex.io/brand/badge.svg)](https://serverdex.io/server/io-github-gruver87-dup-chronoforge?utm_source=badge)

**Deterministic simulator for agent stacks** — virtual time, seeded scheduler, LLM/tool cassettes, schedule shrinking, doctor, bundles, explore, MCP.

Matching `trace_hash` means **these bytes of a run were reproduced** — never PASS, never soak, never “agent is secure,” never an external-audit badge. Machine field `ready` is always `false`.

| You are… | Start here |
|----------|------------|
| New (5 min) | [`docs/QUICKSTART.md`](docs/QUICKSTART.md) → `chronoforge quickstart` |
| New (full) | [`docs/BEGINNER.md`](docs/BEGINNER.md) · [RU](docs/BEGINNER.ru.md) |
| Install (Linux / macOS / Windows) | [`docs/INSTALL.md`](docs/INSTALL.md) |
| MCP (Cursor / Glama) | [`docs/MCP.md`](docs/MCP.md) · [`docs/GLAMA.md`](docs/GLAMA.md) |
| Peers / gaps | [`docs/PEERS.md`](docs/PEERS.md) · `chronoforge honesty --json` → `gap_table` |
| Envelope / history coverage | [`docs/ENVELOPE.md`](docs/ENVELOPE.md) · [`docs/HISTORY_COVERAGE.md`](docs/HISTORY_COVERAGE.md) |
| FAQ (newbie + specialist) | [`docs/FAQ.md`](docs/FAQ.md) |
| Glossary / exit explain | `chronoforge glossary` · `chronoforge explain-exit 49` · [`docs/GLOSSARY.md`](docs/GLOSSARY.md) |
| Detector controls | `chronoforge controls` (G0 must fire) |
| Checking claims | `chronoforge honesty` · [`docs/PURPOSE.md`](docs/PURPOSE.md) |

### 5 minutes after `pip install`

```bash
pip install dup-chronoforge
$env:PYTHONHASHSEED=0   # bash: export PYTHONHASHSEED=0
chronoforge quickstart --out ./cf_quickstart
chronoforge doctor --determinism
chronoforge honesty --json
```

`ready` stays **false**. That is intentional.

### Install (pick one)

| Path | Who |
|------|-----|
| **C** `pip install -e .` / uvx | Linux · macOS · Windows (primary) |
| **D** `./install.sh` | Linux / macOS one-shot → `./chronoforge.sh` |
| **A** `install.bat` | Windows + Python |
| **B** `scripts\build_exe.ps1` + `build_zip.ps1` | Windows portable exe/zip |

Evidence tar of a **run dir** = `chronoforge evidence-pack` (lite). *nix portable **binary** tar.gz = **LATER**. Details: [`docs/INSTALL.md`](docs/INSTALL.md) · [`docs/FAQ.md`](docs/FAQ.md).

```bash
pip install -e .
export PYTHONHASHSEED=0   # PowerShell: $env:PYTHONHASHSEED=0
# Linux/mac: ./install.sh
chronoforge init --dir ./my-sim
chronoforge honesty
chronoforge doctor --determinism
chronoforge doctor --seed 42 --ci
chronoforge run --seed 7 --buggy --out runs/fail --explain --format json
chronoforge shrink --seed 7 --by send --verify --out runs/fail.min.json
chronoforge verify-bundle runs/fail/bundle.json
chronoforge repro runs/fail
chronoforge console --out docs/honesty.html
# hybrid egress (opt-in): --net hybrid --egress-allow=api.example.com --egress-cassette=c.json
```

Rust accel: experimental crate only (`crates/chronoforge_core`) — **not** on the default path.

## MCP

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

Tools: `run`, `shrink_verify`, `verify_bundle`, `doctor`, `honesty`, `honesty_ledger`, `version`, **`repro`** (fix-loop + `case_id` + emit_script).  
CLI also: `controls`, `glossary`, `explain-exit`, `history-check` (cas-register / **dsg-g0**), `disk-sim` (torn), `failpoint-order`, `egress-pin`, `evidence-pack`/`evidence-verify`.  
Stuck? [`docs/FAQ.md`](docs/FAQ.md) · [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md).  
Self-test: `chronoforge mcp --selftest`. Details: [`docs/MCP.md`](docs/MCP.md).  
BlackBox sibling (separate MCP): [`docs/BLACKBOX_BRIDGE.md`](docs/BLACKBOX_BRIDGE.md). Badges ≠ PASS.

## What it models (honesty)

| Layer | Modeled | Not modeled |
|-------|---------|-------------|
| Time | VirtualClock | wall-clock / NTP |
| Scheduling | Seeded cooperative tasks | OS threads / processes |
| LLM/tools | Cassettes (record/replay/strict) | live provider drift unless recorded |
| Network | Sim mailbox + partition | real TCP/UDP/TLS |
| Disk | — | fsync / corruption |
| Hypervisor | — | Antithesis-class VMs |

Full matrix: `chronoforge honesty --json`

## Modules

| Module | Role |
|--------|------|
| `vtime` | Virtual clock + `peek_next` / jump-to-timer |
| `sched` | Seeded cooperative scheduler + decision journal |
| `cassette` | Record / replay / strict boundaries |
| `trace` | Canonical event log + `trace_hash` |
| `faults` | Seeded timeout/dupe/drop/reorder/**crash** |
| `network` | SimNetwork mailbox + partition |
| `egress` | Hybrid local/replay/hybrid + SSRF + offline guard |
| `choices` | ChoiceLog + shrink `--by choice` |
| `accel` | Optional Rust skeleton; Python is reference |
| `doctor` | Dual-run determinism + first divergence |
| `bundle` | Hand-off witness (`bundle.json` + fingerprint) |
| `explore` | Search derived seeds until failure |
| `explain` | Plain-language EN/RU for beginners |
| `shrink` | Minimize failing send/choice witness |
| `props` | Safety + liveness invariants |
| `boundary` | Lint against raw `time`/`random`/`uuid4`/sockets |
| `mcp_server` | Cursor/Glama stdio tools (run / shrink_verify / verify_bundle) |

## Peers (discipline, not clones)

Hairspring · faultline · Moonpool · Moirae · TigerBeetle VOPR · FoundationDB sim · OpenThesis/Antithesis.  
ChronoForge is the **Python agent-stack** niche: local, cassette-first, fail-closed, no mandatory audit.

## Not in this repo

Media engines, seal/hole-map products, trading bots, L1 chains.

## Checks

```bash
python -m unittest discover -s tests -q
```

Deliberation (DeepSeek + Qwen Max): `docs/deliberation/`.

## License

MIT — DUP Labs / Gruver87
