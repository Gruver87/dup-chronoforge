# DUP ChronoForge

**Deterministic simulator for agent stacks** — virtual time, seeded scheduler, LLM/tool cassettes, schedule shrinking, doctor, bundles, explore.

Matching `trace_hash` means **these bytes of a run were reproduced** — never PASS, never soak, never “agent is secure,” never an external-audit badge. Machine field `ready` is always `false`.

| You are… | Start here |
|----------|------------|
| New | [`docs/BEGINNER.md`](docs/BEGINNER.md) · [RU](docs/BEGINNER.ru.md) |
| Checking claims | `chronoforge honesty` · [`docs/PURPOSE.md`](docs/PURPOSE.md) |
| Need terms | [`docs/GLOSSARY.md`](docs/GLOSSARY.md) |

```bash
pip install -e .
chronoforge honesty
chronoforge doctor --seed 42 --ci
chronoforge run --seed 42 --out runs/demo --explain
chronoforge run --seed 7 --buggy --out runs/fail --explain
chronoforge explain runs/fail/bundle.json
chronoforge shrink --seed 7 --out runs/fail.min.json
chronoforge explore --seed 1 --count 20 --buggy --out runs/hit
chronoforge lint examples/dirty_agent.py
```

PowerShell: same commands from `D:\DUP_Projects\dup-chronoforge`.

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
| `doctor` | Dual-run determinism + first divergence |
| `bundle` | Hand-off witness (`bundle.json` + fingerprint) |
| `explore` | Search derived seeds until failure |
| `explain` | Plain-language EN/RU for beginners |
| `shrink` | Minimize failing send-witness |
| `props` | Invariants |
| `boundary` | Lint against raw `time`/`random`/`uuid4`/sockets |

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
