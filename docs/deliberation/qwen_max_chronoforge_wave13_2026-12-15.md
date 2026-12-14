# Qwen Max — ChronoForge wave13

**Runner: qwen4-max @ https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1**

---

## PEERS_GAPS

| peer | что есть у peer | чего нет / слабо у ChronoForge | severity |
|---|---|---|---|
| Antithesis / OpenThesis | детерминированный гипервизор, весь стек в одном seed-адресуемом времени, ветвление состояния мира | нет изоляции рантайма; ветвление только fork-lite поверх `WorldState`, произвольные мутабельные объекты вне контракта | high (вне волны, честно LATER) |
| TigerBeetle VOPR | явный бюджет симуляции (logical time), swarm-режим, воспроизводимость по одному seed+commit | нет логического бюджетного контракта на мир/ветку; fanout не ограничен → OOM как «недетерминизм» | high |
| FoundationDB sim (Flow/sim2) | контракт «весь I/O через симулированный транспорт», сеть/диск/время под одним контроллером | I/O перехват частичный: egress не deny-by-default, диск вне модели, время течёт из `time.time` в непокрытых путях | high |
| Hairspring | инъекция сбоев как первоклассная сущность с расписанием и воспроизведением | failpoints есть, но нет расписания «мир × шаг × точка» и нет учёта hit-count в bundle | med |
| faultline / Moonpool / Moirae | планировщик как объект: детерминированный interleave, контроль конкурентности | interleave зависит от `asyncio`/потоков хоста; нет seeded scheduler-а и нет записи порядка решений | high |
| Jepsen / Elle | полная история → DSG (ww/wr/rw), циклы как witness, уровни изоляции, realtime-edges | history-check lite = два частных детектора; нет графа, нет witness-цикла, «нет нарушения» звучит как «корректно» | high |
| Hypothesis / ddmin | shrinking с гарантиями прогресса, стабильные минимальные контрпримеры, БД примеров | shrink_hash есть, но нет声明 «локальный минимум», нет стабильности между версиями/процессами, нет реестра примеров | med |
| dup-blackbox / proofpack (siblings) | внешний контур наблюдения/свидетельств, формат обмена | `import-blackbox` не пинит версию формата и не проверяет происхождение; граница продуктов не описана в docs | med |

---

## VULNS

**Технические**

| # | уязвимость | severity |
|---|---|---|
| T1 | Детерминизм не имеет границ: `PYTHONHASHSEED`, TZ/locale, `cpu_count`, число воркеров, `uuid4`, `os.urandom`, `time.time`, порядок итерации set — не запечатаны и не сравниваются при replay | high |
| T2 | fork-lite: наследование мутабельных объектов вне `WorldState` → cross-world aliasing; «нарушение» может быть артефактом инструмента | high |
| T3 | Нет caps на ветвление (fanout/depth/live worlds/steps) → OOM/зависание выглядит как баг агента | high |
| T4 | history-check lite при неполной истории (unknown read, потерянная версия) выдаёт «нет нарушения» вместо `inconclusive` | high |
| T5 | Egress не закрыт: агент/библиотека может уйти в сеть в replay; DNS-резолв не детерминирован; retry/backoff тянет реальное время | high |
| T6 | Redaction только по ключам cassette: значения в body, query-параметры, заголовки `Authorization/Cookie`, URL с токеном — утекают в bundle | high |
| T7 | tar не канонический: uid/gid/mtime/порядок записей/абсолютные пути/symlink → bundle не переносим и не хеш-стабилен | med |
| T8 | `failure_id`/`shrink_hash` не заявлены как стабильные между версиями и процессами; нет политики совместимости | med |
| T9 | honesty ledger append-only, но без hash-chain → правка задним числом не обнаруживается | med |
| T10 | Диск вне модели: `fsync`/порядок записей не наблюдаются, но docs не запрещают читать результат как durability-вывод | med (sim — LATER, запрет формулировок — MUST) |

**Продукт / контур**

| # | уязвимость | severity |
|---|---|---|
| P1 | PyPI sdist ≠ wheel ≠ git tag по содержимому; нет шага сверки, нет инструкции проверки attestation пользователем | high |
| P2 | Glama/Serverdex карточки живут отдельно от `version`: версия и формулировки возможностей расходятся с пакетом | med |
| P3 | MCP-контракт не зафиксирован: имена тулов/поля ответа могут поехать без schema_version → ломает чужие клиенты | high |
| P4 | CI не проверяет «чистую установку»: тесты идут из репо, а не из собранного wheel → install-path баги невидимы | high |
| P5 | Exit codes не таблицей; CI трактует «ничего не найдено» и «inconclusive» одинаково зелёным | high |
| P6 | `import-blackbox` без пина версии формата и без проверки происхождения артефакта | med |
| P7 | Нет запрета сети в тестах самого ChronoForge → случайный реальный запрос в CI | med |

**UX**

| # | уязвимость | severity |
|---|---|---|
| U1 | Нет пути «5 минут»: новичок после `pip install` не знает первую команду и что должен увидеть | high |
| U2 | MCP-конфиг в docs с `chronoforge-mcp` из PATH → в venv/pipx/uv не находится; нет варианта `python -m` с абсолютным интерпретатором | high |
| U3 | Ошибки без `next_steps` и без якоря в docs; `doctor` не объясняет, что чинить | med |
| U4 | Нет «для кого / не для кого» → продукт читают как distributed correctness prover | high |
| U5 | `ready=false` не объяснён в UI/CLI: выглядит как «сломано», а не как политика | med |
| U6 | Нет глоссария (мир, ветка, envelope, pin, shrink, witness) и нет «что означает отсутствие нарушения» | med |

---

## PURPOSE_TIGHTEN

**Для кого:** автор Python-агента/оркестратора, который хочет локально, офлайн, по одному seed воспроизвести конкретный сбой своего кода и получить минимальный контрпример + переносимый bundle. **Не для кого:** для доказательства распределённой корректности, durability диска, изоляции БД уровня Jepsen, нагрузочного/перф-тестирования, оценки качества LLM-ответов, песочницы для недоверенного кода.

Микро-нюансы, которые ещё не закрыты docs/CLI (по 1–2 предложения):

1. **Детерминизм ограничен envelope.** Вне запечатанного envelope replay — другой эксперимент; жёсткий дрейф отказывает, мягкий помечает результат как деградированный.
2. **«Нарушение не найдено» ≠ корректность.** Формулировка всегда «в пределах N логических шагов, модели M и бюджета B»; CLI печатает это рядом с verdict.
3. **fork-lite ≠ снапшот произвольного состояния.** Изолируется только `WorldState`; всё, что агент держит вне него (модульные глобалы, кэши, файловые дескрипторы), общее и это документируется как ограничение.
4. **Caps-hit — не результат о мире.** Исчерпание бюджета ветвления — отдельный исход, а не «ветка безопасна».
5. **shrink — локальный минимум.** Минимальность не гарантирована; `shrink_hash` стабилен только при совпадении envelope+версии контракта.
6. **Elle-lite — граф, не вердикт изоляции.** По умолчанию без realtime-edges; вывод «цикл в ww/wr/rw» или «ациклично в рамках модели», никогда «serializable».
7. **Egress pin ≠ сетевая изоляция.** Guard живёт в Python-слое; subprocess и C-расширения его обходят — это пишется прямо, без обещания sandbox.
8. **Redaction ≠ DLP.** Чистятся известные ключи/заголовки/параметры; секрет внутри тела ответа или в логах агента — ответственность пользователя, есть `--scan-secrets` как эвристика, не гарантия.
9. **Bundle ≠ аттестация.** Канонический tar доказывает внутреннюю согласованность и переносимость, но не факт запуска на конкретной машине и не время.
10. **MCP-сервер исполняет код пользователя с его правами.** Это инструмент разработчика, не граница безопасности.
11. **import-blackbox — формат обмена, не слияние.** Общий рантайм/общий сервер не планируется; версия формата пинится, происхождение проверяется.
12. **CPython 3.10–3.12, один процесс, кооперативный планировщик.** Minor-версия Python — жёсткая часть envelope; смена = новый pin.
13. **`ready` всегда `false`.** Это политика честности релиза, а не индикатор сбоя; поле сопровождается списком открытых gaps.
14. **exit 10 (inconclusive) — не зелёный.** CI обязан считать его отдельным, не-успешным исходом.

---

## MUST_WAVE13

Семь пунктов, одна сборка **0.1.13**, всё локально и офлайн.

### M1. `env_envelope_v1` — запечатывание и дрейф
- **Что:** канонический envelope (python impl/minor/build, realpath интерпретатора, platform/libc, `PYTHONHASHSEED`, TZ+tzdb, LC_ALL/LANG, worker_count, scheduler_id, master_seed, clock_policy, uuid/urandom policy, umask, recursionlimit, sorted dist-freeze hash, allowlist-env hash) → `envelope_hash = sha256(canonical_json)`. Классификация дрейфа: `hard` (seed, hashseed, workers, scheduler, clock, python minor) / `soft` (patch, cwd, hostname).
- **Зачем:** без границ детерминизма любой replay-claim — ложь (T1).
- **Файлы:** `src/chronoforge/env/envelope.py`, `env/drift.py`, `env/canonical.py`, `schemas/envelope_v1.json`, `docs/ENVELOPE.md`.
- **Exit:** hard drift → `5`; soft drift → `0`/`4` + `envelope_drift_soft=true` в bundle и в honesty-ответе; неизвестное поле envelope → `9`.
- **Как не соврать:** claim `determinism_bounded_by_envelope_v1`; `not_claimed: ["determinism_outside_envelope","cross_python_version_replay"]`. `--rebase-envelope` создаёт **новый** case pin и помечает старый `failure_id` как `not_comparable`; флага «игнорировать hard drift» не существует.

### M2. `multiverse_caps_lite` + детерминированный admission
- **Что:** бюджеты `max_worlds`, `max_fork_depth`, `max_live_worlds`, `max_steps_per_world`, `max_total_steps`; детерминированный планировщик (порядок = hash(master_seed, step_index, world_id), без wall-clock/`id()`/set-итерации); отказ на fork при превышении — явный, не тихий; `WorldState` граница + probe на aliasing.
- **Зачем:** OOM/зависание перестают маскироваться под баг агента; ветвление становится воспроизводимым (T2, T3).
- **Файлы:** `src/chronoforge/multiverse/caps.py`, `multiverse/scheduler.py`, `multiverse/world.py`, `schemas/caps_v1.json`, `docs/CAPS.md`.
- **Exit:** превышение → `6` с `cap_id`, `world_id`, `step_index`; обнаруженный aliasing → `1` (вина инструмента, не пользователя).
- **Как не соврать:** claim `bounded_deterministic_branching_lite`; `not_claimed: ["full_state_snapshot","hypervisor_isolation","arbitrary_object_cow"]`. Если shrink упёрся в caps — `shrunk_under_caps=true`, минимальность не заявляется. Wall-watchdog, если сработал, пишет `nondeterministic_abort=true`.

### M3. `elle_dsg_lite` — следующий шаг истории
- **Что:** DSG по ww/wr/rw поверх существующих моделей (append, rw-register) + `cas_register_v1`; группировка по `txn_id`; поиск циклов с witness (список рёбер и операций) → `failure_id` + shrink. Realtime-edges — выключены по умолчанию.
- **Зачем:** два частных детектора дают ложное «чисто»; граф даёт свидетель или честное «неизвестно» (T4).
- **Файлы:** `src/chronoforge/history/graph.py`, `history/edges.py`, `history/verdict.py`, `history/models/cas_register.py`, `docs/HISTORY_MODELS.md`.
- **Exit:** цикл → `4` + witness; ациклично → `0` с verdict `acyclic_under_model`; неполная история/unknown read → `10`.
- **Как не соврать:** claim `dependency_cycle_detection_lite`; `not_claimed: ["isolation_level_verdict","predicate_range_anomalies","realtime_ordering","jepsen_elle_equivalence"]`. Слова «consistent», «serializable», «safe» запрещены в выводе (тест на словарь).

### M4. `egress_pin_lite` — deny-by-default
- **Что:** `net_guard` перехватывает `socket.connect/getaddrinfo`, `ssl`, `http.client`, adapters для urllib/requests/httpx/aiohttp. Режимы: `sim`/`replay` — ноль сокетов, всё из cassette; `record` — только pinned `{host, port, resolved_ips[], spki_sha256}`. Каждый попытка → `egress_attempts.ndjson`. Redaction расширяется на значения заголовков, query-параметры, тело по allowlist-политике.
- **Зачем:** replay, который ходит в сеть, не replay; секреты не должны ехать в bundle (T5, T6).
- **Файлы:** `src/chronoforge/net/guard.py`, `net/pin.py`, `net/cassette.py`, `net/redact.py`, `schemas/egress_pin_v1.json`, `docs/EGRESS.md`.
- **Exit:** попытка вне pin в replay/sim → `7`; попытка в record вне allowlist → `7`; отсутствие cassette-записи → `10` (не «выдумывать» ответ).
- **Как не соврать:** claim `python_layer_egress_deny_by_default`; `not_claimed: ["network_namespace_isolation","subprocess_containment","c_extension_interception","bgp_route_pinning"]`.

### M5. `bundle_v1` — канонический переносимый evidence
- **Что:** ustar, записи отсортированы, uid/gid=0, uname/gname пустые, mtime=0, mode 0644/0755, без абсолютных путей/`..`/symlink/спецфайлов; gzip mtime=0. `manifest.json` (path, size, sha256 каждой записи) + `bundle.sha256` + `envelope.json` + `caps.json` + `egress_attempts.ndjson` + `honesty.json`. `verify_bundle --strict --offline`: каноничность, хеши, отсутствие лишних записей, secret-скан, соответствие envelope.
- **Зачем:** «portable evidence без лжи»: сейчас bundle не воспроизводим побайтово и может тащить секреты (T7, T6).
- **Файлы:** `src/chronoforge/bundle/writer.py`, `bundle/verify.py`, `bundle/canonical_tar.py`, `schemas/bundle_v1.json`, `docs/BUNDLE_V1.md`.
- **Exit:** любое несоответствие → `8`; отсутствующий обязательный артефакт → `8`; секрет-хит → `8` с указанием пути (без вывода значения).
- **Как не соврать:** claim `canonical_portable_bundle_v1`; `not_claimed: ["attestation","trusted_timestamp","proof_of_execution_host"]`.

### M6. `beginner_path` — 5 минут офлайн + честный doctor
- **Что:** `chronoforge quickstart` (создаёт `./cf_demo/`, гоняет демо-кейс на 64 шага, печатает verdict, exit code, `next_steps`), `chronoforge doctor --quickstart` (версия Python, shadowing install-path, права записи, наличие MCP-конфига, сеть не нужна), `chronoforge mcp config --client claude-desktop` (JSON с абсолютным `sys.executable -m chronoforge.mcp`), таблица exit codes в CLI и docs.
- **Зачем:** после PyPI/Glama/Serverdex пришёл человек без контекста; сейчас первая команда неочевидна (U1–U3, P4).
- **Файлы:** `src/chronoforge/cli/quickstart.py`, `cli/doctor.py`, `cli/mcp_config.py`, `docs/QUICKSTART.md`, `docs/INSTALL.md`, `docs/EXIT_CODES.md`, `README.md` (первые 30 строк).
- **Exit:** quickstart ok → `0`; неподдерживаемое окружение → `9` с конкретной строкой «что поставить/поправить»; сломанный install → `9`, не `1`.
- **Как не соврать:** демо печатает `demo_verdict_scope: "64 steps, model=append+rw-register, worlds=1"` и `ready=false`; `doctor` не пишет «всё хорошо», а `checks_passed: N/M, open_gaps: [...]`.

### M7. `honesty_gate_v1` — реестр claim'ов + hash-chain + сверка версии
- **Что:** `honesty.json` = список `{claim_id, status: implemented_lite|partial|absent, evidence: [test_id, bundle_sha256, file], not_claimed: []}`; ledger становится hash-chain (`prev_hash`, `entry_hash`). `chronoforge version --json` отдаёт package/replay_contract/bundle_schema/mcp_contract версии; `scripts/wave13_gate.py` требует evidence на каждый MUST-claim.
- **Зачем:** «машина честности» должна ломаться, а не соглашаться (T9, P2, P5).
- **Файлы:** `src/chronoforge/honesty/claims.py`, `honesty/ledger.py`, `scripts/wave13_gate.py`, `docs/HONESTY.md`, `RELEASE_CHECKLIST.md`.
- **Exit:** claim без evidence → `12`; разрыв hash-chain → `12`; версия пакета ≠ заявленной в контракте → `12`.
- **Как не соврать:** gate всегда печатает `"ready": false` и `gaps_open` (hypervisor, disk_durability, elle_full_models, rust_accel, macos_ci_queue) — даже когда все MUST закрыты; «зелёный» gate означает «заявленное подтверждено», не «готово».

**Таблица exit codes (фиксируется в 0.1.13, additive-only дальше):**
`0` ok-в-рамках-модели · `1` вина инструмента · `2` usage/schema · `3` case/pin invalid · `4` нарушение (есть witness) · `5` nondeterminism/envelope hard drift · `6` cap exceeded · `7` egress denied · `8` bundle invalid · `9` env unsupported · `10` inconclusive · `11` repro mismatch · `12` claim unbacked.

---

## BEGINNER_PACK

1. **README, первые 30 строк:** одна строка назначения, одна строка «не для чего», блок из трёх команд: `pip install dup-chronoforge==0.1.13` → `chronoforge doctor --quickstart` → `chronoforge quickstart`. Ниже — «что вы должны увидеть» (golden-вывод целиком, включая `ready=false`).
2. **`docs/QUICKSTART.md`:** ровно 5 минут, офлайн, без ключей и без сети; каждый шаг = команда + ожидаемый вывод + «если не так → строка troubleshooting».
3. **`docs/INSTALL.md`:** матрица pip / pipx / uv / venv, CPython 3.10–3.12, что делать при `ModuleNotFoundError` и при shadowing (файл `chronoforge.py` в cwd), как проверить `chronoforge version --json`.
4. **MCP-подключение:** `chronoforge mcp config --client claude-desktop` печатает готовый JSON с абсолютным путём интерпретатора и `-m chronoforge.mcp`; в docs — два варианта (venv и pipx) и проверка «тулы появились» через `chronoforge doctor --mcp`.
5. **Ошибки:** каждая ошибка CLI/MCP заканчивается блоком `next_steps: [1..3]` и ссылкой `docs/EXIT_CODES.md#eN`. Никаких traceback для ожидаемых исходов.
6. **`docs/EXIT_CODES.md`** + `chronoforge exit-codes` (печатает ту же таблицу офлайн) + строка «10 — не зелёный».
7. **`docs/GLOSSARY.md`:** мир, ветка, envelope, pin, witness, shrink, caps, inconclusive — по 1–2 предложения.
8. **`docs/PURPOSE.md`:** блоки «для кого / не для кого» + 14 микро-нюансов выше, дословно.
9. **`chronoforge demo --explain`:** пошагово печатает, что делает планировщик и почему результат воспроизводим; в конце — команда `chronoforge repro --bundle ...`.
10. **Баннер `ready=false`:** одна строка объяснения в CLI и в каждом MCP-ответе: «политика релиза: заявления ограничены, открытые gaps перечислены».

---

## SPECIALIST_PACK

- **Схемы:** JSON Schema 2020-12 для `case`, `envelope_v1`, `caps_v1`, `egress_pin_v1`, `bundle_v1`, `honesty_v1`, `mcp_response_v1`; `chronoforge schema export --dir ./schemas`; политика: поля только добавляются, удаление/переименование = новый `*_v2` и явный migration-док.
- **MCP-контракт:** имена тулов заморожены (`chronoforge_run`, `shrink_verify`, `verify_bundle`, `doctor`, `honesty`, `honesty_ledger`, `version`, `repro`, `case_check`). Каждый ответ — единый конверт `{contract_version, tool, ok, verdict, exit_code, ready:false, failure_id?, witness?, next_steps[], honesty:{claims,not_claimed}, artifacts[]}`. Лимит ответа 256 KiB → spill в bundle-путь; долгие прогоны — NDJSON-прогресс + `run_id`; ошибки структурированы, не исключения. `chronoforge mcp contract --json` отдаёт список тулов + версии для диффа в CI.
- **Bundle layout:** `manifest.json`, `bundle.sha256`, `envelope.json`, `caps.json`, `case.json`, `history.ndjson`, `schedule.ndjson`, `egress_attempts.ndjson`, `cassettes/`, `honesty.json`, `witness.json` (если есть). `verify_bundle --strict --offline --json` — единственный источник истины о валидности.
- **Repro:** `chronoforge repro --bundle b.tar.gz --failure-id F --expect-shrink-hash H` → `0` или `11`; `mcp_repro` возвращает ту же семантику. `failure_id`/`shrink_hash` объявлены стабильными в пределах `replay_contract_v1` + envelope; смена = `not_comparable`, а не «сломалось».
- **CI (GitHub Actions):** job `dist-verify` (build sdist+wheel → сравнение списков файлов и хешей → установка wheel в чистый venv → `version --json` == tag → `quickstart` → `wave13_gate.py`); job `mcp-smoke` (stdio `initialize` → `tools/list` → `chronoforge_run` на демо-кейсе с таймаутом); job `tests` c `CF_NET=deny` и autouse-фикстурой net_guard; actions пинуются по SHA; рецепт для пользователей — `pip install --require-hashes -r lock.txt`. Gate exit≠0 блокирует релиз; `10` в тестах = красный.
- **Listings:** `RELEASE_CHECKLIST.md` требует, чтобы версия и формулировки в Glama/Serverdex совпадали с `chronoforge version --json` и `docs/PURPOSE.md`; `chronoforge doctor --listings --online` — опциональная сверка, по умолчанию выключена (офлайн-принцип).
- **Sibling-граница:** `docs/BLACKBOX_BOUNDARY.md` + `import-blackbox --format-version pinned --verify-origin` → `3` при несовпадении формата, `8` при непроверяемом происхождении. Общего рантайма нет.

---

## BUILD_SPEC

**Модули (новые/изменяемые)**
```
src/chronoforge/env/{envelope,drift,canonical}.py
src/chronoforge/multiverse/{caps,scheduler,world}.py
src/chronoforge/history/{graph,edges,verdict}.py
src/chronoforge/history/models/cas_register.py
src/chronoforge/net/{guard,pin,cassette,redact}.py
src/chronoforge/bundle/{canonical_tar,writer,verify}.py
src/chronoforge/honesty/{claims,ledger}.py
src/chronoforge/cli/{quickstart,doctor,mcp_config,exit_codes}.py
src/chronoforge/mcp/{contract,server}.py
schemas/*.json   scripts/wave13_gate.py
```

**Команды**
```
chronoforge quickstart [--dir cf_demo] [--seed 1337]
chronoforge doctor [--quickstart|--mcp|--json]
chronoforge mcp config --client claude-desktop
chronoforge run --case case.json --envelope envelope.json --caps caps.json --net sim --bundle out.tar.gz --json
chronoforge shrink-verify --bundle out.tar.gz --failure-id F --json
chronoforge verify-bundle --bundle out.tar.gz --strict --offline --json
chronoforge repro --bundle out.tar.gz --failure-id F --expect-shrink-hash H
chronoforge honesty --json ; chronoforge honesty-ledger --verify-chain
chronoforge schema export --dir ./schemas ; chronoforge exit-codes
python scripts/wave13_gate.py --wave 13 --json
```

**Тесты (все офлайн, `CF_NET=deny`)**
- `test_env_envelope_drift.py` — hard/soft матрица, отказ `5`, `--rebase-envelope` создаёт новый pin.
- `test_repro_stability.py` — один `failure_id`/`shrink_hash` в 2 прогонах и в 2 процессах с разным `PYTHONHASHSEED` внутри pin.
- `test_multiverse_caps.py` — каждый cap → `6` с `cap_id`; детерминированный порядок шагов при одинаковом seed.
- `test_world_aliasing.py` — мутация в child не видна в parent; нарушение → `1`.
- `test_elle_dsg_cycles.py` — синтетические истории: цикл → `4`+witness; ациклично → `0`; unknown read → `10`; тест-запрет слов «consistent/serializable/safe».
- `test_egress_deny.py` — socket/getaddrinfo/requests/httpx/aiohttp в replay → `7`; record вне pin → `7`; отсутствие cassette → `10`.
- `test_bundle_portable.py` — два билда одного прогона дают идентичный `bundle.sha256`; symlink/abs-path/`..` → `8`.
- `test_bundle_redaction.py` — секрет в заголовке/query/body не попадает в tar; секрет-хит → `8`.
- `test_exit_codes.py` — карта исходов на коды 0–12, отсутствие «зелёного» `10`.
- `test_mcp_contract.py` — снимок `tools/list` + конверт ответа + лимит 256 KiB + spill.
- `test_quickstart_offline.py` — в чистом venv из wheel, без сети, ожидаемый golden-вывод.
- `test_honesty_gate.py` — удаление evidence → `12`; правка ledger → разрыв chain → `12`; `ready` всегда `false`.

**Docs к MUST:** `ENVELOPE.md`, `CAPS.md`, `HISTORY_MODELS.md`, `EGRESS.md`, `BUNDLE_V1.md`, `HONESTY.md`, `EXIT_CODES.md`, `QUICKSTART.md`, `INSTALL.md`, `PURPOSE.md`, `MCP_CONTRACT.md`, `CI.md`, `BLACKBOX_BOUNDARY.md`, `LATER.md`.

**Критерий сборки 0.1.13:** все семь MUST имеют `claim_id` + evidence-тест + артефакт в bundle; `wave13_gate.py` возвращает `0` и печатает `ready=false` с непустым `gaps_open`; тег, PyPI-версия, `version --json` и listings совпадают.

---

## LATER

| отложено | почему честно сейчас | что нужно, чтобы открыть |
|---|---|---|
| hypervisor / полная изоляция рантайма | вне волны; Python-layer guard не даёт containment, и мы это пишем прямо | отдельный контур исполнения, отдельный envelope-класс, отдельный набор claims |
| disk_durability full (fsync/ordering/power-cut) | без модели порядка записей любой durability-вывод был бы ложью; в 0.1.13 запрещаем формулировку | симулированный блочный слой + журнал барьеров + witness-потеря записи |
| elle_full_models (predicate/range, realtime, уровни изоляции) | DSG-lite покрывает ww/wr/rw и честное `inconclusive`; уровни изоляции не заявляются | полные модели операций, realtime-edges, доказуемая классификация аномалий |
| multiverse full (снапшот произвольного состояния) | fork-lite ограничен `WorldState`, и это задокументировано | copy-on-write на уровне аллокатора/сериализации состояния |
| rust_accel | ускорение не меняет семантику, но меняет envelope и требует отдельной проверки детерминизма | паритет-тесты Python↔native на одинаковых seed + отдельный envelope-класс |
| macos_ci_queue | нет очереди — не обещаем платформу; envelope hard-pinит ОС | выделенный runner + прогон dist-verify на macOS |
| egress real-IP/TLS-pin глубже SPKI, обход subprocess | guard живёт в Python; containment не заявляется | отдельный сетевой контур, вне этой волны |
| общий контур с BlackBox/proofpack | слияние продуктов не планируется; только пиннинг формата обмена | пересмотр границы как отдельное решение, не как побочный эффект |
| реестр контрпримеров (example DB) и гарантии минимальности shrink | сейчас shrink — локальный минимум, заявлено именно так | персистентная БД примеров + доказуемый прогресс редукции |
