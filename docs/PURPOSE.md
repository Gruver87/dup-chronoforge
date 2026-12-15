# Purpose — who ChronoForge is for

## Mission

Give Python agent stacks a **local deterministic sandbox** where a bug is  
`seed + cassette + trace_hash + invariant (+ bundle)`, replayable with one command —  
fail-closed when bytes or fingerprints diverge. `ready` stays **false**.

## For

- Developers of inbox / tool-calling / retry agents who need **reproducible** failures  
- CI that wants a **witness artifact** + stable exit codes  
- DST-minded engineers who accept simulated time/network limits  
- Beginners who want `init` / `explain` / `honesty` / `FAQ` instead of a wall of JSON  

## Not for

- Proving the agent is “secure” or “audited”  
- Real TCP/FS/OS-scheduler fidelity (hypervisor DST peers)  
- Production monitoring / chaos-in-prod  
- Formal verification (TLA+)  
- Anything that requires a mandatory external audit to start  

## Micro-nuances (read these)

1. **Determinism ≠ correctness** — same seed only means same schedule under the envelope.  
2. **Replay ≠ reproduce forever** — code/env drift → `DRIFT_*`; use `verify-bundle` + envelope hash.  
3. **Shrink ≠ mathematically minimal** — always prefer `shrink --verify`.  
4. **Honesty includes vacuity** — green with a false antecedent is empty coverage.  
5. **Faults are injections** — crash without restart/durability was unmodeled; **disk-sim lite** covers write/flush/`drop_pending`/reopen only (not real fsync).  
6. **`ready=false` is the contract** — not a failed install; PyPI/Glama/Serverdex never flip it.  
7. **Envelope bounds claims** — `envelope_hash` matches hard knobs only; cwd/hostname are soft.  
8. **Fork caps lite** — `max_depth` / `max_branches` stop OOM theatre; not full multiverse.  
9. **History coverage is a table** — list-append + rw-register + **cas-register** lite; not Elle/DSG equivalence.  
10. **macOS** — usable via pip; CI gate is ubuntu+windows (queue honesty), not “unsupported”.  
11. **Egress allowlist ≠ sandbox** — hybrid + IP-at-connect pin lite observe policy; not TLS pin / not netns.  
12. **Evidence tar ≠ binary ship** — deterministic ustar of a run dir; *nix portable binary tar still LATER.  
13. **TDQS / badges ≠ readiness** — Glama packaging score never upgrades `ready`.  
14. **case_id** — treat as version-sensitive discipline (seed + scenario + ChronoForge); re-pin after upgrades.  
15. **FAQ is first-class** — [`FAQ.md`](FAQ.md) for specialist + newcomer; doctor tips point there.  
16. **`ok` ≠ correct** — no witness in checked class/budget; not full coverage.  
17. **`unknown` is first-class** — never collapse into `ok` (exit 49).  
18. **G0 needs multi-op txn** — single-op histories → unknown, not green.  
19. **torn-lite = sector prefix only** — fsync barrier forbids torn after flush; not bitflip/reorder.  
20. **IP-pin ≠ peer identity** — resolved IP compare only; not TLS/SPKI.  
21. **controls prove detectors fire** — failed positive control → blind checker (exit 56).  
22. **secret scan blocks pack** — heuristic; not full DLP (exit 55).  
23. **failpoint order DSL ≠ explore** — before/after/once/nth only; POR absent.  
24. **`ready` is a constant false** — no ENV/flag flips it in 0.1.x.

## What we consciously do not claim

See the gaps table in [`PEERS.md`](PEERS.md) and machine field `gaps` / `gap_table` from `chronoforge honesty --json`.  
Examples: no hypervisor fidelity, disk durability only as **sim lite**, evidence tar ≠ binary portable ship, no PASS/soak badge.

## Non-goals (anti-goals)

- PASS / soak / “production-ready” badges  
- Silent cassette miss or silent schema drift  
- Hypervisor / full-OS DST cosplay  
- Mandatory external audit as a gate to use the tool  
- Live unrestricted network from MCP  

## Anti-goals

No PASS theatre. No soak claims. No silent cassette miss. No hypervisor cosplay.
