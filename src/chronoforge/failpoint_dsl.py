"""Failpoint order DSL lite — before/after/once/nth. Not explore/POR.

ready=false. interleaving_explore=absent.
"""

from __future__ import annotations

import re
from typing import Any

DSL_SCHEMA = "dup.chronoforge.failpoint_dsl/1"

_STMT = re.compile(
    r"^(?P<kind>before|after|once|nth)\s*[:=]\s*(?P<body>.+)$",
    re.IGNORECASE,
)


def parse_order_program(text: str) -> dict[str, Any]:
    """Parse newline/comma-separated statements into a program."""
    stmts: list[dict[str, Any]] = []
    errors: list[str] = []
    raw_parts = []
    for line in text.replace(",", "\n").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        raw_parts.append(line)
        m = _STMT.match(line)
        if not m:
            errors.append(f"parse:{line}")
            continue
        kind = m.group("kind").lower()
        body = m.group("body").strip()
        if kind == "nth":
            # nth:name:k or nth:k:name
            bits = body.split(":")
            if len(bits) != 2:
                errors.append(f"nth_shape:{line}")
                continue
            a, b = bits[0].strip(), bits[1].strip()
            if a.isdigit():
                stmts.append({"kind": "nth", "name": b, "n": int(a)})
            elif b.isdigit():
                stmts.append({"kind": "nth", "name": a, "n": int(b)})
            else:
                errors.append(f"nth_int:{line}")
        elif kind == "once":
            stmts.append({"kind": "once", "name": body})
        elif kind in ("before", "after"):
            # before:a>b means a before b
            if ">" in body:
                left, right = [x.strip() for x in body.split(">", 1)]
                stmts.append({"kind": kind, "left": left, "right": right})
            else:
                errors.append(f"order_shape:{line}")
        else:
            errors.append(f"unknown:{line}")
    if len(stmts) > 64:
        errors.append("limit:max_stmts_64")
    return {
        "schema": DSL_SCHEMA,
        "ok": len(errors) == 0,
        "statements": stmts,
        "errors": errors,
        "ready": False,
        "honesty": "DSL parse only — not schedule explore, not PASS.",
        "absent": ["interleaving_explore", "POR"],
    }


def check_order(
    program: dict[str, Any] | str,
    events: list[dict[str, Any]],
) -> dict[str, Any]:
    """Validate order constraints against a failpoint event log.

    events: [{name, call_index, fired}, ...] in time order.
    """
    prog = parse_order_program(program) if isinstance(program, str) else program
    if not prog.get("ok"):
        return {
            "schema": DSL_SCHEMA,
            "ok": False,
            "code": "dsl_parse",
            "errors": prog.get("errors"),
            "ready": False,
            "honesty": "DSL parse failed — not PASS.",
        }
    # first-fire index per name
    first_fire: dict[str, int] = {}
    fire_counts: dict[str, int] = {}
    for i, ev in enumerate(events):
        name = str(ev.get("name") or "")
        if not ev.get("fired"):
            continue
        fire_counts[name] = fire_counts.get(name, 0) + 1
        if name not in first_fire:
            first_fire[name] = i
    violations: list[dict[str, Any]] = []
    for st in prog.get("statements") or []:
        kind = st["kind"]
        if kind in ("before", "after"):
            left, right = st["left"], st["right"]
            if left not in first_fire or right not in first_fire:
                violations.append({"code": "missing_fire", "stmt": st})
                continue
            if kind == "before" and not (first_fire[left] < first_fire[right]):
                violations.append({"code": "order_before", "stmt": st})
            if kind == "after" and not (first_fire[left] > first_fire[right]):
                violations.append({"code": "order_after", "stmt": st})
        elif kind == "once":
            name = st["name"]
            if fire_counts.get(name, 0) != 1:
                violations.append(
                    {
                        "code": "once",
                        "name": name,
                        "fires": fire_counts.get(name, 0),
                    }
                )
        elif kind == "nth":
            name, n = st["name"], int(st["n"])
            if fire_counts.get(name, 0) < n:
                violations.append({"code": "nth_missing", "name": name, "n": n})
    return {
        "schema": DSL_SCHEMA,
        "ok": len(violations) == 0,
        "violations": violations,
        "statements": prog.get("statements"),
        "ready": False,
        "honesty": "Order check against observed fires — not explore, not PASS.",
        "absent": ["interleaving_explore", "POR"],
    }
