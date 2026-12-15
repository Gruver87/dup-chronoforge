#!/usr/bin/env python3
"""Local clean-venv smoke — install wheel, import, doctor, controls.

Not CI publish gate. ready=false. scope=wheel_smoke_only.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    dist = ROOT / "dist"
    wheels = sorted(dist.glob("dup_chronoforge-*.whl")) + sorted(dist.glob("dup_chronoforge-*.whl"))
    # also accept hyphen name
    wheels = sorted(set(dist.glob("dup*chronoforge*.whl")))
    if not wheels:
        # build wheel first
        subprocess.check_call(
            [sys.executable, "-m", "pip", "wheel", ".", "-w", str(dist), "--no-deps"],
            cwd=str(ROOT),
        )
        wheels = sorted(dist.glob("dup*.whl"))
    if not wheels:
        print("FAIL: no wheel in dist/")
        return 2
    wheel = wheels[-1]
    with tempfile.TemporaryDirectory() as tmp:
        vdir = Path(tmp) / "venv"
        venv.create(vdir, with_pip=True)
        if os.name == "nt":
            py = vdir / "Scripts" / "python.exe"
            cf = vdir / "Scripts" / "chronoforge.exe"
        else:
            py = vdir / "bin" / "python"
            cf = vdir / "bin" / "chronoforge"
        subprocess.check_call([str(py), "-m", "pip", "install", "--upgrade", "pip"])
        subprocess.check_call([str(py), "-m", "pip", "install", str(wheel)])
        ver = subprocess.check_output([str(cf), "version"], text=True).strip()
        print("version", ver)
        r1 = subprocess.call([str(cf), "doctor", "--determinism"])
        r2 = subprocess.call([str(cf), "controls"])
        r3 = subprocess.call([str(cf), "glossary"])
        print(
            {
                "ok": r1 == 0 and r2 == 0 and r3 == 0,
                "version": ver,
                "wheel": str(wheel.name),
                "ready": False,
                "scope": "wheel_smoke_only",
                "honesty": "Local smoke — not PASS / not CI publish green.",
            }
        )
        return 0 if r1 == 0 and r2 == 0 and r3 == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
