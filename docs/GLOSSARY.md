# Glossary — ChronoForge

| Term | Meaning |
|------|---------|
| **seed** | Integer/string that fully determines all “random” choices in a run |
| **SeedTree** | Derives child seeds from labels (`explore/3`, `fault/timeout/…`) |
| **virtual time** | Simulated clock; wall-clock is never used for ordering |
| **cassette** | Recorded LLM/tool boundary answers for offline replay |
| **trace / trace_hash** | Canonical event journal + SHA-256 of its bytes |
| **invariant** | Property checked on a trace (`no_double_send`, orphans, budget) |
| **witness** | Minimal evidence that an invariant failed |
| **bundle** | Hand-off artifact: seed + hash + check + fingerprint (`bundle.json`) |
| **doctor** | Dual-run check: same seed must yield same `trace_hash` |
| **explore** | Search many derived seeds until a failure appears |
| **shrink** | Minimize a failing witness (send-list ddmin in v0.1.1) |
| **SimNetwork** | In-process mailbox + partition — not real sockets |
| **fail-closed** | On mismatch/miss → error exit, never silent “ok” |
| **ready: false** | Machine output never claims production readiness |
| **PASS / soak** | Forbidden claims in ChronoForge reports |
| **vacuity** | Invariant checked while antecedent never true — empty coverage |
| **drift** | Envelope mismatch on replay (`DRIFT_CODE/ENV/VERSION/TRACE/…`) |
| **envelope** | seed + version + fingerprint + hashseed + net/cassette |
| **verify (shrink)** | Re-exec mutant; failure signature must still hold |
| **lite / absent / open / closed** | Gap statuses — see `chronoforge glossary` (lite ≠ pass) |
| **ok / unknown / anomaly** | Verdicts — unknown never collapses to ok |
| **G0** | Dirty-write cycle on ww-only graph (multi-op txn) |
| **DSG** | Dependency Serialization Graph — we ship G0 ww lite only |
| **torn** | Sector-prefix partial write before fsync in disk-sim |
| **controls** | Fixtures that must fire detectors (`chronoforge controls`) |
| **evidence-pack** | Deterministic run-dir tar + secret scan — not binary ship |

```bash
chronoforge glossary
chronoforge glossary g0
chronoforge explain-exit 49
```

RU: «зелёный» doctor = два прогона совпали. Это **не** PASS и **не** soak.
