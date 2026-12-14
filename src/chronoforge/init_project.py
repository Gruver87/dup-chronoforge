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


def init_dir(path: Path | str, *, force: bool = False, backup: bool = True) -> dict[str, str]:
    root = Path(path)
    root.mkdir(parents=True, exist_ok=True)
    targets = {
        "scenario.json": SCENARIO,
        "chronoforge.toml": TOML,
        "README.md": README,
    }
    written: list[str] = []
    skipped: list[str] = []
    backed_up: list[str] = []
    for name, body in targets.items():
        dest = root / name
        if dest.exists() and not force:
            skipped.append(name)
            continue
        if dest.exists() and force and backup:
            from datetime import datetime, timezone

            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            bak = dest.with_name(f"{dest.name}.{stamp}.bak")
            bak.write_text(dest.read_text(encoding="utf-8"), encoding="utf-8")
            backed_up.append(bak.name)
        dest.write_text(body, encoding="utf-8")
        written.append(name)
    (root / "runs").mkdir(exist_ok=True)
    return {
        "dir": str(root.resolve()),
        "written": ",".join(written) or "(none)",
        "skipped": ",".join(skipped) or "(none)",
        "backed_up": ",".join(backed_up) or "(none)",
        "files": "scenario.json, chronoforge.toml, README.md, runs/",
        "force": str(force).lower(),
        "ready": "false",
    }
