#!/usr/bin/env python3
"""Wave14: real DeepSeek + Qwen Max — ChronoForge peer/gap/UX strengthen audit."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/deliberation"
DATE = "2026-12-15"
WAVE = "wave14"

SYSTEM = (
    "Ты — архитектор Deterministic Simulation Testing (DST) для агентных стеков. "
    "Отвечай по-русски, конкретно, без PASS/soak/48h/production-ready. "
    "DUP Labs стиль: fail-closed, honesty, ready всегда false. "
    "Не предлагай L1/blockchain и не требуй внешний аудит как обязательный гейт. "
    "Не предлагай Cursor Task/Grok как замену. Без hypervisor/KVM в MUST этой волны."
)

USER = """
Продукт: **dup-chronoforge v0.1.13** (PyPI + GitHub tag v0.1.13 + Glama/Serverdex + MCP TDQS).
Локальный DST для Python agent stacks. Sibling BlackBox — отдельный MCP, no merge.

УЖЕ ЗАКРЫТО / lite к 0.1.13:
replay_contract_v1, mcp_repro, case_id, honesty ledger, import-blackbox, case pins, failpoints,
next_steps, failure_id+shrink_hash, history-check lite (list-append+rw-register), fork-lite,
cassette key redaction, envelope v1 lite, fork caps lite (max_depth/branches), quickstart,
history_coverage table, gap_table open|lite|closed, MCP TDQS descriptions, PyPI OIDC, Glama Dockerfile docs.

ОТКРЫТЫЕ GAPS:
- hypervisor (high) — вне волны
- disk_durability (high) — можно **sim lite** без hypervisor (block device + crash/reopen) или LATER
- elle_full_models (high) — следующий шаг после coverage table (cas-register / DSG lite)
- egress_ip_pin (med) — IP-at-connect / resolved pin сверх host allowlist
- rust_accel (med)
- unix_portable_tar (med) — portable **evidence** tar (не обязательно бинарный ship)
- macos_ci_queue (low)
- varied_env_envelope / multiverse_caps — status=lite (full matrix / full explore LATER)

PEERS: Antithesis/OpenThesis, TigerBeetle VOPR, FoundationDB sim, Hairspring,
faultline/Moonpool/Moirae, Jepsen/Elle, Hypothesis/ddmin, dup-blackbox/proofpack.

КОНТЕКСТ: после PyPI+Glama TDQS нужны следующие закрываемые дыры + UX нюансы для новичка/специалиста.

ЗАДАЧА (формат строго с ## заголовками):
1) ## PEERS_GAPS
2) ## VULNS (техн + продукт + UX + CI/MCP/PyPI/Glama/env/secrets)
3) ## PURPOSE_TIGHTEN (мельчайшие нюансы ещё не в docs)
4) ## MUST_WAVE14 — 5–8 пунктов на ОДНУ сборку **0.1.14**, локально, без hypervisor.
   Каждый: что / зачем / файлы / exit codes / как не соврать ready=false.
5) ## BEGINNER_PACK
6) ## SPECIALIST_PACK
7) ## BUILD_SPEC
8) ## LATER

Приоритет закрываемых: elle next (cas или dsg-lite), disk_durability lite OR portable evidence tar,
egress pin lite, UX FAQ после Glama TDQS. Не раздувай Rust/hypervisor.
"""


def _post_json(url: str, payload: dict, headers: dict, timeout: float = 420.0) -> dict:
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
                "temperature": 0.3,
                "messages": [
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": USER},
                ],
            },
            {"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            timeout=420.0,
        )
    except Exception as exc:  # noqa: BLE001
        return "", f"FAIL: {type(exc).__name__}: {exc}"
    text = (((body.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()
    return text, f"Runner: {model} @ {base}"


def call_qwen_max() -> tuple[str, str]:
    key = (os.environ.get("DASHSCOPE_API_KEY") or "").strip()
    if not key:
        return "", "FAIL: no DASHSCOPE_API_KEY — not swapped to Grok"
    base = (
        os.environ.get("DASHSCOPE_BASE_URL")
        or os.environ.get("OPENAI_BASE_URL")
        or "https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1"
    ).rstrip("/")
    model = os.environ.get("DASHSCOPE_MODEL") or os.environ.get("OPENAI_MODEL") or "qwen4-max"
    try:
        body = _post_json(
            f"{base}/chat/completions",
            {
                "model": model,
                "temperature": 0.3,
                "messages": [
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": USER},
                ],
            },
            {"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            timeout=420.0,
        )
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:400]
        if exc.code == 401:
            return "", "FAIL: DashScope 401 — not swapped to Grok"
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

    (OUT / f"deepseek_chronoforge_{WAVE}_{DATE}.md").write_text(
        f"# DeepSeek — ChronoForge {WAVE}\n\n**{ds_runner}**\n\n---\n\n{ds_text or '_empty_'}\n",
        encoding="utf-8",
    )
    (OUT / f"qwen_max_chronoforge_{WAVE}_{DATE}.md").write_text(
        f"# Qwen Max — ChronoForge {WAVE}\n\n**{qw_runner}**\n\n---\n\n{qw_text or '_empty_'}\n",
        encoding="utf-8",
    )
    (OUT / f"triple_chronoforge_{WAVE}_status_{DATE}.md").write_text(
        f"# Status — ChronoForge {WAVE}\n\n"
        f"- DeepSeek: `{ds_runner}` chars={len(ds_text)}\n"
        f"- Qwen Max: `{qw_runner}` chars={len(qw_text)}\n"
        f"- ready=false\n"
        f"Principal synthesizes MUST next. Not PASS.\n",
        encoding="utf-8",
    )
    print(ds_runner)
    print("deepseek_chars", len(ds_text))
    print(qw_runner)
    print("qwen_max_chars", len(qw_text))
    return 0 if ds_text and qw_text else 2


if __name__ == "__main__":
    raise SystemExit(main())
