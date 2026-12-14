#!/usr/bin/env python3
"""Wave 10: DeepSeek + Qwen Max — gaps after MCP repro 0.1.9."""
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

SYSTEM = (
    "Ты — архитектор DST-продукта DUP ChronoForge. "
    "Отвечай по-русски. Без PASS/soak. Fail-closed, ready=false. "
    "Не подменяй себя Grok/Claude. BlackBox — sibling, не merge."
)

USER = """
Продукт: dup-chronoforge v0.1.9 (локально; MCP chronoforge_repro + BLACKBOX_BRIDGE).

УЖЕ ЕСТЬ:
- DST ядро, vacuity, schema_version, explore budget 42, cassette strict-schema
- MCP: run, shrink_verify, verify_bundle, doctor, honesty, version, **repro**
  (dry_run, repeat, emit_env, path reject; blackbox_ref без path → unresolved)
- Install A/B/C/D (Win exe/zip + install.sh); CI ubuntu+windows
- contracts.GAPS since/fixed_in; EXIT_CODES sync test
- Docs: BEGINNER 5-min, PURPOSE non-goals, BLACKBOX_BRIDGE, PEERS

ЕЩЁ ОТКРЫТО (из wave9 LATER / gaps):
- case_id registry, honesty session ledger
- import-blackbox CLI
- full replay-contract / egress IP-pin / corpus fingerprint
- *nix portable tar, Rust wire, PyPI publish

USER: продолжаем усиливать; peers/gaps; beginner+specialist; нюансы; стиль DUP.
Снова DeepSeek + Qwen Max.

ЗАДАЧА — строго:
## MISSED_AFTER_019
дыры high/med/low
## MUST_WAVE10
must на 0.1.10 (5–8 пунктов, реализуемых без гипервизора и без обязательного PyPI publish)
## BUILD_SPEC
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
    (OUT / f"deepseek_chronoforge_wave10_{DATE}.md").write_text(
        f"# DeepSeek wave10\n\n{ds_run}\n\n{ds_text or '(empty)'}\n", encoding="utf-8"
    )
    (OUT / f"qwen_max_chronoforge_wave10_{DATE}.md").write_text(
        f"# Qwen Max wave10\n\n{qw_run}\n\n{qw_text or '(empty)'}\n", encoding="utf-8"
    )
    print(ds_run)
    print(qw_run)
    print(f"wrote deepseek ({len(ds_text)} chars) qwen ({len(qw_text)} chars)")
    if not ds_text or ds_run.startswith("FAIL"):
        return 2
    if not qw_text or qw_run.startswith("FAIL"):
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
