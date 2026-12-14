# Exit codes

| Code | Meaning |
|------|---------|
| 0 | Command succeeded / doctor matched / no failure found (observation only) |
| 2 | Generic failure: invariant violated, doctor divergence, lint findings, policy misconfig |
| 20 | Reserved: egress denied (raised as `EgressDenied`; CLI maps to 2 today) |
| 21 | Reserved: cassette miss |
| 30 | Reserved: determinism violation |
| 40 | Reserved: fingerprint / schema mismatch |

`ready` is always `false` in JSON reports. Exit 0 ≠ PASS / ≠ soak.
