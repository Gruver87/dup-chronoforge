"""Evidence / artifact secret scan lite — regex heuristics. Not a full DLP suite."""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any

SCAN_SCHEMA = "dup.chronoforge.secret_scan/1"

_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("aws_akid", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("github_pat", re.compile(r"ghp_[A-Za-z0-9]{20,}")),
    ("slack_token", re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}")),
    ("private_key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("generic_bearer", re.compile(r"(?i)bearer\s+[A-Za-z0-9\-._~+/]+=*")),
    ("dup_canary", re.compile(r"CF_CANARY_[A-Za-z0-9_]{8,}")),
]


def _entropy(s: str) -> float:
    if not s:
        return 0.0
    from collections import Counter

    c = Counter(s)
    n = len(s)
    return -sum((v / n) * math.log2(v / n) for v in c.values())


def scan_text(text: str, *, source: str = "inline") -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    for name, pat in _PATTERNS:
        for m in pat.finditer(text):
            hits.append(
                {
                    "rule": name,
                    "source": source,
                    "span": [m.start(), m.end()],
                    "preview": text[m.start() : min(m.end(), m.start() + 12)] + "…",
                }
            )
    # high-entropy quoted blobs (heuristic)
    for m in re.finditer(r"['\"]([A-Za-z0-9+/_-]{32,})['\"]", text):
        blob = m.group(1)
        if _entropy(blob) >= 4.2:
            hits.append(
                {
                    "rule": "high_entropy_string",
                    "source": source,
                    "span": [m.start(1), m.end(1)],
                    "preview": blob[:8] + "…",
                }
            )
    return hits


def scan_path(path: Path | str) -> dict[str, Any]:
    p = Path(path)
    hits: list[dict[str, Any]] = []
    if p.is_file():
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            return {
                "schema": SCAN_SCHEMA,
                "ok": False,
                "code": "read_error",
                "message": str(exc),
                "ready": False,
            }
        hits.extend(scan_text(text, source=str(p)))
    elif p.is_dir():
        for f in sorted(p.rglob("*")):
            if not f.is_file():
                continue
            if f.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".tar", ".zip"}:
                continue
            try:
                text = f.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            hits.extend(scan_text(text, source=str(f.relative_to(p))))
    else:
        return {
            "schema": SCAN_SCHEMA,
            "ok": False,
            "code": "missing",
            "message": str(p),
            "ready": False,
        }
    return {
        "schema": SCAN_SCHEMA,
        "ok": len(hits) == 0,
        "hits": hits,
        "hit_count": len(hits),
        "ready": False,
        "honesty": "Heuristic secret scan — not full DLP, not PASS. Hits block pack.",
    }
