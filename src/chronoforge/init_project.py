"""chronoforge init — scaffold for newcomers."""

from __future__ import annotations

from pathlib import Path

SCENARIO = '''{
  "schema": "dup.chronoforge.scenario/1",
  "name": "starter",
  "seed": 42,
  "max_steps": 500,
  "buggy_double_send": false,
  "chaos": {},
  "honesty": "Starter scenario — not PASS."
}
'''

TOML = '''# chronoforge.toml — local defaults (not a certificate)
seed = 42
net = "local"
invariant = "no_double_send"
# Set for stable dict order across processes:
# PYTHONHASHSEED=0
'''

README = '''# ChronoForge starter

```bash
pip install -e ../   # or: pip install dup-chronoforge
export PYTHONHASHSEED=0
chronoforge doctor --determinism
chronoforge run --scenario scenario.json --out runs/starter --explain
chronoforge honesty --lang en
```

Read: https://github.com/Gruver87/dup-chronoforge/blob/main/docs/BEGINNER.md

ready=false. Matching trace_hash ≠ PASS.
'''


def init_dir(path: Path | str) -> dict[str, str]:
    root = Path(path)
    root.mkdir(parents=True, exist_ok=True)
    (root / "scenario.json").write_text(SCENARIO, encoding="utf-8")
    (root / "chronoforge.toml").write_text(TOML, encoding="utf-8")
    (root / "README.md").write_text(README, encoding="utf-8")
    (root / "runs").mkdir(exist_ok=True)
    return {
        "dir": str(root.resolve()),
        "files": "scenario.json, chronoforge.toml, README.md, runs/",
        "ready": "false",
    }
