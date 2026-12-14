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

## Honesty

- Same `trace_hash` twice → observed determinism for that envelope.  
- Not PASS. Not soak. Not “agent is secure”.  
- Vacuous invariants (antecedent never true) are reported in `check.vacuity` — use `--strict` to fail them.
