# Env envelope v1 lite

`chronoforge` stamps an **envelope** into bundles and doctor output:

- `PYTHONHASHSEED`, `TZ`, `LANG` / `LC_ALL`, `SOURCE_DATE_EPOCH`
- Python major/minor + implementation
- OS system + machine
- process recursion limit

`envelope_hash` ignores soft fields (`cwd`, `hostname`, `executable`, python micro).

```bash
chronoforge doctor --determinism
# → envelope + envelope_hash
```

Hard mismatch between stamped and current envelope is **observation of drift** — use exit taxonomy `ENVELOPE_VIOLATION` when guards trip. Soft drift alone is reported, not a silent PASS.

**Not claimed:** absolute cross-host determinism, hypervisor fidelity, full varied_env matrix.
