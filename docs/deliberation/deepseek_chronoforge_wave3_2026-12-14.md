# DeepSeek — ChronoForge wave3

**Runner: deepseek-chat @ https://api.deepseek.com/v1**

---

# DUP ChronoForge v0.1.2 → v0.2.0: разбор дыр и план волны 3

---

## MISSED_AFTER_012

### HIGH (реально бьют по доверию к «deterministic simulation»)

1. **Shrink не переигрывает расписание.** `shrink --by choice` режет ChoiceLog, но не гарантирует, что укороченный сценарий воспроизводится с тем же Trace-хешем. Это классическая ловушка: пользователь получает «минимальный» кейс, который на деле не воспроизводится. Нужен `shrink --verify` (re-exec + hash compare) и явный отказ, если не сходится.
2. **Vacuity ledger отсутствует.** Инвариант с ложной антецедентой (`if state == X: assert ...`, где X никогда не наступает) проходит зелёным и создаёт ложное чувство покрытия. Без ledger'а honesty matrix врёт по факту.
3. **Runtime determinism audit = только static lint.** Нет проверки, что в рантайме не было `time.time()`, `random` без seed, `os.urandom`, `id()`, `hash()` нестабильного, thread scheduling. Static lint ловит импорты, но не `getattr(time, 'time')()` и не monkey-patch. Нужен runtime guard (обёртка над clock/rng + audit hook).
4. **Replay fingerprint drift без кодов.** Сейчас drift = «что-то не так». Нужны коды: `DRIFT_CLOCK`, `DRIFT_RNG`, `DRIFT_SCHED`, `DRIFT_NET`, `DRIFT_ENV`, `DRIFT_VERSION` — иначе `--net replay` не диагностируем.
5. **Disk faults / durability = ноль.** Для «simulation testing» это огромный пробел: crash без потери/порчи диска — половина сценариев. Даже минимальный `Faults.disk(crash_before_fsync, torn_write, bitflip)` даёт скачок реализма.

### MEDIUM

6. **Coverage-guided explore отсутствует.** `explore` — это random/seed-based. Без coverage feedback (даже грубого: hit-count по инвариантам/ветвям) он не находит редкие пути. Seed corpus (сохранение интересных seed'ов) — тоже нет.
7. **NDJSON machine output.** `explain`, `doctor`, `bundle` дают человекочитаемое. CI/агенты хотят `--format ndjson` со стабильной схемой. Сейчас парсить нечем.
8. **Exit codes бедные.** Есть EXIT_CODES, но нет различия: `repro_failed` vs `drift` vs `invariant_violated` vs `vacuity_warning` vs `config_error`. Агент не может ветвиться.
9. **PyO3 wiring = skeleton.** `crates/chronoforge_core` собирается, но Python его не зовёт. Parity py/rust не проверяется. Это либо честно назвать «экспериментально, не подключено», либо довести до `import chronoforge_core` с parity-тестом на 5 сценариях.
10. **MCP server отсутствует.** Для агентных стеков (а продукт позиционируется как «для агентных стеков») это дыра: нет `tools/list`, `sim.run`, `sim.explain`, `sim.shrink`. Даже минимальный stdio MCP с 4 тулами — большой выигрыш по интеграции.
11. **pytest plugin / framework adapters.** Сейчас `unittest`-стиль. pytest — де-факто стандарт. Плагин с `@pytest.mark.chronoforge(seeds=..., faults=...)` — низкая цена, высокая отдача.
12. **HTML console статичен.** `honesty.html` — отчёт, не интерактив. Нет «кликни на seed → посмотри trace → перезапусти shrink». Это отложено осознанно, но для демо это заметно.

### LOW (мелочь, но новичок спотыкается)

13. **`doctor` не проверяет окружение на детерминизм-риски** (PYTHONHASHSEED, TZ, locale, thread count). Должен.
14. **Нет `chronoforge init`** — новичок не знает, с чего начать: ни шаблона сценария, ни примера инварианта.
15. **`explain` EN/RU — но нет `--lang` в других командах.** Несогласованность.
16. **Bundle fingerprint — но нет `verify` подкоманды** («проверь, что bundle не подменён»).
17. **Нет `--seed` в `explore` по умолчанию детерминированного** — или есть, но не задокументировано явно в CLI help.
18. **ChoiceLog shrink не пишет, какие choice'ы были удалены и почему** — нет diff-отчёта.
19. **SimNetwork partition — но нет `heal`/`rejoin` сценария в примерах.** Специалист споткнётся.
20. **Нет `--strict` флага**, который превращает warnings (vacuity, drift) в ошибки. CI хочет.

---

## PURPOSE_NUANCES

### Для кого

- **Для кого:** инженеры, пишущие распределённые/агентные системы на Python, которым нужен **воспроизводимый** прогон с инъекцией сбоев и минимальным кейсом для багрепорта. Агенты/LLM-пайплайны, где нужен детерминированный replay и machine-readable вывод. CI, где нужен стабильный exit code.
- **Не для кого:** те, кто хочет **формальную верификацию** (TLA+/Alloy — не сюда). Те, кто хочет **реальный hypervisor/VM-level** sim (FoundationDB-style — не в этой волне). Те, кто хочет **blockchain/L1** — вне scope. Те, кто хочет **обязательный внешний аудит** — не обещаем. Те, кто хочет **production chaos** (это не Chaos Monkey, это sim).

### 5 микро-нюансов, которые надо закрыть в docs/CLI

1. **«Deterministic» = детерминизм при одинаковом (seed, env, version).** Не «детерминизм вообще». Нужно явно: `chronoforge doctor --determinism` показывает, что зафиксировано (PYTHONHASHSEED, TZ, locale, thread count, version). Без этого пользователь думает, что sim детерминирован «сам по себе».
2. **«Replay» ≠ «reproduce».** Replay — воспроизведение записанного Trace. Reproduce — повторный прогон с тем же seed. Сейчас в CLI это смешано (`--net replay` vs `--seed`). Нужно развести в help и в docs: `replay` — из cassette, `reproduce` — из seed.
3. **«Shrink» ≠ «minimize».** Shrink режет ChoiceLog, но не гарантирует минимальность и не гарантирует воспроизводимость (см. HIGH-1). Нужно в help: «shrink reduces choice log; use `--verify` to confirm reproducibility; result is 1-minimal, not globally minimal».
4. **«Honesty matrix» — это про vacuity, не про correctness.** Матрица показывает, какие инварианты были **достигнуты** (антецедента истинна), а не какие **верны**. Нужно в docs: «green in honesty matrix = invariant was exercised; it does not prove the invariant holds in all states».
5. **«Faults» — это инъекция, не модель.** `timeout/dupe/drop/reorder/crash` — это точки инъекции в SimNetwork/Clock, не полноценная модель сбоев (нет Byzantine, нет disk, нет partial write). Нужно в docs: «faults are injection points; disk/durability faults are not yet modeled (see LATER)».

---

## MUST_WAVE3

Реалистично на одну сборку, без hypervisor, Rust только если даёт явный выигрыш.

**Rust:** НЕ подключаем PyO3 в этой волне. `crates/chronoforge_core` остаётся skeleton, но помечаем в README как «experimental, not wired». Явный выигрыш сейчас не доказан — parity-тест без реального использования = шум. Вместо этого — **parity-тест на Python-only** (два прогона с одинаковым seed дают одинаковый hash) — это и есть база для будущего Rust.

**Must (все — Python, без внешних зависимостей):**

1. **Shrink `--verify`** — re-exec укороченного ChoiceLog, сравнение Trace-хеша, отказ при расхождении. Exit code `SHRINK_NOT_REPRODUCIBLE`.
2. **Vacuity ledger** — для каждого инварианта: `antecedent_hits`, `consequent_hits`, `vacuous: bool`. В `explain` и в `honesty.html`. `--strict` превращает vacuous в ошибку.
3. **Runtime determinism audit** — обёртка над `time`/`random`/`os.urandom`/`id`/`hash` через audit hook (`sys.addaudithook`) + monkey-patch в `chronoforge.runtime`. `doctor --determinism` показывает список зафиксированных источников. Static lint остаётся.
4. **Drift codes** — `DRIFT_CLOCK/RNG/SCHED/NET/ENV/VERSION` в `--net replay`. Каждый код — с полем `expected`/`actual` в NDJSON.
5. **NDJSON output** — `--format ndjson` для `explain`, `doctor`, `bundle`, `shrink`. Стабильная схема (versioned: `schema: "chronoforge.v1"`).
6. **Exit codes расширить** — `0 ok`, `1 invariant_violated`, `2 repro_failed`, `3 drift`, `4 vacuity_warning` (только с `--strict`), `5 config_error`, `6 shrink_not_reproducible`. Документировать в `EXIT_CODES.md` и в `--help`.
7. **`chronoforge init`** — генерирует `scenario.py` + `invariants.py` + `chronoforge.toml` с примером (timeout + dupe + один инвариант + один vacuous-пример для демонстрации ledger'а).
8. **`chronoforge verify-bundle <path>`** — пересчёт fingerprint, сравнение, exit code `7 bundle_tampered`.
9. **`--strict` флаг** — warnings → errors (vacuity, drift, deprecation).
10. **pytest plugin (минимальный)** — `@pytest.mark.chronoforge(seeds=[...], faults=[...])`, один тест = один прогон, отчёт в `pytest -v`. Без внешних зависимостей (pytest — dev-dep).
11. **Disk faults (минимальный)** — `Faults.disk(crash_before_fsync=True, torn_write=True, bitflip_rate=0.0)` в `Cassette`/`VirtualClock`-окружении. Только для in-memory «диска» (файл-заглушка в tempdir). Не durability-модель, а инъекция.
12. **Coverage-guided explore (грубый)** — счётчик hit'ов по инвариантам и по ветвям `if` в сценарии (через `sys.settrace` в ограниченном режиме). Seed corpus: сохранять seed'ы, давшие новый hit. `explore --coverage` включает.
13. **Docs: 5 микро-нюансов** — в `docs/PURPOSE.md` и в `--help` ключевых команд. Явно: determinism = при (seed, env, version); replay ≠ reproduce; shrink ≠ minimize; honesty = vacuity; faults = injection.
14. **`doctor --determinism`** — проверка PYTHONHASHSEED, TZ, locale, thread count, версии Python, наличия audit hook.
15. **ChoiceLog shrink diff** — отчёт: какие choice'ы удалены, какие оставлены, почему (по инварианту).

**Явно НЕ в этой волне:** MCP server, PyO3 wiring, HTML interactive console, framework adapters кроме pytest, полный shrink re-exec (только `--verify`), durability-модель.

---

## BUILD_SPEC

### Файлы (новые/изменённые)

```
chronoforge/
  runtime/
    determinism.py        # NEW: audit hook, monkey-patch time/random/urandom/id/hash
    drift.py              # NEW: DRIFT_* коды, expected/actual
  faults/
    disk.py               # NEW: crash_before_fsync, torn_write, bitflip
  shrink/
    verify.py             # NEW: re-exec + hash compare
    diff.py               # NEW: choice diff report
  vacuity/
    ledger.py             # NEW: antecedent/consequent hits, vacuous flag
  explore/
    coverage.py           # NEW: sys.settrace hit counter, seed corpus
  output/
    ndjson.py             # NEW: schema chronoforge.v1
  cli/
    init.py               # NEW: chronoforge init
    verify_bundle.py      # NEW: chronoforge verify-bundle
    doctor.py             # EDIT: --determinism
    explain.py            # EDIT: --format ndjson, vacuity ledger
    shrink.py             # EDIT: --verify, diff
    explore.py            # EDIT: --coverage
  exit_codes.py           # EDIT: 0..7
  strict.py               # NEW: --strict plumbing
  pytest_plugin.py        # NEW: @pytest.mark.chronoforge
docs/
  PURPOSE.md              # NEW: 5 микро-нюансов
  EXIT_CODES.md           # EDIT: 0..7
  DETERMINISM.md          # NEW: что зафиксировано
tests/
  test_shrink_verify.py
  test_vacuity_ledger.py
  test_determinism_audit.py
  test_drift_codes.py
  test_ndjson_schema.py
  test_exit_codes.py
  test_init.py
  test_verify_bundle.py
  test_pytest_plugin.py
  test_disk_faults.py
  test_coverage_explore.py
  test_strict.py
  test_choice_diff.py
  test_doctor_determinism.py
```

### Команды

```bash
# init
chronoforge init --dir ./mysim
chronoforge init --dir ./mysim --template vacuity-demo

# determinism
chronoforge doctor --determinism --format ndjson

# shrink с verify
chronoforge shrink --by choice --verify --strict
# exit 6 если не воспроизводится

# vacuity
chronoforge explain --vacuity --format ndjson
chronoforge explain --vacuity --strict   # exit 4 если vacuous

# drift
chronoforge run --net replay --seed 42 --format ndjson
# exit 3 + DRIFT_* в ndjson

# bundle
chronoforge bundle --out ./b.json
chronoforge verify-bundle ./b.json       # exit 7 если tampered

# explore coverage
chronoforge explore --coverage --seeds 100 --corpus ./corpus

# pytest
pytest -q --chronoforge-report
```

### Тесты (обязательные, все — unittest-совместимые, без внешних deps кроме pytest для плагина)

| Тест | Что проверяет | Exit/assert |
|---|---|---|
| `test_shrink_verify` | укороченный ChoiceLog даёт тот же hash; при подмене — `SHRINK_NOT_REPRODUCIBLE` | exit 6 |
| `test_vacuity_ledger` | инвариант с ложной антецедентой → `vacuous=True`; `--strict` → exit 4 | exit 4 |
| `test_determinism_audit` | `time.time()` в сценарии → audit hook ловит; `doctor --determinism` показывает | assert |
| `test_drift_codes` | подмена clock → `DRIFT_CLOCK`; подмена rng → `DRIFT_RNG`; подмена env → `DRIFT_ENV` | exit 3 |
| `test_ndjson_schema` | все команды с `--format ndjson` валидны против `chronoforge.v1` | assert |
| `test_exit_codes` | 0..7 достижимы и задокументированы | assert |
| `test_init` | `init` создаёт 3 файла, `run` проходит зелёным | assert |
| `test_verify_bundle` | подмена байта → exit 7 | exit 7 |
| `test_pytest_plugin` | `@pytest.mark.chronoforge` запускает прогон, отчёт в `-v` | assert |
| `test_disk_faults` | `crash_before_fsync` → потеря записи; `torn_write` → частичная запись; `bitflip` → порча | assert |
| `test_coverage_explore` | `--coverage` находит новый hit за N seeds; corpus сохраняется | assert |
| `test_strict` | `--strict` превращает warning в error | exit 4/3 |
| `test_choice_diff` | diff показывает удалённые/оставленные choice'ы | assert |
| `test_doctor_determinism` | PYTHONHASHSEED=random → warning; TZ=UTC → ok | assert |

**Итого:** ~14 новых тестов, ~10 новых модулей, 5 правок CLI, 3 новых docs. Одна сборка — реально.

---

## LATER

Сознательно отложить (не в v0.2.0):

- **MCP server** — нужен, но требует стабильного NDJSON-схемы (сначала v0.2.0, потом MCP поверх неё).
- **PyO3 wiring + parity py/rust** — Rust skeleton остаётся, но не подключаем. Parity-тест на Python-only — в v0.2.0, Rust — в v0.3.0, если будет доказан выигрыш (профилирование).
- **HTML interactive console** — статичный `honesty.html` остаётся. Интерактив — после стабилизации NDJSON.
- **Framework adapters кроме pytest** (asyncio, trio, ray) — после pytest-плагина.
- **Полный shrink re-exec** (не только `--verify`) — `--verify` даёт 80% ценности за 20% работы.
- **Durability-модель** (fsync-семантика, WAL, crash-consistency) — disk faults в v0.2.0 — это инъекция, не модель. Модель — отдельная волна.
- **Byzantine faults, partial write на уровне сети** — вне scope v0.2.0.
- **Coverage-guided explore с полноценным feedback loop** (мутации seed'ов, эволюция) — в v0.2.0 только hit-counter + corpus. Эволюция — позже.
- **`--lang` во всех командах** — косметика, после NDJSON.
- **`chronoforge init --template`** с более чем 2 шаблонами — позже.
- **Внешний аудит** — не обещаем (см. PURPOSE_NUANCES).
- **L1/blockchain** — вне scope (см. PURPOSE_NUANCES).

---

**Итог:** v0.2.0 закрывает 5 HIGH-дыр (shrink verify, vacuity ledger, runtime determinism, drift codes, disk faults) + 4 MEDIUM (NDJSON, exit codes, init, pytest plugin) + 5 микро-нюансов в docs. Rust и MCP — сознательно в LATER, с явной пометкой в README, чтобы не создавать ложных ожиданий. Fail-closed: `--strict` + exit codes 0..7 + `verify-bundle` дают агенту и CI достаточно сигналов, чтобы не принять «зелёный» за «правильный».
