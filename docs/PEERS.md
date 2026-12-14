# Peers — what ChronoForge is / is not

| Peer | Scope | ChronoForge relation |
|------|--------|----------------------|
| Antithesis / OpenThesis | Deterministic hypervisor / VM | **Not us** — we stay in-process Python |
| TigerBeetle VOPR | Full system sim + disk/net | Inspiration for seed+bundle discipline |
| FoundationDB sim | DB simulation testing | Inspiration for determinism culture |
| Hairspring | DST + doctor + MCP + backends | Closest discipline; we are agent-stack / cassette niche |
| faultline / Moonpool / Moirae | Go/Rust/TS DST | Same family, different language surface |
| **ChronoForge** | Python agent stacks, cassettes, hybrid egress opt-in, Windows zip/exe | Local, fail-closed, `ready=false` |

We do **not** claim hypervisor fidelity, production chaos, or external audit readiness.
