# Purpose — who ChronoForge is for

## Mission

Give Python agent stacks a **local deterministic sandbox** where a bug is  
`seed + cassette + trace_hash + invariant (+ bundle)`, replayable with one command —  
fail-closed when bytes or fingerprints diverge. `ready` stays **false**.

## For

- Developers of inbox / tool-calling / retry agents who need **reproducible** failures  
- CI that wants a **witness artifact** + stable exit codes  
- DST-minded engineers who accept simulated time/network limits  
- Beginners who want `init` / `explain` / `honesty` instead of a wall of JSON  

## Not for

- Proving the agent is “secure” or “audited”  
- Real TCP/FS/OS-scheduler fidelity (hypervisor DST peers)  
- Production monitoring / chaos-in-prod  
- Formal verification (TLA+)  
- Anything that requires a mandatory external audit to start  

## Five micro-nuances (read these)

1. **Determinism ≠ correctness** — same seed only means same schedule under the envelope.  
2. **Replay ≠ reproduce forever** — code/env drift → `DRIFT_*`; use `verify-bundle`.  
3. **Shrink ≠ mathematically minimal** — always prefer `shrink --verify`.  
4. **Honesty includes vacuity** — green with a false antecedent is empty coverage.  
5. **Faults are injections** — crash without restart/durability is **not modeled** (see honesty matrix).

## What we consciously do not claim

See the gaps table in [`PEERS.md`](PEERS.md) and machine field `gaps` from `chronoforge honesty --json`.  
Examples: no hypervisor fidelity, no disk durability model, no *nix portable tar yet, no PASS/soak badge.

## Non-goals (anti-goals)

- PASS / soak / “production-ready” badges  
- Silent cassette miss or silent schema drift  
- Hypervisor / full-OS DST cosplay  
- Mandatory external audit as a gate to use the tool  
- Live unrestricted network from MCP  

## Anti-goals

No PASS theatre. No soak claims. No silent cassette miss. No hypervisor cosplay.
