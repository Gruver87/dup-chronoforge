"""Generate single-file offline honesty.html from the honesty matrix."""

from __future__ import annotations

from pathlib import Path

from chronoforge import __version__
from chronoforge.accel import backend_info
from chronoforge.honesty import MATRIX


def render_honesty_html() -> str:
    rows = "".join(
        f"<tr><td>{_esc(r['layer'])}</td><td>{_esc(r['modeled'])}</td>"
        f"<td>{_esc(r['not_modeled'])}</td></tr>"
        for r in MATRIX
    )
    backend = backend_info()
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/>
<title>ChronoForge honesty — not PASS</title>
<style>
body{{font-family:Segoe UI,system-ui,sans-serif;background:#0e141b;color:#e7eef6;margin:2rem;}}
.banner{{background:#3a3218;border:1px solid #6b5a22;color:#f5e6b8;padding:0.8rem 1rem;border-radius:10px;}}
table{{border-collapse:collapse;width:100%;margin-top:1rem;font-size:0.9rem;}}
th,td{{border-bottom:1px solid #2c3a4a;padding:0.45rem 0.5rem;text-align:left;vertical-align:top;}}
.muted{{color:#8b9bb0;}}
</style></head><body>
<div class="banner"><b>DUP ChronoForge v{__version__}</b> — honesty matrix.
ready=false. Matching trace_hash ≠ PASS / ≠ soak / ≠ audited.</div>
<p class="muted">Offline single-file report. No external URLs. Backend: {_esc(str(backend.get('backend')))}.</p>
<table>
<thead><tr><th>Layer</th><th>Modeled</th><th>Not modeled</th></tr></thead>
<tbody>{rows}</tbody>
</table>
<p class="muted">Hybrid net: default <code>local</code> (egress denied). Opt-in <code>hybrid</code> + allowlist + cassette.
Rust accel: optional skeleton in <code>crates/chronoforge_core</code> — Python is reference.</p>
</body></html>
"""


def write_honesty_html(path: Path | str) -> Path:
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(render_honesty_html(), encoding="utf-8")
    return dest


def _esc(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
