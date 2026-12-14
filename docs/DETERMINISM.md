# Determinism envelope

## Rule

A ChronoForge run is only meaningful under a fixed **envelope**:

`(seed, chronoforge_version, scenario/agent fingerprint, PYTHONHASHSEED, net mode, cassette)`

Change any of these → expect `DRIFT_*`, not a silent new story.

## Hygiene

```powershell
$env:PYTHONHASHSEED = "0"
chronoforge doctor --determinism
chronoforge doctor --seed 42 --ci
```

## Runtime guard

`DeterminismGuard` installs an audit hook that records forbidden events (`os.urandom`, `random.*`, `socket.connect`).  
Static `chronoforge lint` remains the first line; the guard is the second.

## What is NOT deterministic (and why that is OK)

| Source | Status |
|--------|--------|
| Wall-clock in human logs / stderr timestamps | Not in `trace_hash` |
| OS filesystem directory order | Avoid iterating unordered dirs in SUT |
| Live hybrid egress (if enabled) | Opt-in; record to cassette or stay `local` |
| Host PYTHONHASHSEED / locale if unset | Set `PYTHONHASHSEED=0`; see `doctor --determinism` |
| Cross-machine libc / dependency drift | Fingerprint may differ → `verify-bundle` issues |

## Honesty

- Same `trace_hash` twice → observed determinism for that envelope.  
- Not PASS. Not soak. Not “agent is secure”.  
- Vacuous invariants (antecedent never true) are reported in `check.vacuity` — use `--strict` to fail them.  
- Known product gaps: `chronoforge honesty --json` → `gaps` (also [`PEERS.md`](PEERS.md)).
