# Qwen Max — ChronoForge wave14

**Runner: qwen4-max @ https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1**

---

## PEERS_GAPS

Сравнения — по публичным описаниям пиров, нами не верифицированы. В docs формулировка «по их заявлениям», без паритетных клеймов.

| Пир | Что у них есть (заявлено) | Наша дыра | Берём в 0.1.14 (локальный аналог) | Не берём |
|---|---|---|---|---|
| Antithesis / OpenThesis | полносистемная детерминированная среда, автономный поиск | нет whole-system, нет автономного explore | artifact-first: `evidence.tar` + `verify` как единица обмена | hypervisor, автономный explore |
| TigerBeetle VOPR | seed-детерминизм, отсутствие wall-clock, рой сидов | RNG-потоки не изолированы → добавление failpoint сдвигает чужие draw | именованные counter-based RNG-потоки в contract v1.1 | swarm-инфраструктуру |
| FoundationDB sim | сеть+диск+часы в одном sim, buggify, trace-события | нет модели диска вообще | `SimBlockDevice` + crash/reopen lite, единый trace-словарь | реальный FS/FTL |
| Jepsen / Elle | полная таксономия аномалий, recoverable version order | rw-register lite без ww-порядка → ложное «чисто» | **cas-register + DSG-lite (G0/G1a/G1b/G-single)** | G2-full, predicate reads |
| Hypothesis / ddmin | shrink с перепроверкой, БД падений | shrink не перепроверяется | обязательный re-verify минимизированного кейса | их движок как зависимость |
| Hairspring / faultline / Moonpool / Moirae | детерминированные планировщики/chaos для async-рантаймов | у нас single-process scheduler, fork-lite | явные caps + `inconclusive` вместо тихого обхода | мультипроцесс/эффекты |
| dup-blackbox / proofpack | упаковка доказательств | односторонний import, схема плывёт | явная матрица совместимости + `schema_version` в манифесте | слияние продуктов |

Главный незакрытый концептуальный разрыв: **у нас нет ответа «что именно НЕ проверено» на уровне классов аномалий и типов отказов** — только на уровне фич. Волна 14 закрывает это реестром.

---

## VULNS

**Технические (ложно-отрицательные результаты — самый дорогой класс)**
- `rw-register lite` без recoverable version order: ww-рёбра произвольны → G-single/G2 не находятся, а отчёт выглядит зелёным.
- Blind writes с неуникальными значениями (`set("k","1")`) → версии неразличимы, порядок невосстановим. Сейчас это молча проглатывается.
- `info`/indeterminate операции (таймаут, краш до ответа) трактуются как «не было» → теряется G1a и ack-lost.
- Нет границ транзакций в harness → все txn одно-операционные → G1a/G1b/G-single вырождаются, но выводится как «не найдено», а не `n/a`.
- Один глобальный RNG: добавление failpoint меняет порядок draw → тот же seed даёт другой кейс; `shrink_hash` перестаёт значить что-либо между версиями.
- `case_id` не включает хэш модели/конфига → pin воспроизводит **другую семантику** под тем же id.
- fork-lite: мутабельные объекты, алиасящиеся между ветками → загрязнение состояния → фантомные аномалии.
- Replay: **cassette miss → тихий выход в живую сеть**. Классическая ложь детерминизма.
- Redaction схлопывает два разных секрета в один плейсхолдер → ложная дедупликация ключей кассеты.
- `asyncio`-порядок, `set`/`dict` итерации, `PYTHONHASHSEED`, `uuid4`, `time.monotonic` в сторонних библиотеках — вне sim.
- Durability: агент вызывает реальный `os.fsync`/`sqlite3` на реальном пути, а отчёт говорит «durability проверена».
- Egress: DNS rebinding, IPv4-mapped IPv6 (`::ffff:127.0.0.1`), целочисленные IP (`http://2130706433/`), trailing dot, IDN/punycode, `HTTP_PROXY` в обход allowlist, redirect на второй хост, keep-alive через смену пина.

**Продуктовые**
- Пересечение с BlackBox: пользователь не понимает, что ставить; направление `import-blackbox` не описано; версионный скью ломает разбор proofpack.
- Слово «DST» без уровня fidelity читается как «полносистемная симуляция». Нужен явный `fidelity: model|shim|real`.
- `ready:false` без объяснения читается как «продукт не доделан» → отвал на первой минуте.
- Нет разделяемого артефакта → нет виральности: сегодня кейс нельзя переслать коллеге и проверить без исходного окружения.

**UX**
- Первый запуск = стена JSON без «что делать дальше».
- `G-single` без перевода в конкретный баг агента («read-modify-write по двум ключам без CAS»).
- Glama/Serverdex: посетитель жмёт инструмент **без аргументов** → traceback вместо структурированной подсказки.
- Нет `doctor`: непонятно, почему у соседа другой результат при том же seed.
- shrink без прогресса и без бюджета выглядит как зависание.
- Ошибки без стабильных `E###` → нельзя гуглить и нельзя ссылаться из MCP.

**CI / MCP / PyPI / Glama / env / secrets**
- OIDC trusted publisher: несовпадение environment/workflow → публикация падает или уходит не туда; `id-token: write` в тестовом job.
- sdist без `schemas/` → установка из sdist ломается в рантайме.
- Glama собирает из `main`, а не из тега → листинг демонстрирует поведение, которого нет в PyPI-артефакте.
- Контейнер под root, без healthcheck, без writable workspace → `initialize` ок, первый tool call падает.
- MCP: результат без_cap → раздувание контекста; текст из импортированного кейса попадает в `next_steps` → prompt injection в агента-потребителя.
- `import-blackbox`: tar-slip/zip-slip, симлинки, абсолютные пути.
- Env: `.env`-автозагрузка и дамп окружения в envelope уносят ключи в evidence.
- **Свободный текст LLM-ответа в кассете может содержать секрет** — redaction по заголовкам его не ловит.
- Артефакты CI с evidence загружаются без secret-скана.
- Свободные пины зависимостей (`httpx>=`) → разный байт-результат при одинаковом seed у двух пользователей.

---

## PURPOSE_TIGHTEN

Микронюансы, которых ещё нет в docs:

1. `exit 0` = «в проверенных классах, в рамках бюджета, аномалий не найдено». Не «корректно».
2. `ready` — **константа**, а не вычисляемое поле. В JSON Schema: `"ready": {"const": false}`.
3ate. Детерминизм гарантируется в скоупе: та же ОС+арх, тот же Python minor, тот же lockfile, тот же `replay_contract`. Кросс-минор — только канонический JSON-findings, не байты.
4. `case_id = H(seed ‖ contract_hash ‖ model_config_hash ‖ harness_id)`. Смена модели меняет id — это фича, не баг.
5. `shrink_hash` — от минимизированного **расписания failpoints + contract**, не от трейса.
6. Провалившийся CAS — это **не запись**: он даёт ограничение «значение ≠ from», но не recoverable версию. Ограничение полноты, пишется в `restrictions[]`.
7. Уникальность значений версий — требование к harness, а не к модели. Инструментирование тэгами **меняет нагрузку**, это раскрывается.
8. `lite` в gap_table всегда сопровождается непустым `restrictions[]`. Пустой список при `lite` — ошибка сборки.
9. `n/a` ≠ `closed`: класс не проверялся, потому что не применим при текущей модели транзакций.
10. Sim-время ≠ wall-time. Любой wall-clock timeout в коде агента — `unmodeled_surface`, а не «повезло».
11. Replay никогда не выходит в сеть: cassette miss = отказ.
12. Redaction-плейсхолдеры стабильны **внутри кейса**, не между кейсами; ключ HMAC живёт вне evidence.
13. Egress-пин действует только внутри sim-транспорта; audit-hook — best-effort детект, **не песочница**. C-расширение может обойти.
14. Модель диска — volatile-cache block device. `fsync(dir)`, journaling, FTL, `O_DIRECT`, mmap — не моделируются и перечислены явно.
15. Направление границы: chronoforge **читает** proofpack, никогда не пишет его; BlackBox не мержится.
16. Аддитивная эволюция contract v1: новое поле с дефолтом, сохраняющим поведение. Меняешь дефолт — бампаешь версию контракта и **отказываешься** исполнять старый pin (`pin_stale`), а не переинтерпретируешь.
17. Отсутствие внешнего аудита раскрывается строкой в манифесте, а не умолчанием; все гейты локальные и воспроизводимые.

---

## MUST_WAVE14

Одна сборка **0.1.14**, локально, без hypervisor. Порядок реализации: W14-5 → W14-1 → W14-2 → W14-3 → W14-4 → W14-6 → W14-7.

### W14-5. replay_contract v1.1 + именованные RNG-потоки + determinism gate
- **Что:** контракт пинит новые поверхности (`disk`, `dns_map`, `elle.model`, `caps`); RNG делится на именованные counter-based потоки (`sched`, `fail`, `disk.torn`, `net.dns`, `shrink`); `env_fingerprint`; двойной прогон в двух процессах с байтовым сравнением evidence.
- **Зачем:** без этого все новые фичи ломают воспроизводимость старых пинов и `shrink_hash`.
- **Файлы:** `core/contract.py`, `core/rng.py`, `core/env_fingerprint.py`, `schemas/replay_contract_v1_1.json`, `cli.py`, `tests/test_contract_compat.py`, `tests/test_rng_stream_isolation.py`.
- **Exit codes:** `45 REPLAY_DIVERGENCE`, `48 CONFIG_ERROR` (в т.ч. `pin_stale`).
- **Как не соврать:** `not_proven: ["cross-python-minor byte equality", "cross-arch determinism"]`; тест `test_old_pin_refused_on_contract_bump`; gate = `sha256(evidence A) == sha256(evidence B)` в CI, при расхождении — падение сборки, а не warning.

### W14-1. elle_cas_v1 + DSG-lite
- **Что:** модель `cas-register` (`r/w/cas`, опциональные `begin/commit/abort`), восстановление порядка версий по цепочке `from→to`, построение DSG (ww/wr/rw), поиск циклов через Tarjan SCC + ограниченный DFS. Классы: **G0, G1a, G1b, G-single**. Realtime-рёбра — выключены по умолчанию.
- **Зачем:** rw-register lite даёт ложное «чисто»; CAS даёт восстановимый порядок без внешней БД.
- **Файлы:** `elle/cas.py`, `elle/dsg.py`, `elle/cycles.py`, `elle/verdict.py`, `history/models.py`, `schemas/elle_report_v1.json`, `tests/elle/corpus/*.json` (по 2 кейса на класс: найден/не найден).
- **Exit codes:** `40 ELLE_ANOMALY`, `44 INCONCLUSIVE_CAP` (обрезан граф/бюджет), `47 UNMODELED_SURFACE` (неуникальные значения / неизвестный `f`).
- **Как не соврать:** verdict — только enum `anomalies_found | no_anomaly_in_checked_classes | inconclusive`; поля `classes_checked[]`, `classes_not_checked[]`, `indeterminate_ops`, `unrecoverable_versions`, `txn_model`. При `txn_model=single_op` классы G1a/G1b/G-single = `n/a`. Тесты `test_verdict_enum_closed`, `test_cap_truncation_is_inconclusive`, `test_shrink_reverified`.

### W14-2. disk_durability sim lite
- **Что:** `SimBlockDevice` (sector=4096, volatile cache, `write/flush/sync_dir`), crash-режимы `drop_pending | torn_pending | reorder_pending | partial_flush | fsync_eio_then_loss`, `reopen()` + 4 инварианта: ack-durable, prefix-monotonic, torn-rejected-by-checksum, recovery-idempotent.
- **Зачем:** durability — high-gap, закрывается моделью без hypervisor; ловит «ack до персиста» и приём рваной записи.
- **Файлы:** `storage/blockdev.py`, `storage/crash.py`, `storage/reopen.py`, `storage/invariants.py`, `storage/simapi.py`, `schemas/disk_model_v1.json`, `tests/storage/`.
- **Exit codes:** `41 DURABILITY_VIOLATION`, `44 INCONCLUSIVE_CAP`, `47 UNMODELED_SURFACE` (агент полез в реальный `open`/`os.fsync`/`sqlite3` вне sim-API).
- **Как не соврать:** `fidelity: "model"`, `not_modeled: ["fs journaling","SSD FTL","O_DIRECT","mmap","fsync(dir) semantics beyond barrier"]`; audit-hook на реальные файловые вызовы → отказ, а не тихий тест на реальном диске; `--allow-real-fs` помечает отчёт `durability_claims: none`. Тест `test_real_fs_is_refused`.

### W14-3. egress_ip_pin lite + containment audit
- **Что:** детерминированный resolver (карта в кассете), пин `(host, resolved_ips, port, scheme)` на момент connect, нормализация IP/host (IPv4-mapped, целочисленные формы, trailing dot, punycode, case), deny приватных/link-local диапазонов по умолчанию, re-check на каждом redirect-hop, обнаружение `HTTP_PROXY`, `pin_epoch` при смене ответа. Audit-hook на `socket.connect/getaddrinfo/sendto`, `subprocess.Popen`, `os.system` → всё вне sim-транспорта помечается как escape.
- **Зачем:** host-allowlist обходится rebinding и литеральными IP; плюс нужен честный ответ «containment не герметичен».
- **Файлы:** `net/resolver.py`, `net/pin.py`, `net/normalize.py`, `net/audit.py`, `net/transport.py`, `schemas/egress_pin_v1.json`, `tests/net/test_bypass_corpus.py`.
- **Exit codes:** `42 EGRESS_VIOLATION` (pin drift / private range / redirect off-allowlist / **cassette miss**), `43 CONTAINMENT_ESCAPE`.
- **Как не соврать:** `enforcement_scope: "sim_transport+audit, not a sandbox"`, `escape_attempts[]` в отчёте; при непустом escape прогон помечается `uncontained` и не может дать `exit 0`. Тест `test_cassette_miss_never_goes_live`.

### W14-4. portable evidence tar v1 + verify
- **Что:** детерминированный tar: сортировка путей, uid/gid=0, пустые uname/gname, `mtime=0` (или `SOURCE_DATE_EPOCH`, фиксируется в манифесте), нормализованные mode, USTAR + гейт длины пути ≤100, без симлинков/устройств/`..`/абсолютных путей, gzip `mtime=0`; `manifest.json` с per-file sha256, `contract_hash`, `case_id`, `env_fingerprint`, `findings`, `coverage_snapshot`, `not_proven[]`, `ready:false`. Безопасный extract (явный `filter="data"`, свой фолбэк), детект case-insensitive коллизий имён. `chronoforge verify evidence.tar --offline`.
- **Зачем:** разделяемый артефакт = рост; и он же служит байтовым гейтом детерминизма.
- **Файлы:** `evidence/tar.py`, `evidence/manifest.py`, `evidence/safe_extract.py`, `evidence/secret_scan.py`, `cli.py`, `tests/evidence/test_determinism.py`, `test_tarslip.py`, `test_secret_scan.py`.
- **Exit codes:** `46 EVIDENCE_INTEGRITY` (unsafe path, hash mismatch, secret hit, коллизия имён), `48 CONFIG_ERROR`.
- **Как не соврать:** secret-скан **до** записи tar (включая свободный текст ответов агента), при срабатывании артефакт не создаётся; `tar_sha256` — в sidecar/stdout, не внутри себя; `verify` печатает `env_drift` и отказывается клеймить байтовое равенство при другом окружении. Тест `test_no_tar_on_secret_hit`.

### W14-6. honesty ledger v2 + автогенерация coverage/gap + ready-инвариант
- **Что:** единый реестр `@gap(id, status, restrictions[], since, not_modeled[])`; `gap_table` и `history_coverage` генерируются из него; матрица «модель × класс аномалии» со значениями `closed|lite|open|n/a`; `ready` — одна константа + `"const": false` в схемах; стоп-словарь overclaim-лексики в текстах/docs.
- **Зачем:** ручной markdown расходится с кодом — это главный источник тихого вранья.
- **Файлы:** `honesty/registry.py`, `honesty/ledger.py`, `honesty/lint.py`, `docs/gap_table.md` (generated), `docs/history_coverage.md` (generated), `tests/test_docs_drift.py`, `tests/test_ready_const.py`.
- **Exit codes:** `48 CONFIG_ERROR` (lite без restrictions, drift docs), `49 INTERNAL_ERROR`.
- **Как не соврать:** CI падает при расхождении сгенерированных таблиц; тест обходит все схемы/шаблоны и запрещает присвоение `ready=True`; verdict-словарь закрыт enum'ом на уровне схемы.

### W14-7. beginner UX: doctor + demo + FAQ + словарь ошибок + TDQS-refresh
- **Что:** `chronoforge doctor [--json]` (версии, lock-hash, hashseed, workspace, extras, MCP-handshake, env_fingerprint, печать `ready:false`); `chronoforge demo` — намеренно битый KV-агент → G-single → починка → чистый прогон в проверенном скоупе; `docs/FAQ.md` (15 вопросов ниже); словарь `E###` с `next_steps`; MCP: structured-ответ на пустые аргументы, cap результата 64 KiB с `truncated:true`, `untrusted_data` для импортированного текста; +3 инструмента (`doctor`, `disk_crash`, `evidence_pack`), elle — параметр существующего `history_check`.
- **Зачем:** трафик с Glama/Serverdex умирает на первом traceback и на непонятном `ready:false`.
- **Файлы:** `cli.py`, `doctor.py`, `demo/`, `docs/FAQ.md`, `docs/errors.md`, `mcp/tools.py`, `mcp/tdqs.py`, `mcp/smoke.py`, `tests/mcp/test_empty_args.py`.
- **Exit codes:** `48 CONFIG_ERROR` вместо traceback, `49 INTERNAL_ERROR` с `E900` и путём к логy.
- **Как не соврать:** TDQS каждого инструмента содержит `not_modeled`, `fail_closed`, `exit_codes`; `next_steps` — только константы автора инструмента, никогда интерполяция из кейса; тест `test_no_case_text_in_next_steps`.

---

## BEGINNER_PACK

- **60 секунд:** `pip install dup-chronoforge` → `chronoforge doctor` → `chronoforge demo` → `chronoforge verify .chronoforge/demo/evidence.tar`.
- **FAQ (обязательные 15):** команда не найдена (venv/PATH/`python -m`); Glama-инструмент падает (workspace/права/пустые аргументы); чем отличается BlackBox и надо ли ставить оба; почему `ready:false`; значит ли `exit 0` корректность; как воспроизвести чужой кейс; тот же seed — другой результат; что такое G-single и что чинить в агенте; безопасно ли давать агенту сеть; куда деваются API-ключи и что **не** редактируется автоматически; почему shrink долгий и как задать бюджет; Windows/macOS; как подключить свой стек (3 функции harness); что значит `lite`; нужен ли Docker.
- **Глоссарий на одну страницу:** seed, contract, pin, case_id, failpoint, cassette, shrink, fork, anomaly, DSG, ack-durable, torn write, pin drift.
- **Карточка «что это НЕ доказывает»** — 6 строк, печатается в конце каждого CLI-прогона.
- **Аннотированный красный отчёт:** построчный разбор одного G-single с указанием на конкретный read-modify-write.
- **MCP-сниппеты** конфигурации с абсолютными путями и workspace, отдельно «локально» и «в контейнере».
- **Матрица установки:** wheel/sdist × py3.11/3.12 × linux/macos, с честными «не проверено».

---

## SPECIALIST_PACK

- **Спецификация моделей:** правила вывода версий для cas-register, построение ww/wr/rw, определения G0/G1a/G1b/G-single со ссылками на Adya/Elle, список ограничений полноты.
- **Контракт RNG-потоков:** имена, ключевание `(seed, stream)`, гарантия независимости, как добавлять поток не ломая пины.
- **Спека модели диска:** параметры, семантика каждого crash-режима, что означает `fsync_eio_then_loss`, таблица «реальное поведение → смоделировано/нет».
- **Threat model egress:** перечень bypass-векторов из корпуса тестов, границы enforcement, чего audit-hook не видит.
- **Спека evidence.tar:** формат, нормализация, манифест, правила verify, что делает `env_drift`.
- **Отладка детерминизма:** `--explain-schedule`, `--trace-divergence` (первый расходящийся тик + поток), diff двух `env_fingerprint`.
- **Plugin API:** как добавить модель истории / failpoint / crash-режим, обязательные поля реестра.
- **Честная сравнительная таблица** с пирами и колонкой «чего у нас нет».
- **Профиль производительности:** где горячо (SCC/DFS, shrink), порог, при котором вообще обсуждаем нативный ускоритель.

---

## BUILD_SPEC

**Версия:** 0.1.14, один тег, один артефакт. Новых runtime-зависимостей нет (stdlib). Бюджет: ≤ ~3500 LOC с тестами, ≤ 12 MCP-инструментов, +3 JSON-схемы.

**Дерево (новое):**
```
src/dup_chronoforge/
  core/{contract,rng,env_fingerprint}.py
  elle/{cas,dsg,cycles,verdict}.py
  storage/{blockdev,crash,reopen,invariants,simapi}.py
  net/{resolver,pin,normalize,audit,transport}.py
  evidence/{tar,manifest,safe_extract,secret_scan}.py
  honesty/{registry,ledger,lint}.py
  doctor.py  exitcodes.py  demo/
  schemas/{replay_contract_v1_1,elle_report_v1,disk_model_v1,egress_pin_v1,evidence_manifest_v1}.json
```

**Exit codes** (единый источник `exitcodes.py`; занятые в 0.1.13 номера не переиспользовать, при коллизии — сдвиг в 50–59 и запись маппинга в манифест):

| Код | Имя | Смысл |
|---|---|---|
| 0 | OK_SCOPE_CLEAN | аномалий в проверенных классах не найдено |
| 40 | ELLE_ANOMALY | найден цикл/G1a/G1b |
| 41 | DURABILITY_VIOLATION | ack-lost / torn accepted / неидемпотентное восстановление |
| 42 | EGRESS_VIOLATION | pin drift, private range, off-allowlist, cassette miss |
| 43 | CONTAINMENT_ESCAPE | вызов вне sim-транспорта |
| 44 | INCONCLUSIVE_CAP | граф/бюджет/fork-caps обрезаны |
| 45 | REPLAY_DIVERGENCE | расхождение с контрактом/пином |
| 46 | EVIDENCE_INTEGRITY | unsafe tar, hash mismatch, secret hit |
| 47 | UNMODELED_SURFACE | реальный FS/сеть/неизвестная операция |
| 48 | CONFIG_ERROR | usage, pin_stale, drift docs |
| 49 | INTERNAL_ERROR | баг инструмента |

Приоритет фиксирован: `49 > 45 > 43 > 47 > 42 > 41 > 40 > 44 > 46 > 48 > 0`. Все находки всегда в `findings[]`, код — максимум по приоритету, `exit_code_reason` обязателен.

**Гейты сборки (все локальные):**
1. Двойной прогон в двух процессах, один seed → равные `sha256(evidence.tar)` (py3.11 и py3.12 отдельно).
2. Кросс-минор: равенство канонического `findings.json`; расхождение байтов объясняется `env_fingerprint`, не скрывается.
3. Корпус Elle: по 2 кейса на класс + 3 «не должно найтись» + 1 обрезанный граф → `44`.
4. Корпус durability: 5 crash-режимов × 4 инварианта.
5. Корпус egress-bypass: ≥ 12 векторов, все → `42`/`43`.
6. tar-slip/secret-scan/коллизии имён → `46`, артефакт не создан.
7. Drift-гейт сгенерированных таблиц; `ready`-const-гейт; стоп-словарь overclaim.
8. Чистый venv: установка из wheel **и** sdist, `chronoforge doctor`, MCP `initialize`+`tools/list` smoke.

**Релиз-порядок (важен из-за Glama):** тесты → сборка → PyPI по OIDC (отдельный job, `id-token: write` только там, attestations) → ожидание доступности версии в индексе → push тега → пересборка Glama из **тега** с `dup-chronoforge==0.1.14` → smoke листинга. Dockerfile: non-root, `WORKDIR /work`, writable `.chronoforge` (0700), healthcheck через `mcp/smoke.py`, offline по умолчанию.

**Rollback:** yank не используем; при регрессии — 0.1.15 с `contract` без изменений и отключением новой фичи флагом, старым пинам — прежняя семантика.

**Definition of done:** все 7 пунктов имеют `restrictions[]`/`not_modeled[]`, `gap_table` обновлён автогенерацией, `ready:false` во всех артефактах и ответах MCP. Внешний аудит не требуется и его отсутствие записано в манифест.

---

## LATER

- **hypervisor / whole-system** — отдельная волна, отдельный продукт-решение; не тащим в 0.1.x.
- **elle_full:** G2-full, predicate reads, realtime-рёбра (strict), полное восстановление list-append, кросс-валидация на внешнем корпусе (опционально, не гейт).
- **disk tier-2:** реальный FS-стресс, `fsync(dir)`, SQLite/WAL-семантика, FUA/`O_DIRECT` — только после модели и только с явным `fidelity: real`.
- **rust_accel:** только после профиля; кандидаты — SCC/DFS и shrink; порог обсуждения — p95 > 30 c на 50k-операционной истории. До порога — не трогаем.
- **varied_env_envelope full / multiverse full explore:** полная матрица и стратегия обхода вместо caps-lite.
- **macos_ci_queue**, Windows-поддержка, кросс-арх байтовый детерминизм.
- **Мультипроцесс/распределённая симуляция**, полноценные партиции и таймауты сети.
- **egress tier-2:** TLS/SNI-пиннинг, HTTP/2-мультиплексирование, happy-eyeballs, прокси-семантика.
- **Галерея адаптеров** к популярным агентным стекам + failure-DB в стиле Hypothesis.
- **Двусторонняя совместимость с proofpack** и версионная матрица sibling-продуктов.
- **SBOM/provenance-verify UX** для потребителя артефакта.
