"""Single source of truth for readiness claims and known gaps.

ready is always False. Never PASS / never soak.
"""

from __future__ import annotations

from typing import Any

from chronoforge import __version__
from chronoforge import exit_codes as XC

READY = False

# since = first version where gap was acknowledged; fixed_in = None while open
GAPS: list[dict[str, Any]] = [
    {
        "id": "hypervisor",
        "level": "high",
        "since": "0.1.0",
        "fixed_in": None,
        "summary": "No Antithesis/VOPR-class VM / full-system sim",
    },
    {
        "id": "disk_durability",
        "level": "high",
        "since": "0.1.0",
        "fixed_in": "0.1.15",
        "summary": "disk_sim + torn sector-prefix + fsync barrier; bitflip/reorder LATER",
        "status": "lite",
    },
    {
        "id": "rust_accel",
        "level": "med",
        "since": "0.1.2",
        "fixed_in": None,
        "summary": "Rust crate is experimental skeleton — not on default path",
    },
    {
        "id": "unix_portable_tar",
        "level": "med",
        "since": "0.1.6",
        "fixed_in": "0.1.14",
        "summary": "evidence tar (deterministic ustar of run dir); binary portable ship still LATER",
        "status": "lite",
    },
    {
        "id": "replay_contract_v1",
        "level": "med",
        "since": "0.1.7",
        "fixed_in": "0.1.11",
        "summary": "replay_contract_version=1 on bundles + verify warnings; cross-OS evidence still partial",
    },
    {
        "id": "egress_ip_pin",
        "level": "med",
        "since": "0.1.7",
        "fixed_in": "0.1.14",
        "summary": "IP-at-connect pin lite (resolve + compare); TLS/SPKI pin + sandbox LATER",
        "status": "lite",
    },
    {
        "id": "macos_ci_queue",
        "level": "low",
        "since": "0.1.7",
        "fixed_in": None,
        "summary": "macOS GitHub runner often queues — CI gate is ubuntu+windows observation",
    },
    {
        "id": "mcp_repro_fix_loop",
        "level": "med",
        "since": "0.1.8",
        "fixed_in": "0.1.9",
        "summary": "MCP chronoforge_repro for Cursor agents to recheck fixes (closed in 0.1.9)",
    },
    {
        "id": "blackbox_import_cli",
        "level": "low",
        "since": "0.1.9",
        "fixed_in": "0.1.10",
        "summary": "BlackBox→bundle import CLI (offline dry-run/commit; no MCP merge)",
    },
    {
        "id": "case_id_registry",
        "level": "med",
        "since": "0.1.9",
        "fixed_in": "0.1.10",
        "summary": "File case registry + case_id on run/repro (closed in 0.1.10)",
    },
    {
        "id": "honesty_session_ledger",
        "level": "med",
        "since": "0.1.9",
        "fixed_in": "0.1.10",
        "summary": "Append-only JSONL honesty ledger + MCP chronoforge_honesty_ledger",
    },
    {
        "id": "varied_env_envelope",
        "level": "med",
        "since": "0.1.10",
        "fixed_in": "0.1.13",
        "summary": "envelope v1 lite (hash PYTHONHASHSEED/TZ/LANG/platform); full matrix LATER",
        "status": "lite",
    },
    {
        "id": "case_pins",
        "level": "med",
        "since": "0.1.10",
        "fixed_in": "0.1.11",
        "summary": "case pin/check anti-regression expect fail|pass (closed in 0.1.11)",
    },
    {
        "id": "failpoints_buggify",
        "level": "med",
        "since": "0.1.10",
        "fixed_in": "0.1.11",
        "summary": "Deterministic failpoints API (seed-derived; closed in 0.1.11)",
    },
    {
        "id": "elle_history_checker",
        "level": "high",
        "since": "0.1.11",
        "fixed_in": "0.1.12",
        "summary": "history-check lite (list-append + rw-register); full Elle still LATER",
    },
    {
        "id": "fork_multiverse",
        "level": "med",
        "since": "0.1.11",
        "fixed_in": "0.1.12",
        "summary": "fork-lite plan from choice prefix; full multiverse caps still LATER",
    },
    {
        "id": "failure_id_triage",
        "level": "med",
        "since": "0.1.11",
        "fixed_in": "0.1.12",
        "summary": "failure_id + shrink_hash on shrink reports (closed in 0.1.12)",
    },
    {
        "id": "cassette_key_redaction",
        "level": "med",
        "since": "0.1.11",
        "fixed_in": "0.1.12",
        "summary": "Cassette save redacts secret-like keys (closed in 0.1.12)",
    },
    {
        "id": "elle_full_models",
        "level": "high",
        "since": "0.1.12",
        "fixed_in": "0.1.15",
        "summary": "cas-register + DSG-G0 ww-only lite; G1a/G1b/G-single/G2 absent",
        "status": "lite",
    },
    {
        "id": "beginner_faq",
        "level": "low",
        "since": "0.1.13",
        "fixed_in": "0.1.14",
        "summary": "docs/FAQ.md after Glama/TDQS/PyPI — specialist + newcomer Q&A",
        "status": "closed",
    },
    {
        "id": "failpoint_order_dsl",
        "level": "med",
        "since": "0.1.14",
        "fixed_in": "0.1.15",
        "summary": "before/after/once/nth order DSL lite; explore/POR absent",
        "status": "lite",
    },
    {
        "id": "evidence_secret_scan",
        "level": "med",
        "since": "0.1.14",
        "fixed_in": "0.1.15",
        "summary": "Heuristic secret scan blocks evidence-pack on hit",
        "status": "lite",
    },
    {
        "id": "elle_controls",
        "level": "med",
        "since": "0.1.14",
        "fixed_in": "0.1.15",
        "summary": "chronoforge controls — G0 positive/negative/unknown must fire",
        "status": "closed",
    },
    {
        "id": "glossary_hooks",
        "level": "low",
        "since": "0.1.14",
        "fixed_in": "0.1.15",
        "summary": "chronoforge glossary + explain-exit + status legend",
        "status": "closed",
    },
    {
        "id": "pypi_clean_venv_smoke",
        "level": "med",
        "since": "0.1.13",
        "fixed_in": "0.1.15",
        "summary": "Local scripts/smoke_clean_venv.py (CI job still LATER)",
        "status": "lite",
    },
    {
        "id": "multiverse_caps",
        "level": "med",
        "since": "0.1.12",
        "fixed_in": "0.1.13",
        "summary": "fork-lite max_depth/max_branches caps; full explore multiverse LATER",
        "status": "lite",
    },
    {
        "id": "beginner_quickstart",
        "level": "med",
        "since": "0.1.12",
        "fixed_in": "0.1.13",
        "summary": "chronoforge quickstart + QUICKSTART.md for post-PyPI newcomers",
        "status": "closed",
    },
    {
        "id": "history_coverage_table",
        "level": "low",
        "since": "0.1.12",
        "fixed_in": "0.1.13",
        "summary": "Machine history model coverage map (implemented_lite vs absent)",
        "status": "closed",
    },
]


def gap_status_rows() -> list[dict[str, Any]]:
    """Honesty table: severity + open|lite|closed for operators/docs."""
    rows: list[dict[str, Any]] = []
    for g in GAPS:
        fixed = g.get("fixed_in")
        explicit = g.get("status")
        if explicit:
            status = str(explicit)
        elif fixed is None:
            status = "open"
        else:
            status = "closed"
        rows.append(
            {
                "id": g["id"],
                "level": g.get("level"),
                "status": status,
                "since": g.get("since"),
                "fixed_in": fixed,
                "summary": g.get("summary"),
            }
        )
    return rows



def exit_name(code: int) -> str:
    return XC.TABLE.get(int(code), f"UNKNOWN_{code}")


def honesty_payload() -> dict[str, Any]:
    rows = gap_status_rows()
    return {
        "schema": "dup.chronoforge.contracts/1",
        "ready": READY,
        "version": __version__,
        "gaps": GAPS,
        "gap_table": rows,
        "open_gaps": [g for g in GAPS if g.get("fixed_in") is None],
        "open_or_lite": [r for r in rows if r["status"] in ("open", "lite")],
        "exit_codes": {str(k): v for k, v in sorted(XC.TABLE.items())},
        "honesty": (
            "ready=false always — gap_table shows open|lite|closed so agents do not invent PASS. "
            "lite ≠ full peer feature."
        ),
    }
