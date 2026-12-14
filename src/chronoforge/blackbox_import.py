"""Offline BlackBox → ChronoForge bridge (sibling, no MCP merge)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from chronoforge.cases import make_case_id, register_case

BRIDGE_CONTRACT_VERSION = 1


def import_blackbox(
    *,
    artifact: Path | str | None,
    ref: str | None = None,
    out: Path | str | None = None,
    commit: bool = False,
) -> dict[str, Any]:
    """Validate/copy a local BlackBox artifact hint. Never calls BlackBox MCP."""
    if artifact is None:
        return {
            "ok": False,
            "status": "unresolved",
            "code": "blackbox_ref_unresolved",
            "message": "import-blackbox requires --artifact PATH (offline)",
            "bridge_contract_version": BRIDGE_CONTRACT_VERSION,
            "ready": False,
            "honesty": "No silent success without artifact — not PASS.",
        }
    src = Path(artifact)
    if ".." in src.parts:
        return {
            "ok": False,
            "status": "rejected",
            "code": "path_rejected",
            "message": "path traversal rejected",
            "bridge_contract_version": BRIDGE_CONTRACT_VERSION,
            "ready": False,
        }
    if not src.is_file():
        return {
            "ok": False,
            "status": "unresolved",
            "code": "artifact_missing",
            "message": f"artifact not found: {src}",
            "bridge_contract_version": BRIDGE_CONTRACT_VERSION,
            "ready": False,
        }
    # Accept JSON or JSONL as opaque provenance; do not execute.
    text = src.read_text(encoding="utf-8", errors="replace")
    lines = [ln for ln in text.splitlines() if ln.strip()]
    preview: Any
    try:
        if src.suffix.lower() == ".jsonl" or (len(lines) > 1 and lines[0].startswith("{")):
            preview = {"jsonl_lines": len(lines), "first": json.loads(lines[0]) if lines else None}
        else:
            preview = json.loads(text)
    except json.JSONDecodeError:
        return {
            "ok": False,
            "status": "rejected",
            "code": "artifact_not_json",
            "message": "artifact must be JSON or JSONL",
            "bridge_contract_version": BRIDGE_CONTRACT_VERSION,
            "ready": False,
        }

    dest_root = Path(out) if out else Path("runs") / "imported-blackbox"
    cid = make_case_id(seed=ref or src.name, buggy=False, trace_hash=None, out=str(dest_root))
    plan = {
        "ok": True,
        "status": "planned" if not commit else "committed",
        "dry_run": not commit,
        "bridge_contract_version": BRIDGE_CONTRACT_VERSION,
        "ref": ref,
        "artifact": str(src),
        "case_id": cid,
        "out": str(dest_root),
        "preview": preview if isinstance(preview, dict) else {"type": type(preview).__name__},
        "ready": False,
        "honesty": (
            "import-blackbox copies provenance only — not a ChronoForge cassette conversion, "
            "not PASS. Resolve to chronoforge_repro via a real bundle path."
        ),
    }
    if not commit:
        return plan

    dest_root.mkdir(parents=True, exist_ok=True)
    note = dest_root / "BLACKBOX_IMPORT.json"
    note.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    # Copy raw bytes for provenance
    (dest_root / src.name).write_bytes(src.read_bytes())
    register_case(
        seed=ref or src.name,
        buggy=False,
        trace_hash=None,
        out=str(dest_root),
        blackbox_ref=ref,
        blackbox_status="imported_provenance",
    )
    plan["written"] = [str(note), str(dest_root / src.name)]
    return plan
