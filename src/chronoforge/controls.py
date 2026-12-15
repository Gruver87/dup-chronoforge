"""Positive/negative/unknown controls — prove detectors can fire.

ready=false. last_fired recorded only when anomaly actually observed.
"""

from __future__ import annotations

from typing import Any

from chronoforge import __version__
from chronoforge.dsg_lite import check_g0

CONTROLS_SCHEMA = "dup.chronoforge.controls/1"

# Classic G0: T1 and T2 form ww cycle on two keys (CAS chain).
G0_POSITIVE_OPS = [
    {"op": "begin", "txn_id": "T1"},
    {"op": "cas", "txn_id": "T1", "key": "k1", "from": None, "to": "a", "ok": True},
    {"op": "cas", "txn_id": "T1", "key": "k2", "from": "y", "to": "b", "ok": True},
    {"op": "commit", "txn_id": "T1"},
    {"op": "begin", "txn_id": "T2"},
    {"op": "cas", "txn_id": "T2", "key": "k2", "from": None, "to": "y", "ok": True},
    {"op": "cas", "txn_id": "T2", "key": "k1", "from": "a", "to": "x", "ok": True},
    {"op": "commit", "txn_id": "T2"},
]

# Sequential: T1 then T2 — no cycle
G0_NEGATIVE_OPS = [
    {"op": "begin", "txn_id": "T1"},
    {"op": "cas", "txn_id": "T1", "key": "k1", "from": None, "to": "a", "ok": True},
    {"op": "cas", "txn_id": "T1", "key": "k2", "from": None, "to": "b", "ok": True},
    {"op": "commit", "txn_id": "T1"},
    {"op": "begin", "txn_id": "T2"},
    {"op": "cas", "txn_id": "T2", "key": "k1", "from": "a", "to": "x", "ok": True},
    {"op": "cas", "txn_id": "T2", "key": "k2", "from": "b", "to": "y", "ok": True},
    {"op": "commit", "txn_id": "T2"},
]

G0_SINGLE_OP = [
    {"op": "write", "key": "k", "value": 1},
    {"op": "write", "key": "k", "value": 2},
]


def _g0_positive_history() -> list[dict[str, Any]]:
    """Interleaved history that creates ww cycle T1↔T2.

    Order of writes on wire (Elle-style):
      T2:cas k2 null→y, T1:cas k1 null→a, T1:cas k2 y→b, T2:cas k1 a→x
    ww: T2→T1 on k2, T1→T2 on k1 → cycle.
    """
    return [
        {"op": "cas", "txn_id": "T2", "key": "k2", "from": None, "to": "y", "ok": True},
        {"op": "cas", "txn_id": "T1", "key": "k1", "from": None, "to": "a", "ok": True},
        {"op": "cas", "txn_id": "T1", "key": "k2", "from": "y", "to": "b", "ok": True},
        {"op": "cas", "txn_id": "T2", "key": "k1", "from": "a", "to": "x", "ok": True},
        # pad so each txn has ≥2 ops (txn_model multi_op)
        {"op": "read", "txn_id": "T1", "key": "k1", "value": "a"},
        {"op": "read", "txn_id": "T2", "key": "k2", "value": "y"},
    ]


def run_controls() -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    last_fired: list[str] = []

    pos = check_g0(data={"ops": _g0_positive_history()})
    pos_ok = pos.get("verdict") == "anomaly" and any(
        a.get("code") == "G0" for a in (pos.get("anomalies") or [])
    )
    results.append(
        {
            "id": "g0_positive",
            "expect": "anomaly",
            "got": pos.get("verdict"),
            "ok": pos_ok,
            "detail": pos,
        }
    )
    if pos_ok:
        last_fired.append("g0_positive")

    neg = check_g0(data={"ops": G0_NEGATIVE_OPS})
    neg_ok = neg.get("verdict") == "ok"
    results.append(
        {
            "id": "g0_negative",
            "expect": "ok",
            "got": neg.get("verdict"),
            "ok": neg_ok,
            "detail": {k: neg[k] for k in ("verdict", "anomalies", "ww_edges", "honesty") if k in neg},
        }
    )

    unk = check_g0(data={"ops": G0_SINGLE_OP})
    unk_ok = unk.get("verdict") == "unknown"
    results.append(
        {
            "id": "g0_single_op_unknown",
            "expect": "unknown",
            "got": unk.get("verdict"),
            "ok": unk_ok,
            "detail": {k: unk[k] for k in ("verdict", "code", "honesty") if k in unk},
        }
    )

    all_ok = all(r["ok"] for r in results)
    return {
        "schema": CONTROLS_SCHEMA,
        "ok": all_ok,
        "results": results,
        "last_fired": last_fired,
        "last_fired_build": __version__ if last_fired else None,
        "ready": False,
        "honesty": (
            "Controls prove detectors can fire — not PASS / not product readiness. "
            "Failed positive control → blind checker."
        ),
    }
