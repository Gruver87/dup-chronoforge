# PyPI distribution (not a trust badge)

`pip install dup-chronoforge` is **how you get the bytes**.  
Matching `trace_hash` / green CI / Glama card ≠ PASS ≠ soak ≠ readiness.

## One-time Trusted Publisher (operator)

On https://pypi.org → Publishing → Trusted Publisher:

| Field | Value |
|-------|--------|
| PyPI Project Name | `dup-chronoforge` |
| Owner | `Gruver87` |
| Repository | `dup-chronoforge` |
| Workflow name | `publish.yml` |
| Environment | leave empty |

Do **not** put long-lived `PYPI_API_TOKEN` in repo secrets for normal releases.

## Release path

1. CI green on `main`
2. `git tag vX.Y.Z` + `git push origin vX.Y.Z`
3. Workflow [`.github/workflows/publish.yml`](../.github/workflows/publish.yml) builds + OIDC upload

## Install

```bash
pip install dup-chronoforge
uvx --from dup-chronoforge chronoforge honesty
```
