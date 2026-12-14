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

    def peek_next(self) -> int | None:
        """Next live timer deadline, or None."""
        while self._heap:
            top = self._heap[0]
            if top.name in self._cancelled:
                heapq.heappop(self._heap)
                continue
            return top.when
        return None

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
        """Advance virtual time by ``steps`` units, firing due timers (O(k log n))."""
        if steps < 0:
            raise ValueError("steps must be >= 0")
        return self.advance_to(self._now + int(steps))

    def advance_to(self, target: int) -> int:
        """Jump clock to ``target`` (must be >= now), firing all due timers."""
        if target < self._now:
            raise ValueError("cannot move clock backwards")
        fired = 0
        while self._heap:
            top = self._heap[0]
            if top.name in self._cancelled:
                heapq.heappop(self._heap)
                continue
            if top.when > target:
                break
            timer = heapq.heappop(self._heap)
            self._now = timer.when
            if timer.name in self._cancelled:
                continue
            timer.callback()
            fired += 1
        self._now = target
        return fired

    def advance_to_next(self) -> int | None:
        """Jump to next timer; return fired count, or None if idle."""
        nxt = self.peek_next()
        if nxt is None:
            return None
        return self.advance_to(nxt)

    def run_until_idle(self, max_ticks: int = 1_000_000) -> dict[str, Any]:
        """Drain timers until idle or ``max_ticks`` virtual units from start."""
        start = self._now
        limit = start + max_ticks
        fired = 0
        while True:
            nxt = self.peek_next()
            if nxt is None or nxt > limit:
                break
            fired += self.advance_to(nxt) or 0
        return {
            "started_at": start,
            "ended_at": self._now,
            "fired": fired,
            "pending": len([t for t in self._heap if t.name not in self._cancelled]),
        }

    def snapshot(self) -> dict[str, Any]:
        pending = sum(1 for t in self._heap if t.name not in self._cancelled)
        return {
            "now": self._now,
            "seq": self._seq,
            "pending": pending,
            "cancelled": len(self._cancelled),
            "next": self.peek_next(),
        }
