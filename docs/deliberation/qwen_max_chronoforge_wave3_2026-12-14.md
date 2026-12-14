# Qwen Max — ChronoForge wave3

**Runner: qwen4-max @ https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1**

---

# DUP ChronoForge — архитектура после 0.1.2

Постулат сборки: **fail-closed**, `ready=false`, отсутствие контрпримера ≠ корректность. Ниже — только то, что можно закрыть одной сборкой без гипервизора.

---

## MISSED_AFTER_012

Легенда: **H** — ломает доверие к вердикту, **M** — ломает интеграцию/масштаб, **L** — удобство.
«Мелочь» = ≤1–2 чел-дня, «глубоко» = требует новой подсистемы.

### HIGH

| # | Дыра | Почему это дыра после 0.1.2 | Кто чувствует | Цена |
|---|---|---|---|---|
| H1 | **Determinism envelope не enforced в рантайме** | Static lint не ловит `time.time()`, `os.urandom`, `random.*`, `set`-итерацию, `threading.Thread`, `subprocess`, `id()`-сортировку внутри SUT. Один такой вызов — и `--seed 7` перестаёт быть воспроизводимым, а fingerprint врёт «дрейф кода» | специалист (убийца доверия), новичок — не видит вообще | мелочь-средне (2д) |
| H2 | **Бюджет в wall-clock** (если explore/shrink ограничены секундами) | Любое решение, зависящее от реального времени, разрушает replay. Бюджет обязан быть в *choices/steps*, не в секундах | специалист | мелочь (0.5д) + аудит |
| H3 | **Vacuity ledger отсутствует** | Инвариант с ложной антецедентой «зелёный» всегда. Без счётчиков `antecedent_true / checked` honesty matrix показывает не доказательство, а пустоту | специалист | мелочь (1.5д) |
| H4 | **Shrink не верифицирован ре-исполнением** | `--by choice` выдаёт «минимальный» кейс, который может не воспроизводить баг. Пользователь получает ложный артефакт и теряет день | оба | средне (2д) |
| H5 | **Drift fingerprint не классифицирован** | «Не совпало» без разделения input / engine / code / env / cassette → пользователь чинит не то. Строгие коды обязательны | оба | мелочь (1.5д) |
| H6 | **Нет quiescence-детектора и ограниченной liveness** | Все задачи заблокированы, таймеров нет → сим «завершился нормально». Целый класс багов (deadlock, потерянный wakeup, зависший retry) невидим, и это как раз то, что DST находит первым | специалист | мелочь (1д) |
| H7 | **crash без restart/персистентности** | `crash` = смерть без восстановления. Recovery-инварианты вакуумны, а durability-заявления ничем не подперты. Пока нет SimFS — это надо **явно** писать в honesty matrix, а не молчать | специалист | мелочь как honesty-строка, глубоко как модель |
| H8 | **Нет негативных контролей самого движка** | Нет корпуса заведомо-багованных SUT. Значит «0 контрпримеров» может означать «харнесс сломан». Тестировщик без самопроверки — не тестировщик | специалист | мелочь (1.5д) |

### MEDIUM

| # | Дыра | Комментарий | Цена |
|---|---|---|---|
| M1 | Coverage-guided explore / seed corpus | Случайный explore жжёт бюджет; нет ответа «какие ветки/состояния вообще достигнуты». Минимум — счётчики достижимости, не guidance | средне |
| M2 | NDJSON + богатые exit codes | CI не может отличить «баг» от «вакуум» от «движок упал» от «egress заблокирован» | мелочь (1д) |
| M3 | Семантика fault-ов недоописана | partition: симметричный? что с in-flight при heal — доставка или drop? mailbox bounded? tie-break равных дедлайнов? dupe×reorder композиция? | мелочь (docs) |
| M4 | Trace schema не версионирована/не канонизирована | float-форматирование, `repr` объектов, порядок dict → ложные drift. Нужен canonical encoder + `trace_schema_version` | мелочь-средне |
| M5 | Dual engine py/rust без parity gate | Скелет crates есть, wiring нет — но риск уже заявлен. Любой Rust-путь обязан быть выключен по умолчанию и включаться только при byte-equality на корпусе | мелочь как gate |
| M6 | Env capture неполон | `PYTHONHASHSEED`, TZ, locale, версии интерпретатора/пакетов, платформа — всё в манифест, иначе replay на другой машине «дрейфует» легально | мелочь |
| M7 | pytest plugin / adapters | Порог входа: люди не хотят переписывать тесты. Но плагин опасен — фикстуры тянут реальное время/сеть в envelope | средне |
| M8 | Нет разделения «баг SUT» vs «баг модели» | Нужны self-invariants движка: сохранение сообщений, монотонность VirtualClock, отсутствие создания сообщений из ниоткуда | мелочь |

### LOW

- **L1** MCP server — дистрибуция, не корректность. Ноль влияния на доверие к вердикту.
- **L2** HTML interactive console (интерактив поверх honesty.html) — приятно, не критично.
- **L3** Framework adapters (hypothesis/anyio/trio) — после плагина.
- **L4** Seed corpus registry / обмен корпусами между проектами.
- **L5** EN/RU глоссарий для новых терминов (choice, antecedent, drift, quiescence) — новичок спотыкается именно тут.

**Честно о «мелочи для новичка»:** новичку после 0.1.2 не хватает не фич, а **трёх строк вывода**: точная команда воспроизведения, что означает exit code, и «проверялось ли вообще то, что ты думаешь». Это H3+H5+M2, суммарно ~4 дня, и они дают больше, чем MCP+HTML вместе.

---

## PURPOSE_NUANCES

### Для кого
- Авторы **асинхронных/распределённых протоколов на Python**: retry/idempotency, дедупликация, очереди, leader election lite, репликация, workflow-движки, инвалидация кэша, exactly-once-иллюзии.
- Команды, которым нужен **воспроизводимый repro гонки в CI** без кластера, без chaos-infra, без флаки-тестов.
- Ревьюеры, которым нужен **артефакт**: seed + manifest + trace + минимальный choice-лог, а не «у меня упало».

### Не для кого (писать прямо в README, не мелким шрифтом)
- Не нагрузочный/перф-тестер: виртуальное время ничего не говорит о latency/throughput.
- Не формальная верификация: не заменяет TLA+/model checking, нет доказательства полноты.
- Не production chaos engineering: не трогает реальные хосты.
- Не fuzzer памяти/безопасности, не SAST.
- Не для multi-process / multi-thread SUT: envelope их не контролирует → fail-closed.
- **Не для durability-заявлений** в 0.1.x: диска в модели нет.
- Не для не-Python SUT.

### 5 микро-нюансов, закрыть в docs/CLI

**N1. Бюджет и смысл «не найдено».**
Бюджет — в `choices`/`steps`, не в секундах. Вывод обязан печатать: `budget_consumed`, `choices_explored`, `antecedents_hit`. Формулировка вердикта — `no_counterexample_in_budget`, никогда не «корректно».
CLI: футер каждого run + `docs/budget.md`.

**N2. Envelope: что контролируется, что нет, что триггерит отказ.**
Таблица трёх колонок: *controlled* (VirtualClock, SeedTree, Scheduler, SimNetwork, Cassette) / *tripwired* (wall clock, urandom, random, socket, threads, subprocess, hashseed) / *uncontrolled & unmodeled* (disk, GC-тайминги, реальный сеть-стек, skew часов между узлами).
CLI: `chronoforge doctor --envelope` печатает её же; `docs/envelope.md`.

**N3. Идентичность replay.**
Что входит в fingerprint v2 (seed, scheduler policy+версия, fault schedule, cassette hash, code hashes, env, trace schema). **Seed стабилен только внутри версии движка** — апгрейд легально меняет обход. При падении печатается *дословная* команда `chronoforge replay --manifest ... --strict`.
CLI: `docs/replay.md` + блок `REPRODUCE WITH:` в stderr.

**N4. Каталог семантики fault-ов.**
Для каждого: точная модель, границы, и что **не** моделируется. Обязательно: `crash` = терминация без restart (0.1.3); partition — симметричный, heal-семантика in-flight задана явно; mailbox — bounded/unbounded и что при переполнении; tie-break равных дедлайнов — детерминированный и задокументированный. Отдельно: «disk/durability/byzantine/clock-skew — не моделируются».
CLI: `chronoforge faults --explain drop` (EN/RU), `docs/faults.md`.

**N5. Словарь вердиктов и что не является багом.**
`verified` vs `unverified` shrink; `vacuous`; `quiescence_deadlock`; `envelope_violation`; `egress_blocked` — **это политика, а не баг SUT**; `ready=false` — всегда, это статус продукта, а не результат прогона.
CLI: `chronoforge explain exit 20`, `docs/verdict.md`, легенда в honesty.html.

---

## MUST_WAVE3

**Сборка `0.1.3 — Verdict Integrity`.** Тема одна: *вердикту можно верить*. Всё на Python. Никакого гипервизора. Rust — **не в must** (обоснование ниже).
Оценка: **≈13–16 чел-дней**, один релиз.

| ID | Что | Критерий готовности | Дни |
|---|---|---|---|
| W3.1 | **DeterminismGuard** (H1, M6) | Рантайм-патчи на wall clock / urandom / random / secrets / socket / threading / subprocess / os.fork. Срабатывание → немедленный `envelope_violation`, exit 30, дамп стека + имя нарушителя. `PYTHONHASHSEED` не задан → отказ с готовой командой | 2 |
| W3.2 | **Детерминированные бюджеты + RunManifest v1** (H2, M6) | Ни одного решения по wall-clock в explore/shrink/scheduler. Манифест捕获 весь env. Два прогона одного seed под разной нагрузкой машины → идентичный trace hash | 2 |
| W3.3 | **Drift codes** (H5, M4) | `classify(a,b)` → ровно один из: input / engine / code / env / cassette / trace_schema. Канонический энкодер trace (без адресов, стабильный float-формат, сортировка ключей) | 1.5 |
| W3.4 | **Vacuity ledger + API инвариантов** (H3) | `cf.invariant(name, antecedent, consequent)`. Счётчики checked/antecedent_true/consequent_checked. Если ни одна антецедента не сработала → вердикт `vacuous`, exit 20, **не 0** | 1.5 |
| W3.5 | **Quiescence + bounded liveness + self-invariants движка** (H6, M8) | Детектор «все ждут, таймеров нет» → exit 12. No-progress окно N вирт-тиков → exit 13. Self-invariants: сохранение сообщений, монотонность часов, детерминизм tie-break | 1 |
| W3.6 | **Shrink с верификацией ре-исполнением** (H4) | ddmin по ChoiceLog, каждый кандидат **реально переисполняется**; принимается только при совпадении failure signature. Не сошёлся → `unverified`, отдаём исходный лог, exit 11 | 2 |
| W3.7 | **NDJSON v1 + EXIT_CODES v1 + verdict.json** (M2, N1, N5) | Стабильная схема событий, монотонные `(tick, seq)`. `verdict.json` c `ready=false` всегда. Таблица кодов зафиксирована и покрыта тестами | 1 |
| W3.8 | **Негативные контроли: bugcorpus 5/5** (H8) | 5 заведомо-багованных SUT (dupe-apply, lost-wakeup, reorder-инвариант, retry-storm, deadlock). Каждый обязан давать exit 10 + verified shrink. Пустой SUT обязан давать 20 | 1.5 |
| W3.9 | **claims.json ↔ fingerprint + honesty-строки** (H7, N2, N4) | Honesty matrix машиночитаема, привязана к fingerprint прогона. Явные строки `durability: not_modeled`, `crash_restart: not_modeled`, `multi_thread: fail_closed` | 1 |
| W3.10 | **Docs N1–N5 EN/RU + глоссарий** | Пять документов + `explain` для каждого нового кода | 1.5 |

### Rust — явное решение
Единственный теоретический выигрыш сейчас — canonical trace hashing на >10⁶ событий. Re-exec при shrink упирается в **Python SUT**, не в хеш, поэтому ускорение там нулевое. Порядок действий в 0.1.3:
1. Добавить бенч `bench/hash_share.py`, измеряющий долю хеширования в рантайме.
2. **Порог: >15%** — только тогда wiring в Wave4.
3. До этого: `crates/chronoforge_core` остаётся скелетом, `cargo test` в CI, флаг `--engine rust-hash` существует, но **по умолчанию off** и при включении требует byte-equality на parity-корпусе, иначе exit 32 (fail-closed).

### Явные non-goals сборки
MCP, PyO3-scheduler, SimFS/disk faults, coverage-guided explore, pytest plugin, интерактивный HTML, полный schedule-level shrink.

---

## BUILD_SPEC

### Файлы (новые/изменённые)

```
chronoforge/
  guard.py            NEW  DeterminismGuard, tripwire registry, ViolationReport
  envelope.py         NEW  RunManifest v1, capture_env(), fingerprint_v2()
  budget.py           NEW  ChoiceBudget, StepBudget (no wall clock anywhere)
  vacuity.py          NEW  InvariantSpec, VacuityLedger
  liveness.py         NEW  QuiescenceDetector, NoProgressWindow, engine self-invariants
  drift.py            NEW  DriftCode, classify(manifest_a, manifest_b)
  verdict.py          NEW  verdict.json writer (ready=false invariant)
  claims.py           CHG  honesty matrix -> claims.json, bound to fingerprint
  shrink/choice_dd.py NEW  ddmin over ChoiceLog + re-exec verification
  shrink/predicate.py NEW  FailureSignature (stable across re-exec)
  io/ndjson.py        NEW  event writer, schema v1
  io/canonical.py     NEW  canonical trace encoder (no ids/addresses, stable floats)
  exit_codes.py       CHG  taxonomy v1
  api.py              CHG  cf.invariant / cf.antecedent / cf.note
  cli.py              CHG  run/replay/explore/shrink/doctor/claims/faults/explain
schemas/
  manifest.v1.json  events.v1.json  verdict.v1.json  claims.v1.json
tests/
  test_guard_*.py  test_budget_determinism.py  test_manifest_roundtrip.py
  test_drift_matrix.py  test_vacuity.py  test_liveness.py
  test_shrink_verify.py  test_ndjson_schema.py  test_exit_codes_matrix.py
  test_claims_binding.py  test_rust_parity_gate.py  test_replay_strict.py
tests/bugcorpus/
  b01_dupe_apply.py  b02_lost_wakeup.py  b03_reorder_invariant.py
  b04_retry_storm.py  b05_deadlock.py    b00_empty.py
bench/hash_share.py
docs/{budget,envelope,replay,faults,verdict}.{en,ru}.md
crates/chronoforge_core/  (skeleton + parity corpus fixture only)
```

### Exit codes v1 (фиксируется, ломать нельзя)

| Код | Имя | Смысл |
|---|---|---|
| 0 | `NO_COUNTEREXAMPLE_IN_BUDGET` | бюджет исчерпан, **не вакуумно**, envelope чист |
| 10 | `COUNTEREXAMPLE_VERIFIED` | баг воспроизведён ре-исполнением |
| 11 | `COUNTEREXAMPLE_UNVERIFIED` | найден, но shrink/replay не подтвердил |
| 12 | `QUIESCENCE_DEADLOCK` | все заблокированы, таймеров нет |
| 13 | `LIVENESS_NO_PROGRESS` | нет прогресса N вирт-тиков |
| 20 | `VACUOUS` | ни одна антецедента не сработала |
| 30 | `ENVELOPE_VIOLATION` | триггер детерминизма |
| 31–35 | `REPLAY_DRIFT_{INPUT,ENGINE,CODE,ENV,CASSETTE}` | строгая классификация |
| 36 | `REPLAY_DRIFT_TRACE_SCHEMA` | несовместимая схема trace |
| 40 | `ENGINE_ERROR` | внутренний сбой (никогда не 0) |
| 41 | `RESOURCE_LIMIT` | trace/OOM/лимит ре-исполнений |
| 50 | `POLICY_EGRESS_BLOCKED` | OfflineGuard/SSRF — **не баг SUT** |
| 60 | `USAGE_CONFIG` | ошибка конфигурации |

### Команды

```bash
# 0. Окружение: fail-closed
export PYTHONHASHSEED=0
python -m chronoforge doctor --strict --envelope

# 1. Прогон с манифестом и машинным выводом
python -m chronoforge run --sut examples/kv.py --seed 7 \
  --net local --budget-choices 50000 \
  --manifest out/manifest.json --ndjson out/events.ndjson \
  --verdict out/verdict.json

# 2. Поиск
python -m chronoforge explore --sut examples/kv.py --seed 7 \
  --budget-choices 200000 --max-failures 1 --out out/

# 3. Минимизация с обязательной верификацией
python -m chronoforge shrink --trace out/trace.bin --by choice \
  --verify --max-reexec 512 --out out/shrunk.json

# 4. Строгое воспроизведение
python -m chronoforge replay --manifest out/manifest.json --strict \
  --expect-fingerprint out/manifest.json:fingerprint

# 5. Прозрачность
python -m chronoforge claims --json
python -m chronoforge faults --explain partition --lang ru
python -m chronoforge explain exit 20

# 6. Rust: только скелет + гейт
cargo test -p chronoforge_core
python bench/hash_share.py --trace out/trace.bin
```

### Тесты (цель: 36 существующих + ≥42 новых, все зелёные)

**Guard / envelope**
- `test_guard_wallclock_tripwire` → 30
- `test_guard_urandom_tripwire` → 30
- `test_guard_random_module_tripwire` → 30
- `test_guard_thread_spawn_fail_closed` → 30
- `test_guard_subprocess_fail_closed` → 30
- `test_guard_socket_egress_policy` → 50
- `test_hashseed_unset_refuses_with_command` → 60
- `test_env_capture_complete` (TZ/locale/versions/platform в манифесте)

**Детерминизм / replay**
- `test_budget_choices_deterministic_under_load` — два прогона, во втором искусственно замедленный SUT → идентичный trace hash
- `test_no_wallclock_in_decision_path` — monkeypatch `time.*` на бросающий, прогон обязан пройти
- `test_manifest_roundtrip`
- `test_drift_matrix` (параметризован по 6 классам → 6 разных кодов)
- `test_replay_strict_rejects_engine_version_bump` → 32
- `test_canonical_trace_stable_across_dict_order`
- `test_seed_stability_policy_documented` (manifest pins engine version)

**Вакуум / вердикт**
- `test_antecedent_false_yields_20_not_0`
- `test_vacuity_ledger_counts_exact`
- `test_partial_vacuity_reported_per_invariant`
- `test_verdict_ready_always_false`
- `test_claims_fingerprint_equals_manifest_fingerprint`
- `test_honesty_rows_durability_not_modeled`

**Liveness / движок**
- `test_quiescence_deadlock_detected` → 12
- `test_no_progress_window` → 13
- `test_selfinvariant_message_conservation`
- `test_selfinvariant_clock_monotonic`
- `test_equal_deadline_tiebreak_deterministic`

**Shrink**
- `test_shrink_verified_by_reexec`
- `test_shrink_rejects_nonreproducing_candidate`
- `test_shrink_budget_exhausted_marks_unverified` → 11
- `test_failure_signature_stable_across_reexec`

**IO / коды**
- `test_ndjson_schema_valid` (jsonschema)
- `test_ndjson_tick_seq_monotonic`
- `test_exit_codes_matrix` (параметризован по всей таблице)
- `test_engine_error_never_exits_zero`

**Негативные контроли (самопроверка движка)**
- `test_bugcorpus_b01..b05_each_yields_10_and_verified_shrink` (5 тестов)
- `test_bugcorpus_b00_empty_yields_20`

**Rust**
- `test_rust_hash_off_by_default`
- `test_rust_hash_parity_or_exit_32`

### CI-гейты сборки (все обязательны, fail-closed)

```
G1  pytest: 36 старых + ≥42 новых зелёные (py3.11, py3.12 × ubuntu, macos)
G2  bugcorpus: 5/5 → exit 10, каждый с verified shrink
G3  b00_empty → exit 20 (движок не умеет «зеленеть» на пустоте)
G4  double-run determinism: identical trace hash под разной нагрузкой
G5  drift matrix: 6 классов → 6 различных кодов
G6  guard: все tripwire-тесты fail-closed
G7  cargo test зелёный; --engine rust-hash off by default
G8  verdict.ready == false во всех артефактах; claims.fingerprint == manifest.fingerprint
G9  schemas/*.json валидируют все эмитируемые артефакты
```

Не прошёл любой гейт → релиз не собирается, `ready=false` остаётся.

---

## LATER

Сознательно отложено, с причиной — чтобы отложение не читалось как забывчивость.

| Что | Волна | Почему не сейчас |
|---|---|---|
| **SimFS + disk faults** (fsync-lie, torn write, partial write, reorder writes, crash→restart) | W4 | Это отдельная подсистема + durability-инварианты. В 0.1.3 закрываем **честной строкой** `durability: not_modeled`, а не половинчатой моделью |
| **Coverage-guided explore + seed corpus registry** | W4 | Сначала нужен вакуум-ledger и достижимость (W3.4), иначе нечем измерять выигрыш guidance |
| **Real PyO3 wiring + full py/rust parity** | W4+ | Гейт: `bench/hash_share.py` >15%. До замера — преждевременная оптимизация с риском расхождения движков |
| **Полный schedule-level shrink** (re-exec решений планировщика, не только choice-лога) | W4 | W3.6 даёт *верифицированный* choice-shrink; schedule-level требует стабильного scheduler-протокола и стоит дороже |
| **pytest plugin + adapters (trio/anyio/hypothesis)** | W5 | Фикстуры тянут реальное время/сеть — сначала должен окрепнуть DeterminismGuard, иначе плагин станет генератором exit 30 |
| **MCP server** | W5 | Дистрибуция. Ноль влияния на доверие к вердикту |
| **Интерактивная HTML-консоль** | W5 | honesty.html + NDJSON уже покрывают чтение; интерактив — UX-слой поверх стабильной схемы |
| **Clock skew между узлами, byzantine faults, асимметричные partition** | W5+ | Требуют per-node clock и модели доверия; сейчас усложнят envelope раньше, чем окупятся |
| **Multi-process / multi-thread SUT** | не планируется в 0.x | Fundamental envelope boundary. Ответ — fail-closed, а не иллюзия контроля |
| **Перф/масштаб (10⁷+ событий), распределённый запуск прогонов** | W6 | Оптимизация после того, как вердикт стал надёжным |

---

**Итог:** после 0.1.2 продукт умеет *генерировать* сценарии, но ещё не умеет **гарантировать смысл своего «не найдено»**. Wave 3 не добавляет новых миров — она делает существующие проверяемыми: envelope enforced, бюджет детерминирован, вакуум видим, shrink верифицирован, дрейф классифицирован, движок проверен на известных багах. Всё остальное — после того, как вердикту можно верить. `ready=false`.
