# Qwen Max wave12

Runner: qwen4-max @ https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1

# DUP ChronoForge 0.1.12 — peers/gaps → wave12

Позиция: `ready=false` (константа релиза), fail-closed по умолчанию, вердикты только `no_violation_found | violation | inconclusive`. BlackBox — sibling, контракт через мост, не merge. Новых сторонних зависимостей не вводим (install A/B/C не ломаем).

---

## PEERS_GAPS

| Peer | Что у них реально сильно | Наша дыра | Ранг |
|---|---|---|---|
| **Antithesis** | детерминизм на уровне всей ОС (планировщик, clock, ASLR, syscall-interleave), автономный долгий поиск + каталог свойств | нет гипервизора (open, вне wave12); нет **автономного корпуса** и triage-дедупа находок; нет каталога свойств — свойства размазаны по кейсам | **high** (частично закрывается локально: env-envelope + multiverse) |
| **FoundationDB sim** | simulated disk/network/time, buggify, crash-recovery как первоклассный сценарий, machine-readable trace | **disk_durability open**: нет модели reorder/torn/lost-in-flight/fsync-lie, нет инварианта «reopen после crash»; failpoints есть, но нет учёта **armed vs hit vs never-hit** | **high** |
| **Jepsen / Elle** | независимый чекер истории, аномалии G0/G1a/G1b/G1c/G2-item, минимальный свидетель-цикл, семантика `info` (неопределённый исход) | **elle_history_checker open**: нет `history_schema`, нет записи invoke/ok/fail/info в бандл, нет witness. Тонкость: `fail ≠ не было` — без этого чекер врёт | **high** |
| **Hypothesis + stateful** | shrink по последовательности правил, example DB, explain-phase, health checks, стабильность минимума | `shrink_verify` есть, но нет **метрик качества shrink** (идемпотентность, длина, стабильность между seed), нет cross-branch shrink, нет per-rule precondition/invariant-after-step | **med-high** |
| **Temporal replay** | локализация первой дивергенции, version markers/patching, replay-only режим с запретом side-effects | `replay_contract_version=1` есть, но: нет `divergence_point` (индекс + expected/actual digest), нет **гейта побочных эффектов в replay**, нет явного отказа на бандле другой версии контракта | **high** |
| **Playwright / cassette (VCR)** | явная политика матчинга, нормализация запросов, unused interactions, provenance записи | strict-schema есть, но нет **политики матчинга** (порядок, дубли, unmatched), нет unused→vacuity, нет привязки кассеты к digest бандла, редaction не гарантированно стабилен | **med** |

Сквозные дыры (не привязаны к одному peer):
- **Портабельность артефакта**: `unix_portable_tar` open → байт-в-байт между ubuntu/windows не доказан. **high** (блокирует доверие ко всем digest).
- **Env-детерминизм**: `varied_env_envelope` open → `PYTHONHASHSEED`, TZ, locale, порядок ФС не проверены кросс-процессно. **high**.
- **fork_multiverse** open → explore линеен, ветвление не исследуется. **med**.
- `rust_accel`, `macos_ci_queue`, `egress_ip_pin`, `hypervisor` — **low для wave12** (не локально / не без сети / не без тулчейна).

---

## MUST_WAVE12 (7 пунктов, всё локально, без гипервизора, без обязательного PyPI)

**M1. `disk_durability` v0 — simulated block device + crash/reopen.**
По-простому: «выключаем свет» посреди записи и смотрим, что осталось.
Специфика: барьеры fsync, reorder только внутри не-барьерного окна, torn write по секторам, lost-in-flight, `fsync_lie` как **объявленная** модель. Инвариант: после reopen подтверждённая запись не потеряна, если модель не объявлена лгущей; при `fsync_lie=true` находка = «SUT опирается на честный fsync», `fault_declared=true`. Recovery обязан читать с устройства, а не из кэша; повторный recovery идемпотентен.

**M2. `history_checker` v0 — свой, не копия Elle.**
По-простому: проверяем, что параллельные операции складываются в непротиворечивый порядок.
Специфика: `history_schema_version=1` (invoke/ok/fail/info, process, value provenance), модели `list-append` и `rw-register`, аномалии G0/G1a/G1b/G1c/G2-item, минимальный цикл-свидетель. `fail`/`info` = неопределённость, realtime-рёбра только ok→invoke разных процессов. Дубли значений в list-append → отказ входа (иначе чекер unsound). Только stdlib, свой DFS/Tarjan.

**M3. `unix_portable_tar` + портабельность бандла.**
По-простому: один и тот же бандл — одинаковые байты на Linux и Windows.
Специфика: USTAR без pax/GNU-longname, uid/gid=0, uname/gname="", mtime=0, mode нормализован, сортировка по POSIX-пути, без dir-entries/symlink/hardlink, LF, без BOM, JSON `sort_keys` + фиксированные separators, без float. Zip — отдельно (fixed date_time, без ZIP64); tar↔zip сравниваем **по content-digest, не по байтам архива**. Коллизии имён по регистру → отказ.

**M4. `varied_env_envelope` + det-canary.**
По-простому: тот же seed в другом окружении должен дать тот же след.
Специфика: матрица `PYTHONHASHSEED` (0/1/random), TZ, locale, cwd, разделитель пути, порядок `os.listdir`. Кросс-процессный repeat, сравнение event-digest, **локализация первой дивергенции** с blame-полем (какой источник недетерминизма: set-iteration / wall-clock / fs-order / hash).

**M5. Replay-контракт 1.1: дивергенция + гейт side-effects.**
По-простому: при повторе показываем точное место расхождения и запрещаем «сходить в реальный мир».
Специфика: `divergence_point{index, expected_digest, actual_digest, event_kind}`; перехват `time.time/monotonic`, `random`, `os.urandom`, socket, subprocess, threading в replay → fail-closed; бандл с иным `replay_contract_version` → **явный отказ**, не тихий апгрейд; replay не пишет кассеты.

**M6. `fork_multiverse` v0 — ограниченный.**
По-простому: пробуем несколько развилок, а не одну линейную историю.
Специфика: fork в точках решения, dedup по каноническому state-digest (без `id()`/адресов), caps: `max_depth`, `max_states`, бюджет 42 сохраняется с per-branch учётом. Cross-branch shrink **обязан pin-ить путь ветки** и перепроверяться в исходной ветке. Отчёт: branch coverage + vacuity по ветке; исчерпан бюджет → `inconclusive`, не «чисто».

**M7. Политика матчинга кассет + provenance.**
По-простому: кассета должна явно сказать, что делать с неожиданным запросом.
Специфика: `cassette_match_version=1`, нормализация (method/path/query/sort headers/body), политика порядка `strict_sequence|multiset`, unmatched → fail-closed, unused interactions → vacuity-сигнал (в `--strict` → ошибка), редaction **до** digest и стабильный, привязка `recorded_under{version, bundle_digest}`.

**Линия реза (честно):** если не влезает — M6 переносится в 0.1.13 целиком. M2 и M3 не режутся: без них остальные отчёты нечем проверить и нечем сравнить.
Порядок: M3 → M4/M5 → M1/M2 → M7 → M6.

---

## BUILD_SPEC

### Файлы
```
chronoforge/sim/disk.py            SimBlockDevice: sectors, barriers, flush, snapshot/reopen
chronoforge/sim/durability.py      модели: reorder|torn|lost|fsync_lie; crash_at
chronoforge/history/schema.py      history_schema_version=1, валидация, reject-правила
chronoforge/history/checker.py     list-append, rw-register, граф, циклы (stdlib)
chronoforge/history/witness.py     минимальный цикл, сериализация свидетеля
chronoforge/bundle/tar.py          det_tar writer/reader (USTAR)
chronoforge/bundle/portability.py  content-digest, tar↔zip equality, name-collision reject
chronoforge/env/envelope.py        env_envelope_version=1, матрица
chronoforge/env/canary.py          cross-process repeat + blame
chronoforge/replay/divergence.py   divergence_point
chronoforge/replay/side_effects.py gate (fail-closed)
chronoforge/replay/compat.py       refuse при ином contract_version
chronoforge/explore/multiverse.py  fork/dedup/caps/budget
chronoforge/explore/state_digest.py
chronoforge/cassette/matcher.py    cassette_match_version=1
chronoforge/cassette/provenance.py
chronoforge/exit_codes.py          единый реестр
docs/{EXIT_CODES,HISTORY_SCHEMA_V1,DURABILITY_MODEL,PORTABLE_BUNDLE,ENV_ENVELOPE,REPLAY_CONTRACT_1_1,CASSETTE_MATCH}.md
```
Каждый новый отчёт несёт: `schema_version`, свой `*_version`, `budget_spent`, `vacuity`, `assumptions`, `ready=false`, `next_steps`. MCP `version` перечисляет все контрактные версии.

### CLI
```
chronoforge durability-sim --case ID --model reorder|torn|lost|fsync_lie --crash-at N --seed S --json
chronoforge history-check  --history F --model list-append|rw-register [--strict-indeterminate] --json
chronoforge bundle-portable --in B --out T --format tar|zip [--check|--bless --reason "..."]
chronoforge env-canary     --case ID --repeat 3 --matrix default --json
chronoforge replay-diff    --bundle B [--against B2] --json
chronoforge multiverse     --case ID --budget 42 --max-depth D --max-states N --json
chronoforge cassette-check --cassette C --run-log L --policy strict|lenient --json
```
`--bless` (перегенерация golden) — только с `--reason` и записью в `honesty_ledger`; молча не перезаписываем.

### MCP (паритет 1:1, все — с `dry_run`, `case_id`, path-reject, redaction)
`durability_sim`, `history_check`, `bundle_portable`, `env_canary`, `replay_diff`, `multiverse`, `cassette_check`.
- Чекеры — `readOnlyHint=true`; `multiverse` — жёсткие caps + timeout, без fork-бомб.
- `doctor` обязан перечислять новые инструменты; `honesty` — новые гейты; `repro.emit_env/emit_script` — для M1/M4/M6.
- В payload нет wall-clock; любые недетерминированные поля исключены из digest и помечены.
- Ошибка → структурированный `error_code`, зеркалящий exit code.

### Exit codes (44/45 заняты)
| code | error_code |
|---|---|
| 46 | `durability_violation` |
| 47 | `history_anomaly` |
| 48 | `history_input_invalid` |
| 49 | `bundle_not_portable` |
| 50 | `env_divergence` |
| 51 | `replay_divergence` |
| 52 | `replay_side_effect_denied` |
| 53 | `cassette_mismatch` |
| 54 | `explore_incomplete` (бюджет/покрытие ниже floor → `inconclusive`) |

Перед реализацией — сверить фактическую занятость 46+; при конфликте сдвинуть блок целиком, коды не переиспользовать. Реестр один, `docs/EXIT_CODES.md` генерируется из него.

### Тесты (pytest, из исходников, без сети)
- `test_durability_sim.py`: reorder/torn/lost/lie × crash_at; reopen-инвариант; идемпотентный recovery; `fsync_lie` даёт `fault_declared=true`.
- `fixtures/history/*.json` + `test_history_checker.py`: по фикстуре на G0/G1a/G1b/G1c/G2-item, чистая история, `info`-история → `inconclusive` (не аномалия), дубли значений → 48, witness минимален и воспроизводим.
- `test_portable_bundle.py`: байт-в-байт tar на ubuntu/windows против `tests/golden/portable_bundle.sha256`; symlink/longname/регистр-коллизия → 49; tar↔zip по content-digest.
- `test_env_canary.py`: subprocess × матрица; намеренно недетерминированный кейс-канарейка → 50 + верный blame.
- `test_replay_divergence.py`: индекс первой дивергенции; каждая категория side-effect → 52; чужой contract_version → отказ.
- `test_multiverse.py`: dedup по digest, caps, бюджет-учёт, cross-branch shrink перепроверяется в исходной ветке; исчерпание → 54.
- `test_cassette_matcher.py`: unmatched → 53; unused → vacuity (lenient) / 53 (strict); редaction не меняет digest между прогонами.
- Сквозные: `test_exit_codes_unique.py`, `test_mcp_surface.py` (doctor/version列出 все), `test_no_network.py` (socket-guard), `test_reports_ready_false.py`, `test_no_pass_verdicts.py` (запрет лексики PASS/soak в отчётах).
- CI: существующие ubuntu+windows, запуск `python -m pytest -q` из checkout; новых deps нет.

### Мельчайшие нюансы (ловушки, которые ловим тестом)
- USTAR: имя >100 символов → отказ, а не GNU-longname; pax-заголовки ломают байт-равенство.
- Zip и tar никогда не равны побайтово — сравниваем содержимое.
- `PYTHONHASHSEED` влияет на порядок set/frozenset → сортировка на границе сериализации, не на границе сравнения.
- Windows: `\r\n` в `emit_script` (объявляем LF явно), порядок `os.listdir`, длинные пути, регистронезависимые коллизии.
- Elle-семантика: `fail` не означает «не было»; realtime-рёбра только между ok и invoke разных процессов; порядок версий rw-register — из provenance значений, не из времени.
- Durability: fsync файла ≠ fsync каталога (rename), атомарность rename, torn-сектор по checksum, reorder только вне барьера.
- Replay: «digest не сошёлся» без индекса — не отчёт; кассеты в replay не пишутся.
- Multiverse: state-digest без `id()`/адресов; минимум, найденный в другой ветке, обязан перепроверяться в исходной.
- Кассета: редaction после digest = плавающие digest; политика дублей объявляется, не угадывается.

---

## LATER

- **hypervisor / OS-level determinism** (Antithesis-класс): планировщик, clock, ASLR, syscall-interleave — отдельный трек, не в 0.1.x.
- **rust_accel**: ускорение explore/checker; только после того, как эталонные digest зафиксированы Python-версией.
- **macos_ci_queue**, **egress_ip_pin** (allowlist + пиннинг), реальная durability на живых ФС (FUA/barrier probing) — требуют инфраструктуры/привилегий.
- **Elle-full**: SSI, предикаты/фантомы (полный G2), multi-node nemesis (партиции, clock skew).
- **fork_multiverse full**: полное клонирование состояния, snapshot/restore процесса.
- **Автономный корпус + triage-дедуп** находок, каталог свойств/спека-язык, coverage-guided поиск.
- **Temporal-класс**: version markers / patching API для апгрейда сценариев; UI-трассировщик (Playwright-класс).
- **Дистрибуция**: PyPI-публикация, подписи/аттестации, SBOM — только как опция, install A/B/C остаётся.
- **BlackBox**: расширение моста строго через контракт `import-blackbox` + `BLACKBOX_BRIDGE`, sibling-репозиторий, без слияния кодовых баз.
