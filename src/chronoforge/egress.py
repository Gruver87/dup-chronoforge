"""Hybrid network policy — offline-first, opt-in egress, SSRF fail-closed."""

from __future__ import annotations

import hashlib
import ipaddress
import json
import socket
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


class NetMode(str, Enum):
    LOCAL = "local"  # default — no egress
    HYBRID = "hybrid"  # allowlist + cassette
    REPLAY = "replay"  # cassette only, never connect


class EgressDenied(RuntimeError):
    def __init__(self, reason: str, *, host: str | None = None) -> None:
        self.reason = reason
        self.host = host
        super().__init__(f"EgressDenied: {reason}" + (f" host={host}" if host else ""))


# Private / link-local / metadata — always deny (SSRF).
_BLOCKED_NETWORKS = [
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
]


def _host_blocked_literal(host: str) -> bool:
    h = host.strip("[]").lower()
    if h in {"localhost", "metadata.google.internal"}:
        return True
    try:
        ip = ipaddress.ip_address(h)
    except ValueError:
        return False
    return any(ip in net for net in _BLOCKED_NETWORKS)


@dataclass
class EgressPolicy:
    mode: NetMode = NetMode.LOCAL
    allowlist: list[str] = field(default_factory=list)
    denylist: list[str] = field(default_factory=list)
    cassette_path: Path | None = None
    allow_redirects: bool = False
    max_bytes: int = 1_048_576
    timeout_s: float = 5.0

    def policy_hash(self) -> str:
        blob = json.dumps(
            {
                "mode": self.mode.value,
                "allow": sorted(self.allowlist),
                "deny": sorted(self.denylist),
                "redirects": self.allow_redirects,
                "max_bytes": self.max_bytes,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(blob).hexdigest()

    def check_url(self, url: str) -> str:
        """Return hostname if allowed; else raise EgressDenied."""
        if self.mode == NetMode.LOCAL:
            raise EgressDenied("net=local")
        if self.mode == NetMode.REPLAY:
            raise EgressDenied("net=replay — use cassette only")
        # hybrid
        if not self.allowlist:
            raise EgressDenied("hybrid requires non-empty allowlist")
        if self.cassette_path is None:
            raise EgressDenied("no_cassette")
        parsed = urlparse(url)
        if parsed.scheme != "https":
            raise EgressDenied("scheme", host=parsed.hostname)
        host = (parsed.hostname or "").lower()
        if not host:
            raise EgressDenied("empty_host")
        if host in {d.lower() for d in self.denylist}:
            raise EgressDenied("denied", host=host)
        if _host_blocked_literal(host):
            raise EgressDenied("ssrf", host=host)
        allowed = {a.lower() for a in self.allowlist}
        if host not in allowed and not any(host.endswith("." + a) for a in allowed):
            raise EgressDenied("not_allowed", host=host)
        return host


@dataclass
class EgressCassette:
    path: Path
    policy_hash: str
    entries: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def load(cls, path: Path, policy_hash: str) -> "EgressCassette":
        if not path.exists():
            return cls(path=path, policy_hash=policy_hash, entries={})
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(
            path=path,
            policy_hash=str(data.get("policy_hash") or policy_hash),
            entries=dict(data.get("entries") or {}),
        )

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema": "dup.chronoforge.egress_cassette/1",
            "policy_hash": self.policy_hash,
            "entries": self.entries,
            "honesty": "Egress cassette is live observation when recorded — not PASS.",
        }
        self.path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    def key(self, method: str, url: str, body: bytes | None = None) -> str:
        h = hashlib.sha256()
        h.update(method.upper().encode())
        h.update(b"\0")
        h.update(url.encode())
        h.update(b"\0")
        h.update(body or b"")
        return h.hexdigest()

    def get(self, method: str, url: str, body: bytes | None = None) -> Any | None:
        return self.entries.get(self.key(method, url, body))

    def put(self, method: str, url: str, response: Any, body: bytes | None = None) -> None:
        self.entries[self.key(method, url, body)] = response


class OfflineGuard:
    """Patch ``socket.socket.connect`` to deny unless explicitly disabled."""

    def __init__(self) -> None:
        self._orig = socket.socket.connect
        self._active = False
        self.blocks = 0

    def enable(self) -> None:
        if self._active:
            return
        guard = self

        def _blocked(self_sock: socket.socket, address: Any) -> None:  # noqa: ANN401
            guard.blocks += 1
            raise EgressDenied("offline_guard", host=str(address))

        socket.socket.connect = _blocked  # type: ignore[method-assign]
        self._active = True

    def disable(self) -> None:
        if not self._active:
            return
        socket.socket.connect = self._orig  # type: ignore[method-assign]
        self._active = False

    def __enter__(self) -> "OfflineGuard":
        self.enable()
        return self

    def __exit__(self, *args: Any) -> None:
        self.disable()


def parse_net_mode(raw: str | None) -> NetMode:
    if not raw:
        return NetMode.LOCAL
    try:
        return NetMode(raw.lower())
    except ValueError as exc:
        raise SystemExit(f"bad --net={raw}; use local|hybrid|replay") from exc


def resolve_host_ips(host: str) -> list[str]:
    """Best-effort DNS resolve for IP-at-connect pin lite (not a sandbox)."""
    infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    ips: list[str] = []
    for info in infos:
        addr = info[4][0]
        if addr not in ips:
            ips.append(addr)
    return ips


def pin_host(
    host: str,
    *,
    pinned: dict[str, list[str]] | None = None,
    resolve: bool = True,
) -> dict[str, Any]:
    """Record or compare resolved IPs for a host.

    When ``pinned`` contains host → require equality with current resolve.
    When absent and resolve=True → return new pin map entry.
    """
    h = host.lower().strip(".")
    if _host_blocked_literal(h):
        raise EgressDenied("ssrf", host=h)
    current = resolve_host_ips(h) if resolve else []
    # refuse private/link-local resolved targets (SSRF)
    for ip in current:
        if _host_blocked_literal(ip):
            raise EgressDenied("ssrf_resolved", host=ip)
    store = dict(pinned or {})
    if h in store:
        expected = list(store[h])
        if sorted(expected) != sorted(current):
            return {
                "ok": False,
                "code": "ip_pin_drift",
                "host": h,
                "expected_ips": expected,
                "actual_ips": current,
                "ready": False,
                "honesty": (
                    "IP-at-connect pin drift (DNS rebinding class) — observation only, "
                    "not sandbox containment, not PASS."
                ),
                "enforcement_scope": "sim_transport+pin_compare, not a sandbox",
            }
        return {
            "ok": True,
            "host": h,
            "ips": current,
            "ready": False,
            "honesty": "IP pin matched — not TLS/SPKI pin, not PASS.",
        }
    store[h] = current
    return {
        "ok": True,
        "host": h,
        "ips": current,
        "pin_map": store,
        "ready": False,
        "honesty": "New IP pin recorded — lite resolve only, not PASS.",
        "not_claimed": ["tls_spki_pin", "network_namespace", "subprocess_containment"],
    }


def compare_pin_maps(
    expected: dict[str, list[str]],
    actual: dict[str, list[str]],
) -> dict[str, Any]:
    """Offline pin compare (no DNS) — for cassettes / unit tests."""
    drifts: list[dict[str, Any]] = []
    for host, exp_ips in sorted(expected.items()):
        got = list(actual.get(host) or [])
        if sorted(exp_ips) != sorted(got):
            drifts.append(
                {
                    "host": host,
                    "expected_ips": list(exp_ips),
                    "actual_ips": got,
                    "code": "ip_pin_drift",
                }
            )
    return {
        "ok": len(drifts) == 0,
        "drifts": drifts,
        "ready": False,
        "honesty": (
            "Pin-map compare only — not TLS/SPKI, not sandbox, not PASS."
        ),
        "enforcement_scope": "sim_transport+pin_compare, not a sandbox",
    }
