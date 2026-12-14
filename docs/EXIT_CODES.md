# Exit codes (v1)

| Code | Name | Meaning |
|------|------|---------|
| 0 | NO_COUNTEREXAMPLE | Budget/observation finished without verified bug — **not PASS** |
| 2 | GENERIC_FAIL | Legacy fail (lint / doctor mismatch) |
| 10 | COUNTEREXAMPLE_VERIFIED | Bug + verified re-exec (e.g. shrink --verify) |
| 11 | COUNTEREXAMPLE_UNVERIFIED | Reserved |
| 12 | QUIESCENCE_DEADLOCK | Reserved |
| 13 | LIVENESS_NO_PROGRESS | Reserved |
| 20 | VACUOUS | Antecedent never true (`--strict`) |
| 30 | ENVELOPE_VIOLATION | Determinism/env guard (`doctor --determinism --strict`) |
| 31 | REPLAY_DRIFT | Trace/fingerprint drift on replay |
| 40 | ENGINE_ERROR | Reserved |
| 50 | POLICY_EGRESS | Egress blocked |
| 60 | USAGE_CONFIG | Bad flags (e.g. hybrid without allowlist) |
| 70 | BUNDLE_TAMPERED | `verify-bundle` mismatch |
| 71 | SHRINK_NOT_REPRODUCIBLE | `shrink --verify` failed re-exec |

`ready=false` always in JSON. Exit 0 ≠ PASS / ≠ soak.
