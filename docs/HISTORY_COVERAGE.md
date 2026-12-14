# History model coverage (Elle-inspired, honest)

| Model | Status |
|-------|--------|
| list-append | implemented_lite |
| rw-register | implemented_lite |
| cas-register | absent |
| dsg-ww-wr-rw | absent |
| realtime-edges | absent |
| predicate-range | absent |

```bash
chronoforge history-coverage
chronoforge history-check path/to/history.json --model list-append
```

**Not claimed:** Jepsen/Elle equivalence, serializability, isolation-level verdicts, PASS.
