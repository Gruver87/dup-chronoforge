"""Disk durability sim lite — in-process block device (not real fsync / not hypervisor).

Model: volatile cache + durable store. ``flush`` promotes cache→durable.
Crash mode ``drop_pending`` discards unflushed cache. reopen reads durable only.

ready=false. fidelity=model. Not journaling / FTL / O_DIRECT / mmap.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any

DISK_SCHEMA = "dup.chronoforge.disk_sim/1"
SECTOR = 4096


@dataclass
class SimBlockDevice:
    sectors: int = 64
    sector_size: int = SECTOR
    _durable: dict[int, bytes] = field(default_factory=dict)
    _cache: dict[int, bytes] = field(default_factory=dict)
    _acks: list[dict[str, Any]] = field(default_factory=list)

    def write(self, sector: int, data: bytes) -> None:
        if sector < 0 or sector >= self.sectors:
            raise ValueError(f"sector out of range: {sector}")
        blob = bytes(data)
        if len(blob) > self.sector_size:
            raise ValueError("write longer than sector")
        if len(blob) < self.sector_size:
            blob = blob + b"\x00" * (self.sector_size - len(blob))
        self._cache[sector] = blob
        self._acks.append({"op": "write", "sector": sector, "flushed": False})

    def flush(self) -> None:
        self._durable.update(self._cache)
        self._cache.clear()
        for a in self._acks:
            if not a.get("flushed"):
                a["flushed"] = True

    def read(self, sector: int) -> bytes:
        if sector in self._cache:
            return self._cache[sector]
        return self._durable.get(sector, b"\x00" * self.sector_size)

    def torn_unflushed(self, sector: int, *, keep_prefix: int) -> dict[str, Any]:
        """Torn-write lite: persist only prefix of unflushed sector; rest stays old durable.

        Forbidden after flush (fsync barrier) — raises if sector not in cache.
        keep_prefix in [0, sector_size]; remaining bytes = previous durable (or zeros).
        """
        if sector not in self._cache:
            raise ValueError("torn_after_fsync_forbidden: sector not in volatile cache")
        if keep_prefix < 0 or keep_prefix > self.sector_size:
            raise ValueError("keep_prefix out of range")
        new = self._cache[sector]
        old = self._durable.get(sector, b"\x00" * self.sector_size)
        torn = new[:keep_prefix] + old[keep_prefix:]
        self._durable[sector] = torn
        # drop cache entry — crash-equivalent for this sector
        del self._cache[sector]
        evt = {
            "op": "torn",
            "sector": sector,
            "keep_prefix": keep_prefix,
            "fidelity": "model",
        }
        self._acks.append(evt)
        return evt

    def crash(self, mode: str = "drop_pending") -> None:
        if mode == "drop_pending":
            self._cache.clear()
            for a in self._acks:
                if not a.get("flushed"):
                    a["lost_on_crash"] = True
        elif mode == "torn":
            # apply half-prefix torn to each unflushed sector, then drop rest
            for sector in list(self._cache):
                self.torn_unflushed(sector, keep_prefix=self.sector_size // 2)
            self._cache.clear()
        else:
            raise ValueError(
                f"unsupported crash mode: {mode} (lite: drop_pending|torn)"
            )

    def reopen(self) -> "SimBlockDevice":
        nxt = SimBlockDevice(sectors=self.sectors, sector_size=self.sector_size)
        nxt._durable = dict(self._durable)
        return nxt

    def digest(self) -> str:
        items = sorted((k, v.hex()) for k, v in self._durable.items())
        return hashlib.sha256(json.dumps(items, separators=(",", ":")).encode()).hexdigest()


def run_crash_reopen_scenario(
    *,
    writes: list[tuple[int, bytes]],
    flush_before_crash: bool,
    mode: str = "drop_pending",
    torn_keep_prefix: int | None = None,
) -> dict[str, Any]:
    """Write → optional flush → crash → reopen → compare expected durable bytes."""
    dev = SimBlockDevice()
    for sector, data in writes:
        dev.write(sector, data)
    if flush_before_crash:
        dev.flush()
    expected_durable = dict(dev._durable)
    unflushed_sectors = sorted(set(dev._cache) - set(dev._durable))
    torn_events: list[dict[str, Any]] = []
    sim_invariant_violations: list[dict[str, Any]] = []
    if mode == "torn" and flush_before_crash:
        # fsync barrier: attempting torn after flush must fail closed
        try:
            if writes:
                dev.torn_unflushed(writes[0][0], keep_prefix=torn_keep_prefix or 0)
            sim_invariant_violations.append(
                {"code": "torn_after_fsync_allowed", "message": "sim lied — torn after flush"}
            )
        except ValueError as exc:
            torn_events.append({"code": "fsync_barrier_ok", "detail": str(exc)})
        # still crash drop for consistency of reopen view
        dev.crash(mode="drop_pending")
    elif mode == "torn":
        keep = torn_keep_prefix if torn_keep_prefix is not None else SECTOR // 2
        for sector in list(unflushed_sectors):
            torn_events.append(dev.torn_unflushed(sector, keep_prefix=keep))
        dev._cache.clear()
    else:
        dev.crash(mode=mode)
    view = dev.reopen()
    violations: list[dict[str, Any]] = []
    for sector, data in expected_durable.items():
        got = view.read(sector)
        if got != data:
            violations.append(
                {
                    "code": "ack-durable-lost",
                    "sector": sector,
                    "expected_sha": hashlib.sha256(data).hexdigest()[:16],
                    "got_sha": hashlib.sha256(got).hexdigest()[:16],
                }
            )
    if mode == "drop_pending":
        zero = b"\x00" * SECTOR
        for sector in unflushed_sectors:
            got = view.read(sector)
            if got != zero and sector not in expected_durable:
                violations.append({"code": "unflushed-survived-crash", "sector": sector})
    if mode == "torn" and not flush_before_crash and torn_keep_prefix is not None:
        # durable should show prefix of new + suffix of old zeros
        for sector, data in writes:
            blob = data + b"\x00" * (SECTOR - len(data))
            blob = blob[:SECTOR]
            expected = blob[:torn_keep_prefix] + (b"\x00" * (SECTOR - torn_keep_prefix))
            got = view.read(sector)
            if got != expected:
                violations.append(
                    {
                        "code": "torn-prefix-mismatch",
                        "sector": sector,
                    }
                )
    ok = len(violations) == 0 and len(sim_invariant_violations) == 0
    return {
        "schema": DISK_SCHEMA,
        "ok": ok,
        "violations": violations,
        "sim_invariant_violations": sim_invariant_violations,
        "torn_events": torn_events,
        "flush_before_crash": flush_before_crash,
        "crash_mode": mode,
        "durable_digest": view.digest(),
        "fidelity": "model",
        "ready": False,
        "checked": ["write", "flush", "drop_pending", "reopen", "torn"],
        "not_modeled": [
            "bitflip",
            "misdirected",
            "lost_write",
            "reorder",
            "fs journaling",
            "SSD FTL",
            "O_DIRECT",
            "mmap",
            "real fsync",
            "dir_fsync",
            "rename_atomicity",
        ],
        "honesty": (
            "Sim durability observation — torn=sector prefix only; "
            "fsync barrier forbids torn after flush. Not PASS / not real-disk proof."
        ),
    }
