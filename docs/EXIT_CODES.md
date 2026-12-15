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
| 42 | BUDGET_EXHAUSTED | `explore` budget ended without verified bug — **not PASS** |
| 44 | PIN_VIOLATION | `case check` pin expect mismatch — **not PASS** |
| 45 | PLAN_ONLY | `explore --plan` / MCP `run` dry_run — plan printed, not executed |
| 46 | HISTORY_ANOMALY | `history-check` named anomaly or unresolved model — **not PASS** |
| 47 | FORK_INVALID | `fork --at` out of range / incompatible prefix |
| 48 | CAP_EXCEEDED | fork/multiverse caps lite exceeded |
| 49 | HISTORY_UNKNOWN | dsg/elle cannot decide (e.g. single-op for G0) — **not ok**, not PASS |
| 50 | POLICY_EGRESS | Egress blocked / IP pin drift |
| 55 | SECRET_HIT | evidence-pack secret scan hit — pack blocked |
| 56 | CONTROL_FAIL | `controls` positive did not fire — detector blind |
| 60 | USAGE_CONFIG | Bad flags (e.g. hybrid without allowlist) |
| 70 | BUNDLE_TAMPERED | `verify-bundle` mismatch |
| 71 | SHRINK_NOT_REPRODUCIBLE | `shrink --verify` failed re-exec |
| 72 | BUNDLE_SCHEMA_UNSUPPORTED | Unknown `schema` / `schema_version` |
| 73 | CASSETTE_INVALID | `cassette-validate` structure fail |
| 74 | SCHEMA_MISMATCH | `cassette-validate --strict-schema` mismatch |

`ready=false` always in JSON. Exit 0 ≠ PASS / ≠ soak.  
MCP tools also return `exit_code` + `exit_name` in the JSON payload.
