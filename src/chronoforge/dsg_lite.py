"""DSG-lite: txn ww-graph + G0 (dirty write cycle). Observation only.

G1a/G1b/G-single/G2 / mixed rw-cycles = absent. ready=false.
Single-op histories (no multi-op txn) → verdict unknown, never ok.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DSG_SCHEMA = "dup.chronoforge.dsg_lite/1"
CHECKED = ["G0"]
ABSENT = ["G1a", "G1b", "G1c", "G-single", "G2", "realtime-edges", "mixed_cycle_search"]


def _load(path: Path | str | None = None, *, data: dict[str, Any] | None = None) -> dict[str, Any]:
    if data is not None:
        return data
    assert path is not None
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(raw, list):
        return {"ops": raw}
    return raw


def _txn_id(op: dict[str, Any], index: int) -> str | None:
    if "txn_id" in op and op["txn_id"] is not None:
        return str(op["txn_id"])
    if "txn" in op and op["txn"] is not None:
        return str(op["txn"])
    return None


def _is_write(op: dict[str, Any]) -> bool:
    kind = op.get("op") or op.get("kind")
    return kind in ("write", "put", "set", "append", "cas", "compare-and-swap", "compare_and_swap")


def _write_value(op: dict[str, Any]) -> Any:
    if "to" in op and (op.get("op") or op.get("kind") or "").startswith("cas"):
        return op.get("to")
    if "value" in op:
        return op.get("value")
    return op.get("to")


def check_g0(
    path: Path | str | None = None,
    *,
    data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Detect G0: cycle in ww-only graph over multi-op transactions.

    ww edge T_a → T_b when T_b's write on key K follows T_a's write on K
    (consecutive versions), both committed (or no abort marked).
    """
    body = _load(path, data=data)
    ops = list(body.get("ops") or body.get("history") or [])
    # Collect per-txn write ops
    txn_ops: dict[str, list[tuple[int, dict[str, Any]]]] = {}
    aborted: set[str] = set()
    for i, op in enumerate(ops):
        kind = op.get("op") or op.get("kind")
        tid = _txn_id(op, i)
        if kind in ("abort",):
            if tid:
                aborted.add(tid)
            continue
        if tid is None:
            continue
        txn_ops.setdefault(tid, []).append((i, op))

    multi = [t for t, items in txn_ops.items() if len(items) >= 1 and t not in aborted]
    # Single-op model: every txn has ≤1 op OR no txn_ids at all
    has_any_txn = bool(txn_ops)
    max_ops = max((len(v) for v in txn_ops.values()), default=0)
    if not has_any_txn or max_ops < 2 and len(txn_ops) <= 1:
        # No multi-op txn → G0 structurally unreachable → unknown (not ok)
        return {
            "schema": DSG_SCHEMA,
            "verdict": "unknown",
            "ok": False,
            "code": "single_op_or_no_txn",
            "anomalies": [],
            "witness": [],
            "checked": list(CHECKED),
            "absent": list(ABSENT),
            "txn_model": "single_op" if has_any_txn or not ops else "empty",
            "ops": len(ops),
            "ready": False,
            "honesty": (
                "unknown: G0 needs multi-op txn boundaries — single-op is not ok. "
                "Not Elle-full. Not PASS."
            ),
            "cannot_detect": list(ABSENT),
        }

    # Build version order per key from committed write ops in history order
    # version writers: list of (txn_id, op_index) per key
    key_writers: dict[str, list[tuple[str, int]]] = {}
    for i, op in enumerate(ops):
        tid = _txn_id(op, i)
        if tid is None or tid in aborted:
            continue
        if not _is_write(op):
            continue
        # successful CAS only if ok is True or unspecified
        kind = op.get("op") or op.get("kind")
        if kind in ("cas", "compare-and-swap", "compare_and_swap"):
            ok_flag = op.get("ok")
            if ok_flag is None:
                ok_flag = op.get("success")
            if ok_flag is False:
                continue
        key = str(op.get("key", "default"))
        key_writers.setdefault(key, []).append((tid, i))

    # ww edges: consecutive writers on same key → earlier → later (if different txn)
    edges: list[tuple[str, str, str, int, int]] = []  # (from,to,key,i_from,i_to)
    adj: dict[str, set[str]] = {}
    for key, writers in key_writers.items():
        for a, b in zip(writers, writers[1:]):
            ta, ia = a
            tb, ib = b
            if ta == tb:
                continue
            edges.append((ta, tb, key, ia, ib))
            adj.setdefault(ta, set()).add(tb)
            adj.setdefault(tb, set())

    for t in multi:
        adj.setdefault(t, set())

    # Tarjan SCC for cycles
    index = 0
    stack: list[str] = []
    onstack: set[str] = set()
    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    sccs: list[list[str]] = []

    def strongconnect(v: str) -> None:
        nonlocal index
        indices[v] = index
        lowlink[v] = index
        index += 1
        stack.append(v)
        onstack.add(v)
        for w in adj.get(v, ()):
            if w not in indices:
                strongconnect(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w in onstack:
                lowlink[v] = min(lowlink[v], indices[w])
        if lowlink[v] == indices[v]:
            comp: list[str] = []
            while True:
                w = stack.pop()
                onstack.discard(w)
                comp.append(w)
                if w == v:
                    break
            sccs.append(comp)

    for v in list(adj):
        if v not in indices:
            strongconnect(v)

    cycles = [c for c in sccs if len(c) > 1 or (len(c) == 1 and c[0] in adj.get(c[0], ()))]
    anomalies: list[dict[str, Any]] = []
    witness: list[dict[str, Any]] = []
    if cycles:
        cycle = cycles[0]
        cycle_set = set(cycle)
        cycle_edges = [e for e in edges if e[0] in cycle_set and e[1] in cycle_set]
        for ta, tb, key, ia, ib in cycle_edges:
            witness.append(
                {
                    "from_txn": ta,
                    "to_txn": tb,
                    "key": key,
                    "op_index_from": ia,
                    "op_index_to": ib,
                    "edge": "ww",
                    "provenance": "proven",
                }
            )
        anomalies.append(
            {
                "code": "G0",
                "txns": cycle,
                "edge_count": len(cycle_edges),
            }
        )

    if anomalies:
        verdict = "anomaly"
        ok = False
        code = "G0"
    else:
        verdict = "ok"
        ok = True
        code = "no_g0_in_checked"
    return {
        "schema": DSG_SCHEMA,
        "verdict": verdict,
        "ok": ok,
        "code": code,
        "anomalies": anomalies,
        "witness": witness,
        "checked": list(CHECKED),
        "absent": list(ABSENT),
        "txn_model": "multi_op",
        "ops": len(ops),
        "ww_edges": len(edges),
        "ready": False,
        "honesty": (
            "G0 ww-only lite — not G-single/G1/G2, not serializability, not PASS. "
            "ok means no G0 witness in checked class under txn model."
        ),
        "cannot_detect": list(ABSENT),
        "path": str(path) if path else None,
    }
