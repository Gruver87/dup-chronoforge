#!/usr/bin/env python3
"""Wave 4: DeepSeek + Qwen Max — gaps + Windows zip/exe install (Roomba-style)."""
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
    "Ты — архитектор DST + Windows packaging для DUP ChronoForge. "
    "Отвечай по-русски. Без PASS/soak. Fail-closed, ready=false. "
    "Без L1/blockchain и без обязательного внешнего аудита."
)

USER = """
Продукт: dup-chronoforge v0.1.3 на GitHub.

УЖЕ ЕСТЬ (ядро): doctor, bundle, explore, hybrid net, ChoiceLog, vacuity, drift,
shrink --verify, init, verify-bundle, ndjson, exit codes, honesty.html,
Rust skeleton (не wired), beginner docs.

УСТАНОВКА СЕЙЧАС: только pip / pip install -e . — ТЯЖЕЛО для новичка на Windows.

ОБРАЗЕЦ DUP (dup-agent-roomba):
- Вариант A: install.bat / install_windows.ps1 → pip editable + ярлык
- Вариант B: build_exe.ps1 (PyInstaller onefile) → dist\\AgentRoomba.exe + Start.bat
- Вариант C: pip install
- README RU/EN с тремя путями; SHA-256 на релиз

НУЖНО: такой же лёгкий путь для ChronoForge (exe + zip portable + install.ps1).
Zip = exe + README + SHA256SUMS + Start ChronoForge.bat (portable folder).

PEERS DST: Hairspring, VOPR, faultline, Moonpool, Moirae, OpenThesis.

ЗАДАЧА — строго:
## MISSED_AFTER_013
дыры после 0.1.3 (high/med/low), включая install UX
## INSTALL_SPEC
конкретный Roomba-like план: файлы scripts/, launcher, pyinstaller args,
zip layout, honesty wording (unsigned exe), README A/B/C
## MUST_WAVE4
must на одну сборку (install kit обязателен + 3–6 продуктовых must)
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
        fut_ds = pool.submit(call_deepseek)
        fut_qw = pool.submit(call_qwen_max)
        ds_text, ds_runner = fut_ds.result()
        qw_text, qw_runner = fut_qw.result()
    (OUT / f"deepseek_chronoforge_wave4_{DATE}.md").write_text(
        f"# DeepSeek — ChronoForge wave4\n\n**{ds_runner}**\n\n---\n\n{ds_text or '_empty_'}\n",
        encoding="utf-8",
    )
    (OUT / f"qwen_max_chronoforge_wave4_{DATE}.md").write_text(
        f"# Qwen Max — ChronoForge wave4\n\n**{qw_runner}**\n\n---\n\n{qw_text or '_empty_'}\n",
        encoding="utf-8",
    )
    (OUT / f"triple_chronoforge_wave4_status_{DATE}.md").write_text(
        f"# Wave4 status\n\n- DeepSeek: `{ds_runner}` chars={len(ds_text)}\n"
        f"- Qwen Max: `{qw_runner}` chars={len(qw_text)}\n",
        encoding="utf-8",
    )
    print(ds_runner, len(ds_text))
    print(qw_runner, len(qw_text))
    return 0 if ds_text and qw_text else 2


if __name__ == "__main__":
    raise SystemExit(main())
