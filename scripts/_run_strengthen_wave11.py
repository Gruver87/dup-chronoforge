#!/usr/bin/env python3
"""Wave 11: DeepSeek + Qwen Max — gaps after case_id/ledger/import-blackbox 0.1.10."""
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
    "Сравнивай с peers: Antithesis, FoundationDB simulation, Jepsen/Elle, "
    "Hypothesis+stateful, Temporal replay, Playwright/cassette tooling — "
    "только как ориентиры дыр, не копируй маркетинг."
)

USER = """
Продукт: dup-chronoforge v0.1.10 на GitHub main (CI ubuntu+windows green).
Тема волны: peers/gaps после 0.1.10; beginner+specialist UX; мельчайшие нюансы; стиль DUP.

УЖЕ ЕСТЬ (не предлагай снова как MUST):
- DST: VirtualClock/SeedTree/Scheduler/cassettes/ChoiceLog/shrink--verify/vacuity
- schema_version bundle+cassette; explore budget exit 42; EXIT_CODES sync
- MCP: run, shrink_verify, verify_bundle, doctor, honesty, honesty_ledger, version, repro
  (dry_run, repeat, emit_env+redacted names, case_id, path reject; blackbox_ref без path → unresolved)
- case registry `.chronoforge/cases/`; honesty JSONL sessions; import-blackbox CLI dry-run/--commit
- doctor blackbox_bridge.bridge_contract_version=1; TROUBLESHOOTING; BEGINNER 5-min; BLACKBOX_BRIDGE
- Install A/B/C (+ Unix D install.sh); Win exe/zip; CI без macOS gate
- GAPS open: hypervisor, disk_durability, rust_accel, unix_portable_tar, replay_contract_v1,
  egress_ip_pin, macos_ci_queue, varied_env_envelope

USER: продолжаем усиливать. Снова DeepSeek + Qwen Max.

ЗАДАЧА — строго четыре секции:
## PEERS_GAPS
что у топовых DST/sim/replay продуктов есть, а у нас нет / слабо (high/med/low)
## MUST_WAVE11
must на 0.1.11 — 5–8 пунктов, реализуемых локально без гипервизора и без обязательного PyPI publish
## BUILD_SPEC
конкретные файлы/CLI/MCP/тесты/exit codes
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
    (OUT / f"deepseek_chronoforge_wave11_{DATE}.md").write_text(
        f"# DeepSeek wave11\n\n{ds_run}\n\n{ds_text or '(empty)'}\n", encoding="utf-8"
    )
    (OUT / f"qwen_max_chronoforge_wave11_{DATE}.md").write_text(
        f"# Qwen Max wave11\n\n{qw_run}\n\n{qw_text or '(empty)'}\n", encoding="utf-8"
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
