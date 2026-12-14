#!/usr/bin/env python3
"""Wave 12: DeepSeek + Qwen Max — gaps after pins/failpoints/plan 0.1.11."""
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
    "Не подменяй себя Grok/Claude. BlackBox — sibling, не merge. "
    "Peers как ориентиры дыр: Antithesis, FoundationDB sim, Jepsen/Elle, "
    "Hypothesis+stateful, Temporal replay, Playwright/cassette — не копируй маркетинг."
)

USER = """
Продукт: dup-chronoforge v0.1.11 на GitHub main (CI green). MCP в Cursor подключён.
Тема: peers/gaps после 0.1.11; beginner+specialist; мельчайшие нюансы; стиль DUP.

УЖЕ ЕСТЬ (не предлагай снова как MUST):
- DST ядро, vacuity, schema_version, explore budget 42, cassette strict-schema
- MCP: run, shrink_verify, verify_bundle, doctor, honesty, honesty_ledger, version, repro
  (dry_run, repeat, emit_env+redacted, emit_script, case_id, path reject)
- case registry; case pin/check (exit 44); failpoints; plan_v1 (exit 45); next_steps
- replay_contract_version=1 on bundles; import-blackbox CLI; BLACKBOX_BRIDGE
- Install A/B/C + install.sh; Win exe/zip; CI ubuntu+windows; chronoforge-guard skill
- GAPS open: hypervisor, disk_durability, rust_accel, unix_portable_tar,
  egress_ip_pin, macos_ci_queue, varied_env_envelope, elle_history_checker, fork_multiverse

USER: продолжаем усиливать. Снова DeepSeek + Qwen Max.

ЗАДАЧА — строго:
## PEERS_GAPS
high/med/low vs топовые DST/sim/replay
## MUST_WAVE12
must на 0.1.12 — 5–8 пунктов, локально, без гипервизора и без обязательного PyPI
## BUILD_SPEC
файлы/CLI/MCP/тесты/exit codes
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
    (OUT / f"deepseek_chronoforge_wave12_{DATE}.md").write_text(
        f"# DeepSeek wave12\n\n{ds_run}\n\n{ds_text or '(empty)'}\n", encoding="utf-8"
    )
    (OUT / f"qwen_max_chronoforge_wave12_{DATE}.md").write_text(
        f"# Qwen Max wave12\n\n{qw_run}\n\n{qw_text or '(empty)'}\n", encoding="utf-8"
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
