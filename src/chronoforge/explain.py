"""Plain-language explanations for beginners and agents."""

from __future__ import annotations

from typing import Any


_RU = {
    "no_double_send": (
        "Инвариант «не отправлять дважды» нарушен: одно и то же сообщение ушло больше одного раза. "
        "Обычно так бывает при ретрае без идемпотентности или при dupe-fault."
    ),
    "no_orphan_tasks": (
        "Есть задачи, которые стартовали, но не получили done/cancel. "
        "Агент «завис» или забыли закрыть задачу после ошибки."
    ),
    "budget_not_exceeded": (
        "Потрачено больше токенов, чем разрешено бюджетом. "
        "Смотрите события llm.call и сумму tokens."
    ),
    "ok": "Инвариант на этом прогоне не нарушен. Это наблюдение по байтам трассы — не PASS и не soak.",
    "doctor_ok": "Два прогона с одним seed дали одинаковый trace_hash — харнесс выглядит детерминированным на этом сценарии.",
    "doctor_bad": "Два прогона разошлись. Сначала чините недетерминизм (time/random/uuid/set order), потом баг агента.",
    "no_starvation": (
        "Инвариант no_starvation: задача стартовала, но не показала прогресс в окне событий "
        "(нет send/llm/done). Возможны partition, crash без рестарта или вечный wait."
    ),
    "progress_or_quiescent": (
        "В inbox остались сообщения, а effect.send не было — стек «залип» без прогресса."
    ),
}


_EN = {
    "no_double_send": (
        "Invariant no_double_send failed: the same message_id was sent more than once. "
        "Typical cause: retry without idempotency, or a dupe fault."
    ),
    "no_orphan_tasks": (
        "Some tasks spawned but never reached done/cancel — a hang or missing cleanup."
    ),
    "budget_not_exceeded": (
        "Token budget exceeded. Inspect llm.call events and sum tokens."
    ),
    "ok": "No invariant violation on this run. Observed bytes only — not PASS / not soak.",
    "doctor_ok": "Two runs with the same seed produced the same trace_hash — harness looks deterministic here.",
    "doctor_bad": "Two runs diverged. Fix nondeterminism first (time/random/uuid/set order), then the agent bug.",
    "no_starvation": (
        "Invariant no_starvation: a task spawned but showed no progress in the event window "
        "(no send/llm/done). Often partition, crash-without-restart, or endless wait."
    ),
    "progress_or_quiescent": (
        "Inbox still has messages but zero effect.send — the stack made no progress."
    ),
}


def explain_check(check: dict[str, Any], *, lang: str = "en") -> str:
    table = _RU if lang.lower().startswith("ru") else _EN
    if check.get("ok"):
        return table["ok"]
    inv = str(check.get("invariant_id") or "")
    base = table.get(inv, table["ok"] if check.get("ok") else f"Invariant {inv} failed.")
    witness = check.get("witness") or {}
    extra = ""
    if witness:
        extra = " " + (
            f"Свидетель: {witness}." if lang.lower().startswith("ru") else f"Witness: {witness}."
        )
    detail = check.get("detail")
    if detail:
        extra += " " + str(detail)
    return base + extra


def explain_doctor(report: dict[str, Any], *, lang: str = "en") -> str:
    table = _RU if lang.lower().startswith("ru") else _EN
    if report.get("ok"):
        return table["doctor_ok"] + f" hash={report.get('trace_hash_a')}"
    div = report.get("first_divergence") or {}
    tip = table["doctor_bad"]
    if div:
        tip += (
            f" Первая развилка: index={div.get('index')} field={div.get('field')} "
            f"expected={div.get('expected')!r} actual={div.get('actual')!r}."
            if lang.lower().startswith("ru")
            else f" First divergence: index={div.get('index')} field={div.get('field')} "
            f"expected={div.get('expected')!r} actual={div.get('actual')!r}."
        )
    return tip


def explain_bundle(bundle: dict[str, Any], *, lang: str = "en") -> str:
    check = bundle.get("check") or {}
    lines = [
        explain_check(check, lang=lang),
        (
            f"seed={bundle.get('seed')} trace_hash={bundle.get('trace_hash')} "
            f"chronoforge={bundle.get('chronoforge_version')}"
        ),
    ]
    if lang.lower().startswith("ru"):
        lines.append("Помните: bundle — свидетель наблюдения, не сертификат и не PASS.")
    else:
        lines.append("Remember: a bundle is an observed witness, not a certificate and not PASS.")
    return "\n".join(lines)
