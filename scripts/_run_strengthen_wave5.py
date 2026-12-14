#!/usr/bin/env python3
"""Wave 5: DeepSeek + Qwen Max — MCP (run/shrink/verify-bundle) + gaps + install keep."""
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
    "Ты — архитектор DST + MCP для DUP ChronoForge. "
    "Отвечай по-русски. Без PASS/soak. Fail-closed, ready=false всегда. "
    "Без L1/blockchain и без обязательного внешнего аудита. "
    "Не подменяй себя Grok/Claude."
)

USER = """
Продукт: dup-chronoforge v0.1.4 на GitHub (Gruver87/dup-chronoforge).

УЖЕ ЕСТЬ:
- Ядро DST: VirtualClock, SeedTree, scheduler, cassettes, shrink, doctor, bundle,
  explore, hybrid egress+SSRF, ChoiceLog, vacuity, drift, exit codes, init --force
- Windows A/B/C: install.bat, build_exe/smoke/zip, docs/INSTALL.md, PEERS.md
- Rust skeleton NOT wired
- НЕТ MCP

ОБРАЗЕЦ MCP (наши DUP):
- dup-agent-roomba: src/.../mcp_server.py stdio JSON-RPC 2024-11-05, tools/list+call,
  server.json (MCP registry schema), Glama badges, README mcpServers snippet,
  entry `mcp` / package script; ready=false; never PASS
- dup-faultline: tools with honesty wording; enrich optional
- dup-proofpack: docs/GLAMA.md listing notes

USER ASK: MCP-обвязка (mcp_server.py + server.json + Glama), чтобы из Cursor
вызывать напрямую: run, shrink --verify, verify-bundle.
Также: лёгкая установка exe/zip не ломать; peers/gaps; beginner+specialist;
мелкие нюансы; наш стиль.

PEERS DST для пробелов: Hairspring (doctor+MCP), VOPR, Antithesis/OpenThesis,
faultline, Moonpool, Moirae.

ЗАДАЧА — строго секции:
## MISSED_AFTER_014
дыры high/med/low (MCP, UX, determinism, install, docs)
## MCP_SPEC
точные tool names, inputSchema, что возвращать (JSON + ready:false),
stdio protocol, CLI entry (`chronoforge mcp` и/или scripts/mcp_server.py),
server.json поля, Glama badges/docs/GLAMA.md, cursor mcpServers example,
границы (что MCP НЕ делает: live egress без allow, delete, PASS)
## MUST_WAVE5
must на одну сборку 0.1.5 (MCP обязателен + 3–6 смежных must)
## BUILD_SPEC
файлы/команды/тесты (включая stdio smoke без Cursor)
## LATER
"""


def _post_json(url: str, payload: dict, headers: dict, timeout: float = 360.0) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def call_deepseek() -> tuple[str, str]:
    key = (os.environ.get("DUP_LLM_API_KEY") or os.environ.get("DEEPSEEK_API_KEY") or "").strip()
    if not key:
        return "", "FAIL: no key"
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
        return "", f"FAIL: {exc}"
    text = (((body.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()
    return text, f"Runner: {model} @ {base}"


def call_qwen_max() -> tuple[str, str]:
    key = (os.environ.get("DASHSCOPE_API_KEY") or os.environ.get("OPENAI_API_KEY") or "").strip()
    if not key:
        return "", "FAIL: no key"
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
        detail = exc.read().decode("utf-8", errors="replace")[:300]
        return "", f"FAIL: HTTP {exc.code} ({detail[:160]})"
    except Exception as exc:  # noqa: BLE001
        return "", f"FAIL: {exc}"
    msg = ((body.get("choices") or [{}])[0].get("message") or {})
    text = (msg.get("content") or msg.get("reasoning_content") or "").strip()
    return text, f"Runner: {model} @ {base}"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        f_ds = pool.submit(call_deepseek)
        f_qw = pool.submit(call_qwen_max)
        ds_text, ds_run = f_ds.result()
        qw_text, qw_run = f_qw.result()

    ds_path = OUT / f"deepseek_chronoforge_wave5_{DATE}.md"
    qw_path = OUT / f"qwen_max_chronoforge_wave5_{DATE}.md"
    ds_path.write_text(f"# DeepSeek wave5\n\n{ds_run}\n\n{ds_text or '(empty)'}\n", encoding="utf-8")
    qw_path.write_text(f"# Qwen Max wave5\n\n{qw_run}\n\n{qw_text or '(empty)'}\n", encoding="utf-8")

    print(ds_run)
    print(qw_run)
    print(f"wrote {ds_path.name} ({len(ds_text)} chars)")
    print(f"wrote {qw_path.name} ({len(qw_text)} chars)")
    if not ds_text or ds_run.startswith("FAIL"):
        return 2
    if not qw_text or qw_run.startswith("FAIL"):
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
