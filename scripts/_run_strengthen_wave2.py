#!/usr/bin/env python3
"""Wave 2: DeepSeek + Qwen Max — missed gaps, Rust speed, hybrid local/network."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/deliberation"
DATE = "2026-12-14"

SYSTEM = (
    "Ты — архитектор DST для агентных стеков (DUP ChronoForge). "
    "Отвечай по-русски. Без PASS/soak/48h. Fail-closed, ready=false. "
    "Без L1/blockchain и без обязательного внешнего аудита."
)

USER = """
Контекст: dup-chronoforge только что усилился до v0.1.1 и залит.
Уже есть: VirtualClock+peek_next, SeedTree+Scheduler, Cassette, Trace+hash,
Faults (timeout/dupe/drop/reorder/crash), SimNetwork mailbox+partition,
doctor, bundle+fingerprint, explore, explain EN/RU, honesty matrix,
beginner docs, shrink send-witness, lint, CLI.

ЕЩЁ НЕ СДЕЛАНО / ВОЗМОЖНЫЕ ПРОПУСКИ (wave1 deferred):
- MCP server
- HTML honesty console
- Integrated shrink по choice-sequence (сейчас send-list ddmin)
- Disk faults
- Full liveness/starvation invariants
- PyO3/Rust acceleration
- Hybrid network: offline-first + optional egress

НОВАЯ УСТАНОВКА ПОЛЬЗОВАТЕЛЯ:
1) Прогнать снова peers/дыры — что упустили после 0.1.1.
2) Где нужна скорость — можно Rust (PyO3/maturin), без ломки pip install-e .
3) Если нужен выход в сеть — ГИБРИД: по умолчанию локально (cassettes/sim),
   явный opt-in egress с fail-closed политикой (deny-by-default), запись
   в cassette, doctor/replay без сети.

PEERS (дисциплина): Hairspring (MCP/doctor/backends), VOPR (seed+commit),
faultline/Moonpool/Moirae, OpenThesis, FoundationDB sim.

ЗАДАЧА — строго заголовки:
## MISSED_AFTER_011
что всё ещё дырявое после 0.1.1 (severity high/med/low)
## RUST_PLAN
какие модули вынести в Rust (и почему), API границы Python↔Rust,
минимальный crate для одной сборки, что ОСТАВИТЬ в Python
## HYBRID_NET
дизайн offline-first + opt-in egress: режимы, CLI флаги, политика,
cassette binding, безопасность (SSRF/allowlist?), honesty wording
## UX_GAPS
мелочи для новичка и специалиста, которые ещё не закрыты
## MUST_WAVE2
приоритетный must на одну интенсивную сборку (реалистично)
## BUILD_SPEC
конкретные файлы/команды/тесты для MUST_WAVE2
## LATER
что сознательно отложить
"""


def _post_json(url: str, payload: dict, headers: dict, timeout: float = 360.0) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def call_deepseek() -> tuple[str, str]:
    key = (os.environ.get("DUP_LLM_API_KEY") or os.environ.get("DEEPSEEK_API_KEY") or "").strip()
    if not key:
        return "", "FAIL: no DUP_LLM_API_KEY"
    base = (os.environ.get("DUP_LLM_BASE_URL") or "https://api.deepseek.com/v1").rstrip("/")
    model = os.environ.get("DUP_LLM_MODEL") or "deepseek-chat"
    try:
        body = _post_json(
            f"{base}/chat/completions",
            {
                "model": model,
                "temperature": 0.35,
                "messages": [
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": USER},
                ],
            },
            {"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            timeout=360.0,
        )
    except Exception as exc:  # noqa: BLE001
        return "", f"FAIL: {type(exc).__name__}: {exc}"
    text = (((body.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()
    return text, f"Runner: {model} @ {base}"


def call_qwen_max() -> tuple[str, str]:
    key = (os.environ.get("DASHSCOPE_API_KEY") or os.environ.get("OPENAI_API_KEY") or "").strip()
    if not key:
        return "", "FAIL: no DASHSCOPE_API_KEY"
    base = (
        os.environ.get("OPENAI_BASE_URL")
        or os.environ.get("DASHSCOPE_BASE_URL")
        or "https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1"
    ).rstrip("/")
    model = os.environ.get("OPENAI_MODEL") or os.environ.get("DASHSCOPE_MODEL") or "qwen4-max"
    try:
        body = _post_json(
            f"{base}/chat/completions",
            {
                "model": model,
                "temperature": 0.35,
                "messages": [
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": USER},
                ],
            },
            {"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            timeout=360.0,
        )
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:400]
        return "", f"FAIL: HTTP {exc.code} ({detail[:160]})"
    except Exception as exc:  # noqa: BLE001
        return "", f"FAIL: {type(exc).__name__}: {exc}"
    msg = ((body.get("choices") or [{}])[0].get("message") or {})
    text = (msg.get("content") or msg.get("reasoning_content") or "").strip()
    return text, f"Runner: {model} @ {base}"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        fut_ds = pool.submit(call_deepseek)
        fut_qw = pool.submit(call_qwen_max)
        ds_text, ds_runner = fut_ds.result()
        qw_text, qw_runner = fut_qw.result()

    (OUT / f"deepseek_chronoforge_wave2_{DATE}.md").write_text(
        f"# DeepSeek — ChronoForge wave2\n\n**{ds_runner}**\n\n---\n\n{ds_text or '_empty_'}\n",
        encoding="utf-8",
    )
    (OUT / f"qwen_max_chronoforge_wave2_{DATE}.md").write_text(
        f"# Qwen Max — ChronoForge wave2\n\n**{qw_runner}**\n\n---\n\n{qw_text or '_empty_'}\n",
        encoding="utf-8",
    )
    (OUT / f"triple_chronoforge_wave2_status_{DATE}.md").write_text(
        f"# Wave2 status\n\n- DeepSeek: `{ds_runner}` chars={len(ds_text)}\n"
        f"- Qwen Max: `{qw_runner}` chars={len(qw_text)}\n",
        encoding="utf-8",
    )
    print(ds_runner)
    print("deepseek_chars", len(ds_text))
    print(qw_runner)
    print("qwen_max_chars", len(qw_text))
    return 0 if ds_text and qw_text else 2


if __name__ == "__main__":
    raise SystemExit(main())
