"""Honesty matrix — what ChronoForge models vs does not claim."""

from __future__ import annotations

from typing import Any

MATRIX: list[dict[str, str]] = [
    {
        "layer": "virtual time",
        "modeled": "yes — VirtualClock",
        "not_modeled": "wall-clock, NTP, host sleep",
    },
    {
        "layer": "scheduler",
        "modeled": "yes — seeded cooperative tasks",
        "not_modeled": "OS threads, real preemption, multi-process races",
    },
    {
        "layer": "LLM / tools",
        "modeled": "yes — cassettes record/replay/strict",
        "not_modeled": "live provider nondeterminism unless recorded",
    },
    {
        "layer": "network",
        "modeled": "sim mailbox + partition; hybrid egress deny-by-default + allowlist + cassette",
        "not_modeled": "unrestricted sockets, open redirect chains, production CDN fidelity",
    },
    {
        "layer": "disk / FS",
        "modeled": "no (deferred)",
        "not_modeled": "fsync order, corruption, partial writes, durability",
    },
    {
        "layer": "crash_restart",
        "modeled": "crash decision only",
        "not_modeled": "restart-with-identity, durable recovery, SimFS",
    },
    {
        "layer": "rust accel",
        "modeled": "experimental skeleton only — not wired into default path",
        "not_modeled": "required native wheel; no py/rust parity gate yet",
    },
    {
        "layer": "vacuity",
        "modeled": "ledger on check_run + --strict",
        "not_modeled": "formal coverage of all antecedents",
    },

    {
        "layer": "hypervisor",
        "modeled": "no",
        "not_modeled": "Antithesis/OpenThesis-class VM determinism",
    },
    {
        "layer": "security posture",
        "modeled": "never claimed",
        "not_modeled": "PASS / soak / audited / production-ready",
    },
]


def honesty_report() -> dict[str, Any]:
    from chronoforge.contracts import GAPS, honesty_payload

    return {
        "schema": "dup.chronoforge.honesty/1",
        "ready": False,
        "ready_reason": "ChronoForge never emits ready=true.",
        "matrix": MATRIX,
        "gaps": GAPS,
        "contracts": honesty_payload(),
        "platforms": {
            "supported_install": [
                "pip / uvx (Linux, macOS, Windows)",
                "install.sh (Linux / macOS)",
                "install.bat + exe/zip (Windows)",
            ],
            "not_shipped": [
                "Linux/macOS portable tar.gz binary (LATER)",
                "musl/Alpine wheels",
                "signed Authenticode / notarized mac binaries",
            ],
            "ci_matrix_claim": (
                "GitHub Actions ubuntu + windows gate CI — observation only, not soak. "
                "macOS runners often queue; not a release gate."
            ),
        },
        "tagline": "Matching trace_hash = observed determinism of a run — not PASS.",
    }


def honesty_text(*, lang: str = "en") -> str:
    lines = []
    if lang.lower().startswith("ru"):
        lines.append("Матрица честности ChronoForge (что моделируем / чего нет):")
        lines.append("ready всегда false. Совпадение trace_hash ≠ PASS / ≠ soak.")
    else:
        lines.append("ChronoForge honesty matrix (modeled / not modeled):")
        lines.append("ready is always false. Matching trace_hash ≠ PASS / ≠ soak.")
    for row in MATRIX:
        lines.append(f"- {row['layer']}: modeled={row['modeled']} | not={row['not_modeled']}")
    return "\n".join(lines)
