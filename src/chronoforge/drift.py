"""Classify replay / fingerprint drift."""

from __future__ import annotations

from typing import Any


class DriftCode:
    INPUT = "DRIFT_INPUT"
    ENGINE = "DRIFT_ENGINE"
    CODE = "DRIFT_CODE"
    ENV = "DRIFT_ENV"
    CASSETTE = "DRIFT_CASSETTE"
    VERSION = "DRIFT_VERSION"
    TRACE = "DRIFT_TRACE"
    UNKNOWN = "DRIFT_UNKNOWN"


def classify_fingerprint(expected: dict[str, Any], actual: dict[str, Any]) -> dict[str, Any]:
    """Return primary drift code + field diffs."""
    diffs: list[dict[str, Any]] = []

    def _cmp(field: str, code: str) -> None:
        a = (expected or {}).get(field)
        b = (actual or {}).get(field)
        if a and b and a != b:
            diffs.append({"field": field, "code": code, "expected": a, "actual": b})

    _cmp("agent_fingerprint", DriftCode.CODE)
    _cmp("chronoforge_version", DriftCode.VERSION)
    _cmp("python_version", DriftCode.ENV)
    _cmp("platform", DriftCode.ENV)
    _cmp("git_commit", DriftCode.CODE)

    if not diffs:
        return {"code": None, "diffs": [], "ok": True, "ready": False}

    # Primary = first by severity order
    order = [
        DriftCode.VERSION,
        DriftCode.CODE,
        DriftCode.ENV,
        DriftCode.CASSETTE,
        DriftCode.ENGINE,
        DriftCode.INPUT,
    ]
    primary = diffs[0]["code"]
    for code in order:
        if any(d["code"] == code for d in diffs):
            primary = code
            break
    return {"code": primary, "diffs": diffs, "ok": False, "ready": False}


def classify_trace(expected_hash: str | None, actual_hash: str | None) -> dict[str, Any]:
    if expected_hash and actual_hash and expected_hash != actual_hash:
        return {
            "code": DriftCode.TRACE,
            "expected": expected_hash,
            "actual": actual_hash,
            "ok": False,
            "ready": False,
        }
    return {"code": None, "ok": True, "ready": False}
