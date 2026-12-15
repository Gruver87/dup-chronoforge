# History model coverage (Elle-inspired, honest)

| Model | Status | Notes |
|-------|--------|-------|
| list-append | implemented_lite | |
| rw-register | implemented_lite | |
| cas-register | implemented_lite | since 0.1.14 |
| dsg-g0 | implemented_lite | ww-only G0 + txn; since 0.1.15 |
| dsg-ww-wr-rw | absent | full DSG LATER |
| G1a / G1b / G-single | absent | |
| realtime-edges | absent | |
| predicate-range | absent | |

```bash
chronoforge history-coverage
chronoforge history-check path/to/history.json --model dsg-g0
chronoforge controls   # prove G0 detector fires
```

**Legend:** `implemented_lite` = subset checked; `absent` = not in code.  
**unknown ≠ ok** — single-op histories cannot decide G0.  
**Not claimed:** Jepsen/Elle equivalence, serializability, PASS.
