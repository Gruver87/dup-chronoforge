"""Virtual time — monotonic heap of timers; never wall-clock."""

from __future__ import annotations

import heapq
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass(order=True)
class _Timer:
    when: int
    seq: int
    name: str = field(compare=False)
    callback: Callable[[], None] = field(compare=False, repr=False)


class VirtualClock:
    """Monotonic virtual clock with deterministic timer ordering.

    Tie-break is (when, seq). Wall-clock is never consulted.
    """

    def __init__(self) -> None:
        self._now: int = 0
        self._seq: int = 0
        self._heap: list[_Timer] = []
        self._cancelled: set[str] = set()

    @property
    def now(self) -> int:
        return self._now

    def schedule(self, delay: int, name: str, callback: Callable[[], None]) -> str:
        if delay < 0:
            raise ValueError("delay must be >= 0")
        self._seq += 1
        when = self._now + int(delay)
        timer_id = f"{name}#{self._seq}"
        heapq.heappush(self._heap, _Timer(when, self._seq, timer_id, callback))
        return timer_id

    def cancel(self, timer_id: str) -> None:
        self._cancelled.add(timer_id)

    def advance(self, steps: int = 1) -> int:
        """Advance virtual time by ``steps`` units (or until next timer if heap empty)."""
        if steps < 0:
            raise ValueError("steps must be >= 0")
        target = self._now + int(steps)
        fired = 0
        while self._heap and self._heap[0].when <= target:
            timer = heapq.heappop(self._heap)
            self._now = timer.when
            if timer.name in self._cancelled:
                continue
            timer.callback()
            fired += 1
        self._now = target
        return fired

    def run_until_idle(self, max_ticks: int = 1_000_000) -> dict[str, Any]:
        """Drain all scheduled timers up to ``max_ticks`` virtual units from now."""
        start = self._now
        limit = start + max_ticks
        fired = 0
        while self._heap:
            nxt = self._heap[0].when
            if nxt > limit:
                break
            self._now = nxt
            timer = heapq.heappop(self._heap)
            if timer.name in self._cancelled:
                continue
            timer.callback()
            fired += 1
        return {
            "started_at": start,
            "ended_at": self._now,
            "fired": fired,
            "pending": len(self._heap),
        }

    def snapshot(self) -> dict[str, Any]:
        return {
            "now": self._now,
            "seq": self._seq,
            "pending": len(self._heap),
            "cancelled": len(self._cancelled),
        }
