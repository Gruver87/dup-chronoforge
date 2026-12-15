"""Machine glossary + exit explain — newbie and specialist hooks."""

from __future__ import annotations

from typing import Any

from chronoforge import exit_codes as XC

GLOSSARY: dict[str, dict[str, str]] = {
    "ready": {
        "short": "Machine field always false — never production-ready.",
        "not": "Not a failed install. PyPI/Glama never flip it.",
    },
    "lite": {
        "short": "Partial feature: subset checked, rest absent/cannot_detect.",
        "not": "Not a partial PASS. lite ≠ green.",
    },
    "absent": {
        "short": "Model/feature not implemented in code.",
        "not": "Not the same as skipped (skipped = exists but not run).",
    },
    "open": {
        "short": "Gap acknowledged, not started or still blocked.",
        "not": "Not 'almost done'.",
    },
    "closed": {
        "short": "Gap addressed with code + tests for the stated scope.",
        "not": "Not product readiness. Still ready=false.",
    },
    "ok": {
        "short": "No witness found in the checked class / budget.",
        "not": "Not 'correct' / not PASS / not full coverage.",
    },
    "unknown": {
        "short": "Cannot decide (e.g. single-op history for G0).",
        "not": "Never collapse unknown into ok.",
    },
    "anomaly": {
        "short": "Named witness found (e.g. G0 cycle).",
        "not": "Not a simulator crash — application/history anomaly.",
    },
    "g0": {
        "short": "Dirty-write cycle: ww-only SCC over multi-op transactions.",
        "not": "Not G-single / G1 / serializability / Elle-full.",
    },
    "dsg": {
        "short": "Dependency Serialization Graph (ww/wr/rw). We ship ww+G0 lite.",
        "not": "Not full Elle DSG with realtime edges.",
    },
    "torn": {
        "short": "Sector-prefix partial write in disk-sim before fsync.",
        "not": "Not bitflip / misdirected / reorder / real fsync.",
    },
    "fsync_barrier": {
        "short": "After flush/fsync=ok, torn/drop on those bytes is forbidden in sim.",
        "not": "Not a claim that real OS fsync is modeled.",
    },
    "cassette": {
        "short": "Recorded LLM/tool answers for offline replay.",
        "not": "Not live network proof.",
    },
    "evidence-pack": {
        "short": "Deterministic ustar of a run dir + hashes + secret scan.",
        "not": "Not binary portable ship / not attestation.",
    },
    "controls": {
        "short": "Fixtures that prove detectors fire (positive/negative/unknown).",
        "not": "Not soak / not PASS.",
    },
    "egress-pin": {
        "short": "IP-at-connect resolve/compare for hybrid egress.",
        "not": "Not TLS/SPKI identity / not sandbox.",
    },
}


def status_legend() -> dict[str, Any]:
    return {
        "lite": GLOSSARY["lite"]["short"],
        "absent": GLOSSARY["absent"]["short"],
        "open": GLOSSARY["open"]["short"],
        "closed": GLOSSARY["closed"]["short"],
        "ok": GLOSSARY["ok"]["short"],
        "unknown": GLOSSARY["unknown"]["short"],
        "anomaly": GLOSSARY["anomaly"]["short"],
    }


def lookup(term: str) -> dict[str, Any]:
    t = (term or "").strip().lower().replace(" ", "_")
    if not t:
        return {
            "ok": True,
            "legend": status_legend(),
            "terms": sorted(GLOSSARY),
            "ready": False,
            "docs": "docs/GLOSSARY.md",
            "honesty": "Glossary legend — ready=false by design.",
        }
    # aliases
    aliases = {"g-0": "g0", "dirty_write": "g0", "pass": "ready", "soak": "ready"}
    t = aliases.get(t, t)
    if t not in GLOSSARY:
        # nearest
        near = [k for k in GLOSSARY if t in k or k in t][:5]
        return {
            "ok": False,
            "code": "unknown_term",
            "term": term,
            "nearest": near or sorted(GLOSSARY)[:8],
            "ready": False,
        }
    entry = GLOSSARY[t]
    return {
        "ok": True,
        "term": t,
        "meaning": entry["short"],
        "not": entry["not"],
        "ready": False,
        "docs": "docs/GLOSSARY.md",
    }


def explain_exit(code: str | int) -> dict[str, Any]:
    try:
        n = int(str(code).strip())
    except ValueError:
        return {"ok": False, "code": "bad_exit", "message": f"not an int: {code}", "ready": False}
    name = XC.TABLE.get(n)
    if name is None:
        return {
            "ok": False,
            "code": "unknown_exit",
            "exit_code": n,
            "nearest": sorted(XC.TABLE)[:8],
            "ready": False,
        }
    extra = ""
    if n == XC.HISTORY_UNKNOWN:
        extra = " unknown ≠ ok — cannot decide under model limits."
    if n == XC.NO_COUNTEREXAMPLE:
        extra = " Exit 0 is observation only — never PASS."
    if n == XC.CONTROL_FAIL:
        extra = " Detector blind — do not trust green history checks."
    return {
        "ok": True,
        "exit_code": n,
        "exit_name": name,
        "note": extra.strip(),
        "ready": False,
        "docs": "docs/EXIT_CODES.md",
        "honesty": "Exit taxonomy for agents — not readiness.",
    }
