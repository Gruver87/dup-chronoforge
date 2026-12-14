# Purpose — who ChronoForge is for

## Mission

Give Python agent stacks a **local deterministic sandbox** where a bug is  
`seed + cassette + trace_hash + invariant (+ bundle)`, replayable with one command —  
fail-closed when bytes or fingerprints diverge. `ready` stays **false**.

## For

- Developers of inbox / tool-calling / retry agents who need **reproducible** failures  
- CI that wants a **witness artifact**, not a flaky log paste  
- DST-minded engineers who accept simulated time/network limits  
- Beginners who want `explain` / `honesty` instead of a wall of JSON  

## Not for

- Proving the agent is “secure” or “audited”  
- Real TCP/FS/OS-scheduler fidelity (use hypervisor DST peers for that)  
- Production monitoring / chaos-in-prod  
- Non-Python stacks (v0.1.x)  
- Anything that requires a mandatory external audit to even start  

## Anti-goals

No PASS theatre. No soak claims. No silent cassette miss. No hypervisor cosplay.
