# Wave15 status — ChronoForge 0.1.15

| Field | Value |
|-------|-------|
| version | `0.1.15` |
| deliberation | DeepSeek + Qwen Max (real APIs) + principal |
| ready | `false` |
| push | `8a1d33a` · tag `v0.1.15` · CI `49428904314` · Publish `49429024815` |

## Closing this wave

- `elle_full_models` → lite (cas + **dsg-g0**)
- `disk_durability` → lite (+ **torn** + fsync barrier)
- `failpoint_order_dsl` → lite
- `evidence_secret_scan` → lite
- `elle_controls` / `glossary_hooks` → closed
- `pypi_clean_venv_smoke` → lite (local script)

## Deferred

hypervisor, G-single/mixed, TLS/SPKI, bitflip/reorder, Glama network doctor,
asyncio scheduler, ddmin, Rust, macos CI, CI publish smoke job.
