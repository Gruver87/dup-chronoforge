#!/usr/bin/env python3
"""Wave 8: DeepSeek + Qwen Max — gaps after honesty/repro 0.1.7."""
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
    "Не подменяй себя Grok/Claude. Без обязательного внешнего аудита."
)

USER = """
Продукт: dup-chronoforge v0.1.7 (GitHub Gruver87/dup-chronoforge).

УЖЕ ЕСТЬ:
- DST ядро + MCP (5 tools) + Glama files
- Install: pip/uvx, install.sh, Win bat/exe/zip; *nix portable LATER
- contracts.GAPS, schema_version, repro, cassette-validate, shrink vacuity,
  explore --budget-steps, init --force .bak
- CI gate: ubuntu+windows (macos не гейт из-за очереди runners)
- Docs: BEGINNER RU/EN, INSTALL, MCP, PEERS, PURPOSE, DETERMINISM, EXIT_CODES

PEERS: Hairspring, VOPR, Antithesis/OpenThesis, faultline, Moonpool, Moirae,
Roomba/ProofPack UX.

USER: продолжаем усиливать; peers/gaps; beginner+specialist; мельчайшие нюансы;
стиль DUP; снова DeepSeek + Qwen Max.

ЗАДАЧА — строго:
## MISSED_AFTER_017
дыры high/med/low
## MUST_WAVE8
must на 0.1.8 (5–8 пунктов, без гипервизора, без обязательного PyPI publish;
PyPI только подготовка OK)
## BUILD_SPEC
файлы/команды/тесты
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
    (OUT / f"deepseek_chronoforge_wave8_{DATE}.md").write_text(
        f"# DeepSeek wave8\n\n{ds_run}\n\n{ds_text or '(empty)'}\n", encoding="utf-8"
    )
    (OUT / f"qwen_max_chronoforge_wave8_{DATE}.md").write_text(
        f"# Qwen Max wave8\n\n{qw_run}\n\n{qw_text or '(empty)'}\n", encoding="utf-8"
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
