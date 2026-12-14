"""Seeded cooperative scheduler for agent tasks."""

from __future__ import annotations

import hashlib
import heapq
from dataclasses import dataclass, field
from typing import Any, Callable

from chronoforge.vtime import VirtualClock


def _u64(seed_bytes: bytes) -> int:
    return int.from_bytes(seed_bytes[:8], "big")


class SeedTree:
    """Deterministic derived seeds: parent + label → child."""

    def __init__(self, root: int | str) -> None:
        if isinstance(root, str):
            root_i = _u64(hashlib.sha256(root.encode("utf-8")).digest())
        else:
            root_i = int(root) & ((1 << 64) - 1)
        self._root = root_i
        self._cache: dict[str, int] = {"": root_i}

    @property
    def root(self) -> int:
        return self._root

    def derive(self, *labels: str | int) -> int:
        path = "/".join(str(x) for x in labels)
        if path in self._cache:
            return self._cache[path]
        parent_path = "/".join(str(x) for x in labels[:-1]) if labels else ""
        parent = self.derive(*labels[:-1]) if labels else self._root
        if parent_path not in self._cache and labels[:-1]:
            self.derive(*labels[:-1])
        material = f"{parent}:{labels[-1] if labels else ''}".encode("utf-8")
        child = _u64(hashlib.sha256(material).digest())
        self._cache[path] = child
        return child

    def rand_int(self, *labels: str | int, lo: int = 0, hi: int = 10**9) -> int:
        if hi < lo:
            raise ValueError("hi < lo")
        span = hi - lo + 1
        return lo + (self.derive(*labels) % span)


@dataclass(order=True)
class _Ready:
    priority: int
    seq: int
    task_id: str = field(compare=False)


@dataclass
class Task:
    task_id: str
    run: Callable[["Scheduler", "Task"], None]
    priority: int = 100
    wake_at: int | None = None
    meta: dict[str, Any] = field(default_factory=dict)
    done: bool = False
    cancelled: bool = False


class Scheduler:
    """Cooperative seeded scheduler over a VirtualClock."""

    def __init__(self, clock: VirtualClock, seed: int | str) -> None:
        self.clock = clock
        self.seeds = SeedTree(seed)
        self._seq = 0
        self._tasks: dict[str, Task] = {}
        self._ready: list[_Ready] = []
        self._decisions: list[dict[str, Any]] = []
        self._step = 0

    @property
    def decisions(self) -> list[dict[str, Any]]:
        return list(self._decisions)

    def spawn(
        self,
        task_id: str,
        run: Callable[[Scheduler, Task], None],
        *,
        priority: int | None = None,
        delay: int = 0,
        meta: dict[str, Any] | None = None,
    ) -> str:
        if task_id in self._tasks and not self._tasks[task_id].done:
            raise ValueError(f"task already active: {task_id}")
        if priority is None:
            priority = self.seeds.rand_int("prio", task_id, lo=1, hi=200)
        self._seq += 1
        task = Task(
            task_id=task_id,
            run=run,
            priority=int(priority),
            wake_at=self.clock.now + int(delay),
            meta=dict(meta or {}),
        )
        self._tasks[task_id] = task
        if delay <= 0:
            heapq.heappush(self._ready, _Ready(task.priority, self._seq, task_id))
        else:
            tid = task_id

            def _wake() -> None:
                t = self._tasks.get(tid)
                if t is None or t.done or t.cancelled:
                    return
                self._seq += 1
                heapq.heappush(self._ready, _Ready(t.priority, self._seq, tid))

            self.clock.schedule(delay, f"wake:{task_id}", _wake)
        self._decisions.append(
            {
                "kind": "spawn",
                "task_id": task_id,
                "priority": task.priority,
                "delay": delay,
                "vt": self.clock.now,
                "step": self._step,
            }
        )
        return task_id

    def cancel(self, task_id: str) -> None:
        task = self._tasks.get(task_id)
        if task is None:
            return
        task.cancelled = True
        self._decisions.append(
            {"kind": "cancel", "task_id": task_id, "vt": self.clock.now, "step": self._step}
        )

    def sleep(self, task: Task, delay: int, resume: Callable[[Scheduler, Task], None]) -> None:
        """Replace task body with delayed resume."""
        task.run = resume
        task.wake_at = self.clock.now + int(delay)
        tid = task.task_id

        def _wake() -> None:
            t = self._tasks.get(tid)
            if t is None or t.done or t.cancelled:
                return
            self._seq += 1
            heapq.heappush(self._ready, _Ready(t.priority, self._seq, tid))

        self.clock.schedule(delay, f"sleep:{tid}:{self._seq}", _wake)
        self._decisions.append(
            {
                "kind": "sleep",
                "task_id": tid,
                "delay": delay,
                "vt": self.clock.now,
                "step": self._step,
            }
        )

    def step_once(self) -> dict[str, Any] | None:
        """Run one ready task. Advances clock if nothing ready but timers pending."""
        if not self._ready:
            if self.clock.snapshot()["pending"] == 0:
                return None
            # Advance to next timer by running a tiny advance loop via run_until one fire
            before = self.clock.now
            # Peek: advance large enough; VirtualClock doesn't expose peek — advance 1 repeatedly capped
            # Use run_until_idle with small budget by scheduling nothing — instead advance in chunks
            fired = 0
            for _ in range(10_000):
                if self._ready:
                    break
                pending = self.clock.snapshot()["pending"]
                if pending == 0:
                    break
                fired += self.clock.advance(1)
            if not self._ready:
                return None
            self._decisions.append(
                {
                    "kind": "advance",
                    "from": before,
                    "to": self.clock.now,
                    "fired": fired,
                    "step": self._step,
                }
            )

        item = heapq.heappop(self._ready)
        task = self._tasks.get(item.task_id)
        if task is None or task.done or task.cancelled:
            return self.step_once()

        self._step += 1
        decision = {
            "kind": "run",
            "task_id": task.task_id,
            "priority": task.priority,
            "vt": self.clock.now,
            "step": self._step,
        }
        self._decisions.append(decision)
        task.run(self, task)
        return decision

    def run(self, max_steps: int = 10_000) -> dict[str, Any]:
        ran = 0
        while ran < max_steps:
            d = self.step_once()
            if d is None:
                break
            if d.get("kind") == "run":
                ran += 1
        return {
            "steps": ran,
            "vt": self.clock.now,
            "decisions": len(self._decisions),
            "active": sum(1 for t in self._tasks.values() if not t.done and not t.cancelled),
            "seed": self.seeds.root,
        }

    def mark_done(self, task: Task) -> None:
        task.done = True
        self._decisions.append(
            {"kind": "done", "task_id": task.task_id, "vt": self.clock.now, "step": self._step}
        )
