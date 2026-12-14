# Peers — what ChronoForge is / is not

| Peer | Scope | ChronoForge relation |
|------|--------|----------------------|
| Antithesis / OpenThesis | Deterministic hypervisor / VM | **Not us** — we stay in-process Python |
| TigerBeetle VOPR | Full system sim + disk/net | Inspiration for seed+bundle discipline |
| FoundationDB sim | DB simulation testing | Inspiration for determinism culture |
| Hairspring | DST + doctor + MCP + backends | Closest discipline; we are agent-stack / cassette niche |
| faultline / Moonpool / Moirae | Go/Rust/TS DST | Same family, different language surface |
| **ChronoForge** | Python agent stacks, cassettes, hybrid egress opt-in, Win exe/zip + Unix install.sh, MCP | Local, fail-closed, `ready=false` |

## Honest gaps (vs peers)

| Gap | Peer has | ChronoForge 0.1.5 |
|-----|----------|-------------------|
| Hypervisor / full-system sim | Antithesis, VOPR | **No** — in-process only |
| Disk / fsync faults | VOPR, faultline | **Not modeled** (honesty row) |
| Multi-language SUT | Moonpool / Moirae | Python reference (+ Rust skeleton unwired) |
| MCP agent surface | Hairspring, faultline, Roomba | **Yes** — `chronoforge mcp` (run / shrink_verify / verify_bundle / doctor / honesty) |
| Cross-OS install | ProofPack pip/uvx | **Yes** — pip/uvx + `install.sh` + Win bat/exe; *nix portable tar **LATER** |
| Session flight recorder | **dup-blackbox** | Sibling MCP only — [`BLACKBOX_BRIDGE.md`](BLACKBOX_BRIDGE.md), **no tool merge** |
| Live egress chaos | faultline network toxic | Opt-in hybrid in CLI only; **MCP forbids live egress** |
| External audit / soak badge | — | **Never claimed** (`ready=false`) |

We do **not** claim hypervisor fidelity, production chaos, or external audit readiness.
