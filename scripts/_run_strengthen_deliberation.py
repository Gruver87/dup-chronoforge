#!/usr/bin/env python3
"""Real DeepSeek + Qwen Max: ChronoForge strengthen / UX / peer-gap audit."""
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
    "Ты — архитектор Deterministic Simulation Testing (DST) для агентных стеков. "
    "Отвечай по-русски, конкретно, без PASS/soak/48h. DUP Labs стиль: fail-closed, "
    "honesty, ready всегда false. Не предлагай L1/blockchain и не требуй внешний аудит."
)

USER = """
Продукт: dup-chronoforge v0.1.0 — локальный DST для agent stacks (Python).
Ядро сейчас: VirtualClock, SeedTree+Scheduler, Cassette record/replay/strict,
TraceLog+trace_hash, FaultInjector (timeout/dupe/drop/reorder), shrink ddmin
по effect.send мутанта, invariants (no_double_send/orphans/budget), boundary lint,
CLI run/replay/shrink/lint, built-in inbox agent.

ИЗВЕСТНЫЕ ДЫРЫ / РИСКИ (principal pre-scan):
1) Нет `doctor` — двойной прогон seed и отчёт первой дивергенции (есть у Hairspring).
2) Replay CLI слабый: не всегда грузит cassette/scenario из run-артефакта; seed из run.json криво.
3) Shrink работает на списке send-событий мутанта, а не на choice-sequence сида (не integrated shrinking).
4) Нет explore/fuzz по пространству seed (поиск падений).
5) Нет sim network / message mailbox / partition как first-class.
6) Нет crash/restart task fault.
7) Нет plain-language `explain` для новичка (почему упало).
8) Нет MCP сервера для агентов (peers: Hairspring MCP).
9) Docs EN-only; нет «для кого / не для кого», глоссария, PowerShell пути, beginners track.
10) VirtualClock.advance(1) в цикле — O(delay) медленно; нет peek_next.
11) Cassette не версионирует agent/code fingerprint в артефакте.
12) Нет единого failure bundle (seed+commit+trace+cassette+invariant+git).
13) Нет liveness / starvation / deadlock invariant beyond orphans.
14) Приоритет scheduler — rand при spawn; порядок ready heap (prio, seq) ок, но мало docs.
15) Нет localhost Honesty Console / HTML report (лёгкий).

PEERS (не клонировать, учиться дисциплине):
- Antithesis (коммерческий hypervisor) / OpenThesis
- Hairspring: doctor, shrink, replay bundle, MCP, backends honesty matrix
- faultline (Go DST), Moonpool (Rust), Moirae (TS)
- TigerBeetle VOPR: seed+commit bundle, virtual time, network/disk faults
- FoundationDB simulation testing
- Hypothesis/ddmin: shrink choice sequence, не склеенный trace

ЗАДАЧА:
1) PEER_MATRIX: таблица чего у peers есть / чего нет у ChronoForge (честно).
2) VULNS: уязвимости/дыры ядра (техн. + продукт + UX), severity high/med/low.
3) PURPOSE: для кого продукт, для кого НЕТ, 1-абзац миссии, anti-goals.
4) STRENGTHEN_PLAN: приоритетный план усиления на ОДНУ интенсивную сборку
   (must / should / later). Только реализуемое без hypervisor/KVM.
5) BEGINNER_PACK: что сделать, чтобы новичок за 5 минут понял и получил первый witness.
6) SPECIALIST_PACK: что нужно senior DST-инженеру (API stability, bundle schema, CI).
7) BUILD_SPEC: конкретные модули/команды/файлы docs для must-списка.

Формат строго с заголовками ## как выше.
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

    (OUT / f"deepseek_chronoforge_strengthen_{DATE}.md").write_text(
        f"# DeepSeek — ChronoForge strengthen\n\n**{ds_runner}**\n\n---\n\n{ds_text or '_empty_'}\n",
        encoding="utf-8",
    )
    (OUT / f"qwen_max_chronoforge_strengthen_{DATE}.md").write_text(
        f"# Qwen Max — ChronoForge strengthen\n\n**{qw_runner}**\n\n---\n\n{qw_text or '_empty_'}\n",
        encoding="utf-8",
    )
    (OUT / f"triple_chronoforge_strengthen_status_{DATE}.md").write_text(
        f"# Status\n\n- DeepSeek: `{ds_runner}` chars={len(ds_text)}\n"
        f"- Qwen Max: `{qw_runner}` chars={len(qw_text)}\n"
        f"Principal synthesizes must-list next. Not PASS.\n",
        encoding="utf-8",
    )
    print(ds_runner)
    print("deepseek_chars", len(ds_text))
    print(qw_runner)
    print("qwen_max_chars", len(qw_text))
    return 0 if ds_text and qw_text else 2


if __name__ == "__main__":
    raise SystemExit(main())
