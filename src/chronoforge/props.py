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


REGISTRY: dict[str, Callable[..., Invariant]] = {
    "no_double_send": no_double_send,
    "no_orphan_tasks": no_orphan_tasks,
    "budget_not_exceeded": lambda: budget_not_exceeded(1000),
}


def get_invariant(name: str, **kwargs: Any) -> Invariant:
    if name == "budget_not_exceeded":
        return budget_not_exceeded(int(kwargs.get("max_tokens", 1000)))
    factory = REGISTRY.get(name)
    if factory is None:
        raise KeyError(f"unknown invariant: {name}")
    return factory()
