"""Generate single-file offline honesty.html from the honesty matrix."""

from __future__ import annotations

from pathlib import Path

from chronoforge import __version__
from chronoforge.accel import backend_info
from chronoforge.honesty import MATRIX

# Russian labels for the same MATRIX rows (order must match MATRIX).
_MATRIX_RU: list[dict[str, str]] = [
    {
        "layer": "виртуальное время",
        "modeled": "да — VirtualClock",
        "not_modeled": "wall-clock, NTP, sleep хоста",
    },
    {
        "layer": "планировщик",
        "modeled": "да — seeded cooperative tasks",
        "not_modeled": "OS threads, реальный preemption, multi-process races",
    },
    {
        "layer": "LLM / tools",
        "modeled": "да — cassettes record/replay/strict",
        "not_modeled": "живой провайдер без записи",
    },
    {
        "layer": "сеть",
        "modeled": "sim mailbox + partition; hybrid egress deny-by-default + allowlist + cassette",
        "not_modeled": "открытые сокеты, open redirect, fidelity CDN",
    },
    {
        "layer": "диск / FS",
        "modeled": "нет (отложено)",
        "not_modeled": "порядок fsync, corruption, partial writes, durability",
    },
    {
        "layer": "crash_restart",
        "modeled": "только решение о crash",
        "not_modeled": "restart-with-identity, durable recovery, SimFS",
    },
    {
        "layer": "rust accel",
        "modeled": "экспериментальный skeleton — не в default path",
        "not_modeled": "обязательный native wheel; нет py/rust parity gate",
    },
    {
        "layer": "vacuity",
        "modeled": "ledger на check_run + --strict",
        "not_modeled": "формальное покрытие всех antecedents",
    },
    {
        "layer": "hypervisor",
        "modeled": "нет",
        "not_modeled": "Antithesis/OpenThesis-class VM determinism",
    },
    {
        "layer": "security posture",
        "modeled": "никогда не заявляется",
        "not_modeled": "PASS / soak / audited / production-ready",
    },
]


def render_honesty_html(*, lang: str = "en") -> str:
    ru = lang.lower().startswith("ru")
    rows_src = _MATRIX_RU if ru else MATRIX
    if len(rows_src) != len(MATRIX):
        raise RuntimeError("honesty HTML RU matrix length drift")
    rows = "".join(
        f"<tr><td>{_esc(r['layer'])}</td><td>{_esc(r['modeled'])}</td>"
        f"<td>{_esc(r['not_modeled'])}</td></tr>"
        for r in rows_src
    )
    backend = backend_info()
    if ru:
        title = "ChronoForge честность — не PASS"
        banner = (
            f"<b>DUP ChronoForge v{_esc(__version__)}</b> — матрица честности. "
            "ready=false. Совпадение trace_hash ≠ PASS / ≠ soak / ≠ audited."
        )
        lead = (
            f"Офлайн single-file отчёт. Без внешних URL. Backend: {_esc(str(backend.get('backend')))}."
        )
        th = ("Слой", "Моделируем", "Не моделируем")
        foot = (
            "Hybrid net: по умолчанию <code>local</code> (egress запрещён). "
            "Opt-in <code>hybrid</code> + allowlist + cassette. "
            "Rust accel: optional skeleton в <code>crates/chronoforge_core</code> — Python эталон."
        )
        html_lang = "ru"
    else:
        title = "ChronoForge honesty — not PASS"
        banner = (
            f"<b>DUP ChronoForge v{_esc(__version__)}</b> — honesty matrix. "
            "ready=false. Matching trace_hash ≠ PASS / ≠ soak / ≠ audited."
        )
        lead = (
            f"Offline single-file report. No external URLs. Backend: {_esc(str(backend.get('backend')))}."
        )
        th = ("Layer", "Modeled", "Not modeled")
        foot = (
            "Hybrid net: default <code>local</code> (egress denied). "
            "Opt-in <code>hybrid</code> + allowlist + cassette. "
            "Rust accel: optional skeleton in <code>crates/chronoforge_core</code> — Python is reference."
        )
        html_lang = "en"
    return f"""<!DOCTYPE html>
<html lang="{html_lang}"><head><meta charset="utf-8"/>
<title>{_esc(title)}</title>
<style>
body{{font-family:Segoe UI,system-ui,sans-serif;background:#0e141b;color:#e7eef6;margin:2rem;}}
.banner{{background:#3a3218;border:1px solid #6b5a22;color:#f5e6b8;padding:0.8rem 1rem;border-radius:10px;}}
table{{border-collapse:collapse;width:100%;margin-top:1rem;font-size:0.9rem;}}
th,td{{border-bottom:1px solid #2c3a4a;padding:0.45rem 0.5rem;text-align:left;vertical-align:top;}}
.muted{{color:#8b9bb0;}}
</style></head><body>
<div class="banner">{banner}</div>
<p class="muted">{lead}</p>
<table>
<thead><tr><th>{_esc(th[0])}</th><th>{_esc(th[1])}</th><th>{_esc(th[2])}</th></tr></thead>
<tbody>{rows}</tbody>
</table>
<p class="muted">{foot}</p>
</body></html>
"""


def write_honesty_html(path: Path | str, *, lang: str = "en") -> Path:
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(render_honesty_html(lang=lang), encoding="utf-8")
    return dest


def _esc(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
