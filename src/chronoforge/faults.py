"""Fault injection as scheduler decisions — not random theatre."""

from __future__ import annotations

from typing import Any

from chronoforge.sched import SeedTree


class FaultInjector:
    """Decide faults from SeedTree labels — fully reproducible."""

    def __init__(self, seeds: SeedTree, profile: dict[str, float] | None = None) -> None:
        self.seeds = seeds
        # probabilities in [0,1] sampled as threshold against derive%1000 / 1000
        self.profile = {
            "timeout": float((profile or {}).get("timeout", 0.0)),
            "dupe": float((profile or {}).get("dupe", 0.0)),
            "drop": float((profile or {}).get("drop", 0.0)),
            "reorder": float((profile or {}).get("reorder", 0.0)),
            "crash": float((profile or {}).get("crash", 0.0)),
        }
        self._log: list[dict[str, Any]] = []

    def _hit(self, kind: str, *labels: str | int) -> bool:
        p = self.profile.get(kind, 0.0)
        if p <= 0:
            return False
        roll = self.seeds.rand_int("fault", kind, *labels, lo=0, hi=999) / 1000.0
        hit = roll < p
        if hit:
            self._log.append({"kind": kind, "labels": [str(x) for x in labels], "roll": roll})
        return hit

    def maybe_timeout(self, call_id: str) -> bool:
        return self._hit("timeout", call_id)

    def maybe_dupe(self, call_id: str) -> bool:
        return self._hit("dupe", call_id)

    def maybe_drop(self, call_id: str) -> bool:
        return self._hit("drop", call_id)

    def maybe_reorder_delay(self, call_id: str, base: int = 0) -> int:
        if not self._hit("reorder", call_id):
            return base
        extra = self.seeds.rand_int("fault", "reorder_amt", call_id, lo=1, hi=5)
        return base + extra

    def maybe_crash(self, task_id: str) -> bool:
        """Seeded crash decision for a task (caller must restart / orphan explicitly)."""
        return self._hit("crash", task_id)

    @property
    def log(self) -> list[dict[str, Any]]:
        return list(self._log)
