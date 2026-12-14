# DeepSeek wave11

Runner: deepseek-chat @ https://api.deepseek.com/v1

## PEERS_GAPS

Ориентиры (только как карта дыр, не как бенчмарк-маркетинг):

**Antithesis** — детерминированный hypervisor + «every bug has a repro»; у нас нет hypervisor (GAPS open), но есть cassette+ChoiceLog. Дыра не в hypervisor, а в **контракте воспроизведения**: у них repro — первоклассный артефакт с версией и проверкой. У нас `repro` MCP есть, `replay_contract_v1` — open. → **high**

**FoundationDB simulation** — «simulation is the test harness», единый бинарь, детерминизм по seed, **buggify** (управляемая инъекция сбоев по вероятности в коде). У нас есть Scheduler/SeedTree, но нет **buggify-подобного слоя**: детерминированной вероятностной инъекции (failpoint с seed-производным решением, логируемым в ChoiceLog). → **high**

**Jepsen/Elle** — **история операций как артефакт** + чекер консистентности поверх истории; у нас есть cassettes/ChoiceLog, но нет **history export/checker-контракта** (что именно произошло, в переносимом формате, с проверяемым предикатом). → **med**

**Hypothesis+stateful** — shrinking с **минимальным контрпримером и объяснением**, `example database` (кэш найденных кейсов между прогонами), `@example` (детерминированные регресс-кейсы в коде). У нас shrink--verify есть, case registry есть, но нет **регресс-пина**: «этот case_id обязан падать/проходить на каждом CI» — анти-регресс гейт. → **high**

**Temporal replay** — replay **истории** с проверкой недетерминизма: если код во время replay принял другое решение — явная ошибка `NonDeterministicError`, а не тихий дрейф. У нас shrink--verify ловит расхождение, но **replay-режим как отдельный контракт** (replay-only, без explore) и явный код ошибки дрейфа — нет. → **high**

**Playwright/cassette tooling** — **record/replay с маскированием секретов и стабильными селекторами**, `--update-snapshots` с diff, «trace viewer». У нас emit_env+redacted names есть, но нет **trace-артефакта** (человекочитаемая лента решений: seed→choice→effect) и **snapshot-diff** при изменении cassette. → **med**

**Общее для всех** — **воспроизводимость на чужой машине**: «вот bundle, вот команда, вот ожидаемый exit». У нас `verify_bundle` есть, но нет **self-contained repro-скрипта**, генерируемого из bundle (одна строка, копипаст в issue). → **med**

**Beginner UX** — у peers есть «one command, one output, one next step». У нас BEGINNER 5-min есть, но **ошибочные пути** (что делать при exit 42, при unresolved blackbox_ref, при schema mismatch) не сведены в единую «next-step» таблицу, встроенную в CLI-вывод. → **med**

**Specialist UX** — у peers есть **машинно-читаемый план прогона** (`--plan` / dry-run JSON: что будет запущено, какие seed, какой бюджет) до исполнения. У нас dry_run в MCP есть, но CLI-эквивалента `--plan` с JSON-схемой нет. → **med**

**Слабости, которые не дыры, а долги:** hypervisor, disk_durability, rust_accel, unix_portable_tar, egress_ip_pin, macos_ci_queue, varied_env_envelope — остаются open, не трогаем в этой волне.

---

## MUST_WAVE11

Пять-семь пунктов, локально, без hypervisor, без обязательного PyPI publish.

1. **`replay_contract_v1` (закрыть GAPS open).** Отдельный режим `chronoforge replay --bundle X --case-id Y`: только воспроизведение, без explore. При расхождении решения — явный `NonDeterministicReplayError` (exit 43), с diff «ожидалось/получено» по ChoiceLog. Контракт версионируется (`replay_contract_version=1`), пишется в bundle и проверяется `verify_bundle`.

2. **Регресс-пин (`case pin`).** `chronoforge case pin <case_id> --expect fail|pass` → запись в `.chronoforge/cases/<id>/pin.json` (schema_version, expect, bundle_hash, cassette_hash). `chronoforge case check` прогоняет все пины и возвращает exit 44 при нарушении. CI-гейт: `case check` в workflow. Это анти-регресс, аналог `@example` у Hypothesis, но на уровне артефактов.

3. **`--plan` (CLI dry-run JSON).** `chronoforge explore --plan --json` печатает план: seed-дерево верхнего уровня, бюджет, какие case_id будут затронуты, какие пины проверятся, ожидаемые exit-коды. Схема `plan_v1` в `schemas/`. MCP `run` с `dry_run=true` возвращает ту же схему (сейчас — свой формат; унифицировать).

4. **Trace-артефакт (`trace.jsonl`).** На каждый прогон — человекочитаемая лента: `seed → choice(id, value) → effect(kind, target) → verdict`. Пишется рядом с cassette, включается `--trace`. `chronoforge trace show <case_id>` — таблица в терминал. Это «trace viewer» минимального уровня, без GUI.

5. **Failpoint/buggify-слой (детерминированный).** `chronoforge.failpoints` — реестр именованных точек; решение «сработать/нет» выводится из `(seed, point_name, call_index)` и **логируется в ChoiceLog**. Никакого `random`. API: `failpoint("disk.write", p=0.1)`. Тест: один и тот же seed → один и тот же набор срабатываний; смена seed → другой, но воспроизводимый. Это прямой аналог buggify FDB, но на нашем Scheduler.

6. **Next-step таблица в CLI-выводе.** Единый модуль `nextstep.py`: по exit-коду и контексту (42 budget, 43 replay drift, 44 pin violation, unresolved blackbox_ref, schema mismatch) печатает 1–3 конкретные команды. Встраивается в `explore`, `replay`, `case check`, `verify_bundle`. Тест: для каждого exit-кода — непустой next-step, без «см. документацию».

7. **Self-contained repro-скрипт.** `chronoforge repro --case-id Y --emit-script` → печатает одну команду (или POSIX-скрипт) с абсолютными путями к bundle+cassette и ожидаемым exit-кодом, пригодную для копипаста в issue. MCP `repro` получает поле `script` (строка) рядом с существующим выводом. Тест: скрипт исполняется в temp-директории и даёт тот же exit.

8. **Snapshot-diff при изменении cassette.** `chronoforge verify_bundle --diff` — если cassette изменилась относительно сохранённого хэша в bundle, печатает diff по ChoiceLog (added/removed/changed choices) и возвращает exit 45 при несовместимости (если `replay_contract_version` не совпал или choices разошлись без явного `--allow-cassette-change`). Аналог `--update-snapshots` у Playwright, но fail-closed по умолчанию.

(8 пунктов — верхняя граница; если резать, режем №8 в LATER, но он дёшев и закрывает «тихий дрейф cassette».)

---

## BUILD_SPEC

**Файлы (новые/изменённые):**

- `src/chronoforge/replay.py` — новый модуль: `replay_bundle(bundle, case_id) -> ReplayResult`, `NonDeterministicReplayError`, diff по ChoiceLog.
- `src/chronoforge/pins.py` — `pin_case`, `check_pins`, `PinViolation`; чтение/запись `.chronoforge/cases/<id>/pin.json`.
- `src/chronoforge/plan.py` — `build_plan(...) -> dict` по схеме `plan_v1`.
- `src/chronoforge/trace.py` — writer/reader `trace.jsonl`, `format_trace_table`.
- `src/chronoforge/failpoints.py` — `failpoint(name, p)`, детерминированный вывод из `(seed, name, call_index)`, запись в ChoiceLog.
- `src/chronoforge/nextstep.py` — `next_steps(exit_code, context) -> list[str]`.
- `src/chronoforge/repro.py` — `emit_script(bundle, case_id) -> str`.
- `src/chronoforge/verify.py` — расширить `verify_bundle(..., diff=False, allow_cassette_change=False)`.
- `src/chronoforge/cli.py` — новые подкоманды: `replay`, `case pin`, `case check`, `trace show`, `repro --emit-script`; флаги `--plan`, `--trace`, `--diff`, `--allow-cassette-change`.
- `src/chronoforge/mcp/server.py` — `run` (dry_run → `plan_v1`), `repro` (+`script`), новый `replay`, `case_check`.
- `src/chronoforge/exit_codes.py` — добавить `REPLAY_DRIFT=43`, `PIN_VIOLATION=44`, `CASSETTE_DIFF=45`; синхронизировать `EXIT_CODES` (докстринг + `docs/EXIT_CODES.md`).
- `schemas/plan_v1.json`, `schemas/pin_v1.json`, `schemas/trace_v1.json`, `schemas/replay_contract_v1.json`.
- `docs/REPLAY_CONTRACT.md`, `docs/FAILPOINTS.md`, `docs/PINS.md`; обновить `TROUBLESHOOTING.md` (новые exit-коды), `BEGINNER.md` (next-step), `BLACKBOX_BRIDGE.md` (replay_contract_version в bridge_contract).
- `tests/test_replay_contract.py`, `tests/test_pins.py`, `tests/test_plan_schema.py`, `tests/test_trace.py`, `tests/test_failpoints_determinism.py`, `tests/test_nextstep_coverage.py`, `tests/test_repro_script.py`, `tests/test_cassette_diff.py`.
- `.github/workflows/ci.yml` — шаг `chronoforge case check` после тестов; шаг `chronoforge verify_bundle --diff` на фикстурах.

**CLI (контракт):**

```
chronoforge replay --bundle B --case-id Y [--trace]
chronoforge case pin Y --expect fail|pass
chronoforge case check [--json]
chronoforge trace show Y
chronoforge explore --plan --json
chronoforge repro --case-id Y --emit-script
chronoforge verify_bundle B --diff [--allow-cassette-change]
```

**MCP (контракт):**

- `run(dry_run=true)` → `{plan: plan_v1}` (обратная совместимость: старые поля сохраняются, `plan` — новое).
- `replay(bundle, case_id)` → `{ok, exit_code, diff?}`.
- `case_check()` → `{ok, violations: [...]}`.
- `repro(case_id)` → существующие поля + `script: str`.
- `verify_bundle(bundle, diff=false, allow_cassette_change=false)`.

**Exit codes (новые, синхронизированы в `EXIT_CODES`):**

- `43` — replay drift (NonDeterministicReplayError).
- `44` — pin violation.
- `45` — cassette diff без `--allow-cassette-change`.
- `42` — budget (существующий, не трогаем).

**Тесты (минимальный набор, fail-closed):**

- replay: один и тот же bundle+case → одинаковый результат 10/10; подмена одного choice в cassette → exit 43 с diff.
- pins: pin на fail → `case check` exit 0; инъекция «случайного» прохода → exit 44.
- plan: JSON валидируется по `plan_v1.json`; dry_run MCP и CLI `--plan` дают идентичный план на одном входе.
- trace: `trace.jsonl` парсится, число записей = числу choices; `trace show` не падает на пустом.
- failpoints: `(seed, name, call_index)` → детерминированный bool; 1000 вызовов с одним seed → идентичная последовательность; с разными seed — различается, но воспроизводимо.
- nextstep: для каждого кода из `EXIT_CODES` — непустой список, каждая строка начинается с `chronoforge ` или `см.`; тест-гард «нет фразы 'see docs'».
- repro: сгенерированный скрипт исполняется в `tmp_path`, exit совпадает с ожидаемым.
- cassette diff: изменение одного choice → exit 45; с `--allow-cassette-change` → exit 0 + diff в stdout.

**Инварианты (не нарушать):**

- Никакого `random`/`time` в failpoints и replay — только seed-производные.
- `replay_contract_version=1` пишется в bundle; `verify_bundle` без него — предупреждение, не ошибка (совместимость с 0.1.10).
- `blackbox_ref` без path → unresolved, как сейчас; replay на unresolved → exit 43 с явным сообщением, не тихий pass.
- Все новые exit-коды — в `EXIT_CODES` и в `TROUBLESHOOTING.md` в одном PR.

---

## LATER

- **hypervisor** — остаётся open; вне 0.1.11.
- **disk_durability, rust_accel, unix_portable_tar, egress_ip_pin, macos_ci_queue, varied_env_envelope** — open, не трогаем.
- **History export/checker (Jepsen/Elle-подобный)** — после `replay_contract_v1`: сначала контракт replay, потом экспорт истории в переносимый формат и предикат-чекер. Не в 0.1.11.
- **GUI trace viewer** — `trace.jsonl` + `trace show` достаточно; HTML-вьюер — позже, если попросят.
- **Example database (кэш Hypothesis-стиля между прогонами)** — пересекается с case registry + pins; отдельный кэш не нужен, пока pins не покажут дыру.
- **`--update-snapshots` как авто-перезапись cassette** — сознательно нет: fail-closed, только `--allow-cassette-change` с явным diff. Авто-перезапись — анти-паттерн для DST.
- **PyPI publish** — не обязателен в этой волне; install A/B/C/D остаются.
- **macOS CI gate** — в очереди (`macos_ci_queue`), не блокирует 0.1.11.
- **BlackBox merge** — sibling, не merge; только `bridge_contract_version` и `replay_contract_version` в контракте моста.
- **`replay_contract_v2`** — только после того, как v1 проживёт волну и покажет, чего не хватает (например, частичный replay по диапазону choice-индексов).
