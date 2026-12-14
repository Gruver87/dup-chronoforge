"""Invariants / properties checked against traces and effect ledgers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class InvariantResult:
    ok: bool
    invariant_id: str
    detail: str
    witness: dict[str, Any] | None = None


class Invariant:
    def __init__(
        self,
        invariant_id: str,
        check: Callable[[list[dict[str, Any]], dict[str, Any]], InvariantResult],
    ) -> None:
        self.invariant_id = invariant_id
        self.check = check

    def run(self, events: list[dict[str, Any]], world: dict[str, Any] | None = None) -> InvariantResult:
        return self.check(events, world or {})


def no_double_send() -> Invariant:
    def _check(events: list[dict[str, Any]], world: dict[str, Any]) -> InvariantResult:
        sent: dict[str, int] = {}
        for ev in events:
            if ev.get("kind") != "effect.send":
                continue
            key = str(ev.get("message_id") or ev.get("to") or "")
            sent[key] = sent.get(key, 0) + 1
            if sent[key] > 1:
                return InvariantResult(
                    False,
                    "no_double_send",
                    f"message sent more than once: {key}",
                    {"message_id": key, "count": sent[key], "event_i": ev.get("i")},
                )
        return InvariantResult(True, "no_double_send", "no duplicate sends observed")

    return Invariant("no_double_send", _check)


def no_orphan_tasks() -> Invariant:
    def _check(events: list[dict[str, Any]], world: dict[str, Any]) -> InvariantResult:
        spawned = {e.get("task_id") for e in events if e.get("kind") == "task.spawn"}
        done = {e.get("task_id") for e in events if e.get("kind") in ("task.done", "task.cancel")}
        orphans = sorted(str(x) for x in (spawned - done) if x)
        if orphans:
            return InvariantResult(
                False,
                "no_orphan_tasks",
                f"orphan tasks: {orphans}",
                {"orphans": orphans},
            )
        return InvariantResult(True, "no_orphan_tasks", "all spawned tasks closed")

    return Invariant("no_orphan_tasks", _check)


def budget_not_exceeded(max_tokens: int) -> Invariant:
    def _check(events: list[dict[str, Any]], world: dict[str, Any]) -> InvariantResult:
        used = 0
        for ev in events:
            if ev.get("kind") == "llm.call":
                used += int(ev.get("tokens") or 0)
        if used > max_tokens:
            return InvariantResult(
                False,
                "budget_not_exceeded",
                f"tokens {used} > budget {max_tokens}",
                {"used": used, "budget": max_tokens},
            )
        return InvariantResult(True, "budget_not_exceeded", f"tokens {used} within {max_tokens}")

    return Invariant("budget_not_exceeded", _check)


def no_starvation(window: int = 3) -> Invariant:
    """Fail if a task spawns and no progress (run/done) appears within ``window`` events after."""

    def _check(events: list[dict[str, Any]], world: dict[str, Any]) -> InvariantResult:
        for i, ev in enumerate(events):
            if ev.get("kind") != "task.spawn":
                continue
            tid = ev.get("task_id")
            progress = False
            for later in events[i + 1 : i + 1 + max(window, 1)]:
                if later.get("task_id") == tid and later.get("kind") in (
                    "task.done",
                    "effect.send",
                    "llm.call",
                ):
                    progress = True
                    break
                if later.get("kind") == "fault.crash" and later.get("task_id") == tid:
                    progress = True  # crash is an observed outcome
                    break
            if not progress:
                return InvariantResult(
                    False,
                    "no_starvation",
                    f"task {tid} made no progress within {window} events",
                    {"task_id": tid, "spawn_i": i},
                )
        return InvariantResult(True, "no_starvation", "no starvation window observed")

    return Invariant("no_starvation", _check)


def progress_or_quiescent() -> Invariant:
    """Fail if there are pending inbox messages but zero effect.send in the whole trace."""

    def _check(events: list[dict[str, Any]], world: dict[str, Any]) -> InvariantResult:
        inbox = list((world or {}).get("inbox") or [])
        sends = sum(1 for e in events if e.get("kind") == "effect.send")
        if inbox and sends == 0:
            return InvariantResult(
                False,
                "progress_or_quiescent",
                f"inbox left {inbox} with zero sends — stuck / no progress",
                {"inbox": inbox},
            )
        return InvariantResult(True, "progress_or_quiescent", "progress or empty inbox")

    return Invariant("progress_or_quiescent", _check)


REGISTRY: dict[str, Callable[..., Invariant]] = {
    "no_double_send": no_double_send,
    "no_orphan_tasks": no_orphan_tasks,
    "budget_not_exceeded": lambda: budget_not_exceeded(1000),
    "no_starvation": lambda: no_starvation(3),
    "progress_or_quiescent": progress_or_quiescent,
}


def get_invariant(name: str, **kwargs: Any) -> Invariant:
    if name == "budget_not_exceeded":
        return budget_not_exceeded(int(kwargs.get("max_tokens", 1000)))
    if name == "no_starvation":
        return no_starvation(int(kwargs.get("window", 3)))
    factory = REGISTRY.get(name)
    if factory is None:
        raise KeyError(f"unknown invariant: {name}")
    return factory()
