"""Unified choice log + hierarchical-ish ddmin over choice indices."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from chronoforge.shrink import shrink_decisions


@dataclass
class Choice:
    kind: str
    value: int | str | bool
    label: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {"kind": self.kind, "value": self.value, "label": self.label}


@dataclass
class ChoiceLog:
    choices: list[Choice] = field(default_factory=list)

    def append(self, kind: str, value: int | str | bool, label: str = "") -> None:
        self.choices.append(Choice(kind=kind, value=value, label=label))

    def encode(self) -> list[dict[str, Any]]:
        return [c.as_dict() for c in self.choices]

    def save(self, path: Path | str) -> Path:
        dest = Path(path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(
            json.dumps(
                {
                    "schema": "dup.chronoforge.choice_log/1",
                    "choices": self.encode(),
                    "honesty": "Choice log is the shrink surface — not PASS.",
                },
                indent=2,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
        return dest

    @classmethod
    def load(cls, path: Path | str) -> "ChoiceLog":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        log = cls()
        for row in data.get("choices") or []:
            log.append(str(row.get("kind")), row.get("value"), str(row.get("label") or ""))
        return log


def choices_from_decisions(decisions: list[dict[str, Any]]) -> ChoiceLog:
    """Project scheduler decisions into a ChoiceLog for shrinking."""
    log = ChoiceLog()
    for d in decisions:
        kind = str(d.get("kind") or "decision")
        if kind == "spawn":
            log.append("spawn_prio", int(d.get("priority") or 0), str(d.get("task_id") or ""))
            log.append("spawn_delay", int(d.get("delay") or 0), str(d.get("task_id") or ""))
        elif kind == "sleep":
            log.append("sleep", int(d.get("delay") or 0), str(d.get("task_id") or ""))
        elif kind == "run":
            log.append("run", int(d.get("step") or 0), str(d.get("task_id") or ""))
        elif kind == "advance":
            log.append("advance", int(d.get("to") or 0) - int(d.get("from") or 0), "vt")
        else:
            log.append(kind, int(d.get("step") or 0), "")
    return log


def shrink_choice_log(
    log: ChoiceLog,
    still_fails: Callable[[ChoiceLog], bool],
) -> dict[str, Any]:
    """Ddmin over choice list; predicate receives a ChoiceLog subset."""

    as_dicts = log.encode()

    def pred(subset: list[dict[str, Any]]) -> bool:
        candidate = ChoiceLog()
        for row in subset:
            candidate.append(str(row["kind"]), row["value"], str(row.get("label") or ""))
        return still_fails(candidate)

    if not pred(as_dicts):
        return {"shrunk": False, "reason": "original does not fail", "ready": False}

    minimized = shrink_decisions(as_dicts, pred)
    out = ChoiceLog()
    for row in minimized:
        out.append(str(row["kind"]), row["value"], str(row.get("label") or ""))
    return {
        "shrunk": True,
        "original": len(as_dicts),
        "minimized": len(minimized),
        "choices": out.encode(),
        "ready": False,
        "honesty": "Minimized choice witness — not PASS.",
    }
