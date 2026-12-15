"""Determinism envelope — audit hook + optional patches (fail-closed)."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from typing import Any


FORBIDDEN_AUDIT = {
    "os.urandom",
    "random.random",
    "random.randrange",
    "socket.connect",
}


@dataclass
class GuardReport:
    trips: list[dict[str, Any]] = field(default_factory=list)
    env_warnings: list[str] = field(default_factory=list)
    active: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema": "dup.chronoforge.guard/1",
            "active": self.active,
            "trips": list(self.trips),
            "env_warnings": list(self.env_warnings),
            "tripped": bool(self.trips),
            "ready": False,
            "honesty": "Guard trips mean envelope violation — not PASS.",
        }


class DeterminismGuard:
    def __init__(self) -> None:
        self.report = GuardReport()
        self._hooked = False

    def _audit(self, event: str, args: tuple[Any, ...]) -> None:  # noqa: ARG002
        if event in FORBIDDEN_AUDIT:
            self.report.trips.append({"event": event, "args_repr": repr(args)[:200]})

    def enable(self) -> None:
        if self._hooked:
            return
        sys.addaudithook(self._audit)
        self._hooked = True
        self.report.active = True

    def check_env(self) -> GuardReport:
        hs = os.environ.get("PYTHONHASHSEED")
        if hs is None or hs == "random":
            self.report.env_warnings.append(
                "PYTHONHASHSEED unset or random — set PYTHONHASHSEED=0 for stable hashes"
            )
        if os.environ.get("TZ") and os.environ.get("TZ") not in ("UTC", "Etc/UTC"):
            self.report.env_warnings.append(f"TZ={os.environ.get('TZ')} — prefer UTC for docs/CI")
        return self.report


def doctor_determinism() -> dict[str, Any]:
    g = DeterminismGuard()
    g.check_env()
    # Probe: calling time.time is allowed for doctor itself; we only report env here.
    import platform
    import shutil

    from chronoforge.envelope import capture_envelope

    system = platform.system()
    envelope = capture_envelope()
    return {
        "schema": "dup.chronoforge.doctor_determinism/1",
        "python": platform.python_version(),
        "platform": platform.platform(),
        "system": system,
        "machine": platform.machine(),
        "processor": platform.processor() or None,
        "PYTHONHASHSEED": os.environ.get("PYTHONHASHSEED"),
        "TZ": os.environ.get("TZ"),
        "LANG": os.environ.get("LANG") or os.environ.get("LC_ALL"),
        "envelope": envelope,
        "envelope_hash": envelope.get("envelope_hash"),
        "tools": {
            "uv": bool(shutil.which("uv")),
            "uvx": bool(shutil.which("uvx")),
            "python3": bool(shutil.which("python3")),
        },
        "install_channels": {
            "pip_uvx": "supported",
            "windows_exe_zip": "supported",
            "unix_install_sh": "supported",
            "unix_portable_tar": "later",
        },
        "blackbox_bridge": {
            "bridge_contract_version": 1,
            "merge_tools": False,
            "docs": "docs/BLACKBOX_BRIDGE.md",
        },
        "tips": [
            "docs/FAQ.md — specialist + newcomer Q&A (ready stays false)",
            "chronoforge glossary · chronoforge controls · chronoforge explain-exit 49",
            "chronoforge history-coverage — Elle model table (dsg-g0 lite)",
            "chronoforge honesty --json → gap_table open|lite|closed",
        ],
        "faq": "docs/FAQ.md",
        "guard": g.report.as_dict(),
        "ready": False,
        "honesty": (
            "Env + envelope_v1 lite for replay hygiene — not PASS / not soak. "
            "hard hash ignores cwd/hostname soft fields."
        ),
    }
