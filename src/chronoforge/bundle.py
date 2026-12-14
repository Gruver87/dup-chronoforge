"""Failure / run bundle — seed + traces + check + fingerprint."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from chronoforge import __version__
from chronoforge.fingerprint import build_fingerprint, compare_fingerprints


BUNDLE_SCHEMA = "dup.chronoforge.bundle/1"
BUNDLE_SCHEMA_VERSION = 1
SUPPORTED_SCHEMA_VERSIONS = frozenset({1})


def write_bundle(
    run_dir: Path | str,
    *,
    seed: Any,
    result: dict[str, Any],
    check: dict[str, Any],
    fingerprint: dict[str, Any] | None = None,
    scenario: str | None = None,
    chaos: dict[str, float] | None = None,
    buggy_double_send: bool = False,
) -> Path:
    root = Path(run_dir)
    root.mkdir(parents=True, exist_ok=True)
    fp = fingerprint or build_fingerprint()
    from chronoforge.envelope import capture_envelope

    envelope = capture_envelope(cwd=str(root))
    # atomic-ish: write temp then replace for bundle.json
    payload = {
        "schema": BUNDLE_SCHEMA,
        "schema_version": BUNDLE_SCHEMA_VERSION,
        "chronoforge_version": __version__,
        "seed": seed,
        "scenario": scenario,
        "chaos": chaos or {},
        "buggy_double_send": buggy_double_send,
        "trace_hash": result.get("trace_hash"),
        "check": check,
        "fingerprint": fp,
        "envelope": envelope,
        "envelope_hash": envelope.get("envelope_hash"),
        "summary": result.get("summary"),
        "faults": result.get("faults"),
        "cassette_stats": result.get("cassette_stats"),
        "egress": {"mode": "none", "fingerprint": None},
        "replay_contract_version": 1,
        "ready": False,
        "ready_reason": "Bundle is an observed witness — not PASS / not soak.",
        "honesty": "Replay only proves matching bytes under matching fingerprint + envelope.",
    }
    tmp = root / "bundle.json.tmp"
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(root / "bundle.json")
    return root / "bundle.json"


def read_bundle(path: Path | str) -> dict[str, Any]:
    p = Path(path)
    if p.is_dir():
        p = p / "bundle.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    if data.get("schema") != BUNDLE_SCHEMA:
        raise ValueError(f"unsupported bundle schema: {data.get('schema')}")
    ver = data.get("schema_version", 1)
    try:
        ver_i = int(ver)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"unsupported bundle schema_version: {ver}") from exc
    if ver_i not in SUPPORTED_SCHEMA_VERSIONS:
        raise ValueError(f"unsupported bundle schema_version: {ver_i}")
    return data


def verify_bundle(bundle: dict[str, Any], *, actual_fp: dict[str, Any] | None = None) -> dict[str, Any]:
    issues = []
    if bundle.get("schema") != BUNDLE_SCHEMA:
        issues.append("schema mismatch")
    ver = bundle.get("schema_version", 1)
    try:
        ver_i = int(ver)
    except (TypeError, ValueError):
        issues.append(f"schema_version invalid: {ver}")
        ver_i = -1
    if ver_i not in SUPPORTED_SCHEMA_VERSIONS:
        issues.append(f"schema_version unsupported: {ver}")
    if actual_fp is not None:
        issues.extend(compare_fingerprints(bundle.get("fingerprint") or {}, actual_fp))
    warnings: list[str] = []
    rcv = bundle.get("replay_contract_version")
    if rcv is None:
        warnings.append("replay_contract_version missing (pre-0.1.11 bundle) — soft")
    elif int(rcv) != 1:
        issues.append(f"replay_contract_version unsupported: {rcv}")
    return {
        "ok": len(issues) == 0,
        "issues": issues,
        "warnings": warnings,
        "schema_version": ver,
        "replay_contract_version": rcv,
        "ready": False,
        "honesty": "verify ok = schema/fingerprint match — not PASS.",
    }


def pack_run_dir(run_dir: Path | str, dest_zip: Path | str | None = None) -> Path:
    """Zip a run directory for handoff (optional)."""
    root = Path(run_dir)
    if not (root / "bundle.json").exists():
        raise FileNotFoundError("bundle.json missing — run chronoforge bundle first")
    dest = Path(dest_zip) if dest_zip else root.with_suffix(".zip")
    archive = shutil.make_archive(str(dest.with_suffix("")), "zip", root=str(root))
    return Path(archive)
