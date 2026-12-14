"""Optional Rust acceleration — Python reference is the source of truth."""

from __future__ import annotations

import hashlib
from typing import Any

_RUST = None
_RUST_ERR: str | None = None

try:
    import chronoforge_core as _RUST  # type: ignore
except Exception as exc:  # noqa: BLE001
    _RUST_ERR = f"{type(exc).__name__}: {exc}"
    _RUST = None


def backend_info() -> dict[str, Any]:
    if _RUST is not None:
        abi = getattr(_RUST, "__abi_version__", getattr(_RUST, "abi_version", lambda: 0))
        abi_v = abi() if callable(abi) else abi
        return {
            "backend": "rust",
            "abi_version": abi_v,
            "available": True,
            "ready": False,
            "honesty": "Rust accel is optional speed — parity required; not PASS.",
        }
    return {
        "backend": "python",
        "abi_version": 0,
        "available": False,
        "error": _RUST_ERR,
        "ready": False,
        "honesty": "Python reference backend active. Optional Rust crate not loaded.",
    }


def blake3_or_sha256(data: bytes) -> str:
    """Prefer Rust blake3 if exposed; else SHA-256 (documented divergence for accel-only paths)."""
    if _RUST is not None and hasattr(_RUST, "blake3_hex"):
        return str(_RUST.blake3_hex(data))
    return hashlib.sha256(data).hexdigest()


def seed_mix(seed: int, label: str) -> int:
    """Deterministic mix used by explore/accel parity tests."""
    if _RUST is not None and hasattr(_RUST, "seed_mix"):
        return int(_RUST.seed_mix(seed, label))
    material = f"{seed}:{label}".encode("utf-8")
    return int.from_bytes(hashlib.sha256(material).digest()[:8], "big")
