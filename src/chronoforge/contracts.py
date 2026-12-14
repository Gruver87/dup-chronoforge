"""Single source of truth for readiness claims and known gaps.

ready is always False. Never PASS / never soak.
"""

from __future__ import annotations

from typing import Any

from chronoforge import __version__
from chronoforge import exit_codes as XC

READY = False

GAPS: list[dict[str, str]] = [
    {
        "id": "hypervisor",
        "level": "high",
        "summary": "No Antithesis/VOPR-class VM / full-system sim",
    },
    {
        "id": "disk_durability",
        "level": "high",
        "summary": "Disk/fsync/torn-write faults not modeled",
    },
    {
        "id": "rust_accel",
        "level": "med",
        "summary": "Rust crate is experimental skeleton — not on default path",
    },
    {
        "id": "unix_portable_tar",
        "level": "med",
        "summary": "Linux/macOS portable binary tar not shipped — use pip/install.sh",
    },
    {
        "id": "replay_contract_v1",
        "level": "med",
        "summary": "Cross-machine replay contract (libc/deps hash) is partial — fingerprint only",
    },
    {
        "id": "egress_ip_pin",
        "level": "med",
        "summary": "Hybrid egress checks host allowlist; IP-at-connect pinning is LATER",
    },
    {
        "id": "macos_ci_queue",
        "level": "low",
        "summary": "macOS GitHub runner often queues — CI gate is ubuntu+windows observation",
    },
]


def exit_name(code: int) -> str:
    return XC.TABLE.get(int(code), f"UNKNOWN_{code}")


def honesty_payload() -> dict[str, Any]:
    return {
        "schema": "dup.chronoforge.contracts/1",
        "ready": READY,
        "version": __version__,
        "gaps": GAPS,
        "exit_codes": {str(k): v for k, v in sorted(XC.TABLE.items())},
        "honesty": "ready=false always — gaps listed so agents do not invent PASS.",
    }
