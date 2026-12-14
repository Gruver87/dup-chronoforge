# DUP ChronoForge

**Deterministic simulator for agent stacks** — virtual time, seeded scheduler, LLM/tool cassettes, schedule shrinking.

Green / matching `trace_hash` means **these bytes of a run were reproduced** — never PASS, never soak, never “agent is secure,” never an external-audit badge.

```bash
pip install -e .
chronoforge run --seed 42 --out runs/demo
chronoforge run --seed 7 --buggy --out runs/fail
chronoforge shrink --seed 7 --out runs/fail.min.json
chronoforge lint examples/dirty_agent.py
```

## Why this exists

Agent fleets fail in ways that wall-clock logs cannot replay. ChronoForge gives you:

| Module | Role |
|--------|------|
| `vtime` | Virtual clock + deterministic timers (no wall-clock) |
| `sched` | Seeded cooperative scheduler + decision journal |
| `cassette` | Record / replay / strict boundaries for LLM & tools |
| `trace` | Canonical event log + stable `trace_hash` |
| `faults` | Chaos as **seeded decisions** (timeout/dupe/drop/reorder) |
| `shrink` | Delta-debug minimization of failing witnesses |
| `props` | Invariants (`no_double_send`, orphans, budget) |
| `boundary` | Lint against raw `time` / `random` / `uuid4` / sockets |

Inspired by the *discipline* of deterministic simulation (Antithesis-class), scoped to **local agent stacks** you own. No cloud required. No mandatory external audit to launch.

## Not in this repo

- Not a media/cinema engine (`dup-presenter`, `dup-content-engine`)
- Not a seal / hole-map honesty product (`dup-blackbox`, `dup-proofpack`)
- Not a trading/radar bot
- Not an L1 / chain that waits on external audit

## Quick checks

```bash
python -m unittest discover -s tests -q
chronoforge run --scenario scenarios/agent_retry.json --out runs/retry
chronoforge run --scenario scenarios/agent_double_send.json --out runs/mutant
```

## Honesty

- `ready` is always `false` in machine output.
- Cassettes and traces are **observed artifacts**, not certifications.
- Deliberation that selected this flagship: `docs/deliberation/` (DeepSeek + Qwen Max + principal vote).

## License

MIT — DUP Labs / Gruver87
