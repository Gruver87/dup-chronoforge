"""Simulated mailbox / partition — first-class agent messaging (not real sockets)."""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Any, Callable

from chronoforge.sched import SeedTree


@dataclass
class Envelope:
    msg_id: str
    src: str
    dst: str
    payload: Any
    vt_enqueued: int = 0


@dataclass
class SimNetwork:
    """In-process mailboxes with optional partitions and seeded delivery order."""

    seeds: SeedTree
    clock_now: Callable[[], int] = field(default=lambda: 0)
    _boxes: dict[str, deque[Envelope]] = field(default_factory=lambda: defaultdict(deque))
    _partitions: set[tuple[str, str]] = field(default_factory=set)
    _log: list[dict[str, Any]] = field(default_factory=list)
    _seq: int = 0

    def partition(self, a: str, b: str) -> None:
        self._partitions.add((a, b))
        self._partitions.add((b, a))
        self._log.append({"kind": "net.partition", "a": a, "b": b})

    def heal(self, a: str, b: str) -> None:
        self._partitions.discard((a, b))
        self._partitions.discard((b, a))
        self._log.append({"kind": "net.heal", "a": a, "b": b})

    def is_partitioned(self, src: str, dst: str) -> bool:
        return (src, dst) in self._partitions

    def send(self, src: str, dst: str, payload: Any, *, msg_id: str | None = None) -> str | None:
        self._seq += 1
        mid = msg_id or f"m{self._seq}"
        if self.is_partitioned(src, dst):
            self._log.append(
                {"kind": "net.drop_partition", "msg_id": mid, "src": src, "dst": dst}
            )
            return None
        env = Envelope(mid, src, dst, payload, vt_enqueued=int(self.clock_now()))
        self._boxes[dst].append(env)
        self._log.append({"kind": "net.send", "msg_id": mid, "src": src, "dst": dst})
        return mid

    def recv(self, node: str) -> Envelope | None:
        box = self._boxes.get(node)
        if not box:
            return None
        # Deterministic optional reorder: rotate by seeded amount when len>1
        if len(box) > 1:
            rot = self.seeds.rand_int("net", "recv", node, self._seq, lo=0, hi=len(box) - 1)
            box.rotate(-rot)
        env = box.popleft()
        self._log.append({"kind": "net.recv", "msg_id": env.msg_id, "node": node})
        return env

    def pending(self, node: str) -> int:
        return len(self._boxes.get(node) or ())

    @property
    def log(self) -> list[dict[str, Any]]:
        return list(self._log)
