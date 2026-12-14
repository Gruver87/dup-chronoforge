# DeepSeek — ChronoForge wave2

**Runner: deepseek-chat @ https://api.deepseek.com/v1**

---

## MISSED_AFTER_011

**HIGH**
- **Choice-sequence shrink отсутствует.** Сейчас ddmin по send-list; при падении на ветвлении/retry/partition-событии минимизация даёт нерелевантный witness. Без shrink по choice-sequence любой баг-репорт из `explore` непригоден для воспроизведения.
- **Liveness/starvation не проверяются.** Faults есть, но «узел жив, но никогда не получает сообщение» / «retry-loop без прогресса» не детектируется. `explore` может находить «зелёные» прогоны, которые на самом деле — starvation.
- **Egress-политики нет вообще.** Любой `SimNetwork`-выход за пределы mailbox — дыра. Нет deny-by-default, нет allowlist, нет cassette-binding для внешних ответов. Fail-closed декларируется, но негде проверить.
- **Disk faults отсутствуют.** Crash есть, но `ENOSPC`/`EIO`/`EROFS`/corrupt-cassette не инжектируются. Cassette — это персистентность, значит disk — часть модели отказов.

**MED**
- **MCP server не готов.** Hairspring-дисциплина требует MCP для doctor/explore/explain; сейчас только CLI. Интеграция в агентные стеки — ручная.
- **HTML honesty console отсутствует.** Honesty matrix есть в тексте, но не как артефакт для ревьюера/новичка. Нет «одной страницы», которую можно открыть без CLI.
- **`doctor` не покрывает egress/cassette-integrity.** Нет проверки «cassette hash совпадает с trace», «egress allowlist не пуст при включённом egress», «fingerprint bundle не дрейфанул».
- **Bundle fingerprint не версионирован по схеме.** При добавлении полей (egress, disk) старые бандлы станут нечитаемы без migration-ноты.
- **`explain` не объясняет starvation/timeout-семантику.** EN/RU есть, но новых инвариантов там нет.

**LOW**
- **PyO3-ускорение не начато** — ок для 0.1.1, но `explore` на больших seed-деревьях уже заметно медленный.
- **Shrink send-witness не логирует, что именно выкинуто** — нет diff-артефакта.
- **CLI-флаги не сгруппированы по режимам** (local/hybrid/egress) — новичок путается.
- **Нет `--version`-совместимости bundle** (schema version в fingerprint).

## RUST_PLAN

**Выносить в Rust (по убыванию выгоды):**
1. **SeedTree + Scheduler** — горячий цикл `explore`, детерминированный PRNG, обход дерева. Чистые функции, ноль I/O, идеальная граница.
2. **VirtualClock + peek_next** — tight loop в fault-инъекциях, тысячи тиков на прогон.
3. **Trace hash + cassette canonicalization** — сериализация/хеш в горячем пути записи.
4. **ddmin (send-list и choice-sequence)** — квадратично-кубическая сложность, Rust даёт 10–50×.
5. **Faults-инжектор (timeout/dupe/drop/reorder)** — если он в hot path симуляции.

**ОСТАВИТЬ в Python:**
- CLI, `doctor`, `explain`, `bundle`, honesty matrix, docs — всё, что про UX и текст.
- `SimNetwork` mailbox-логика верхнего уровня (partition-политика, egress-гейт) — там важна читаемость и аудируемость.
- Cassette I/O (файлы, JSON) — граница с диском, пусть будет в Python, Rust получает уже буфер.
- Faults-конфиг (парсинг, валидация) — Python; Rust получает готовый план инъекций.
- MCP server — Python (mcp-sdk), Rust не нужен.

**API-границы Python↔Rust:**
- Один crate `chronoforge_core`, один `#[pymodule] chronoforge_core`.
- Вход: примитивы (`u64` seed, `Vec<u8>` cassette-buffer, `&[Choice]`), выход: примитивы + `Vec<u8>` (canonical trace).
- Никаких Python-объектов в Rust-сигнатурах, кроме `PyBytes`/`PyList[int]` на границе.
- Все ошибки — `PyResult` с типизированным `CoreError` → Python-исключение.
- Версия ABI: `chronoforge_core.__abi_version__`, проверяется в `doctor`.

**Минимальный crate для одной сборки:**
- `maturin` + `pyo3` (abi3, `python>=3.10`), `serde` + `bincode` (canonical), `rand_chacha` (детерминированный PRNG), `blake3` (hash). Всё.
- `Cargo.toml` один, `pyproject.toml` с `[tool.maturin]`, `pip install -e .` остаётся рабочим: maturin-backend подхватывает и Python-пакет, и Rust-extension.
- Fallback: если `chronoforge_core` не импортируется — Python-реализация (pure-python reference), `doctor` ругается `WARN: rust-accel unavailable`, но не падает. Это критично для «без ломки pip install -e».

**Правило:** Rust — только ускорение, не источник истины. Эталон — Python-референс; тесты сравнивают выходы Rust и Python на N seed'ах (property-based, `hypothesis`).

## HYBRID_NET

**Режимы (взаимоисключающие, явные):**
- `local` (default) — только `SimNetwork` mailbox + cassettes. Egress запрещён на уровне кода (не флагом, а отсутствием клиента).
- `hybrid` — локально по умолчанию, egress только через явный allowlist и только на явно помеченные вызовы.
- `egress` — не отдельный режим, а **свойство вызова** внутри `hybrid`. Отдельного «всё в сеть» нет — это анти-паттерн.

**CLI:**
- `--net=local|hybrid` (default `local`).
- `--egress-allow=host1,host2` — **обязателен** при `--net=hybrid`, иначе fail-closed с кодом 2.
- `--egress-deny-file=path` — deny-list, применяется поверх allowlist.
- `--egress-cassette=path` — куда пишутся ответы; обязателен при `hybrid`.
- `--egress-record=on|off` (default `on` в hybrid; `off` только для отладки, помечается в trace).
- `--egress-replay-only` — сеть запрещена, читаем только cassette; для CI/doctor.

**Политика (fail-closed, deny-by-default):**
1. Egress-вызов без `--net=hybrid` → `EgressDenied(reason="net=local")`.
2. Host не в allowlist → `EgressDenied(reason="not_allowed")`.
3. Host в deny-list → `EgressDenied(reason="denied")` (deny сильнее allow).
4. Нет cassette-пути → `EgressDenied(reason="no_cassette")`.
5. Схема не `https` → `EgressDenied(reason="scheme")`.
6. IP-литерал в приватном диапазоне / loopback / link-local / metadata-IP → `EgressDenied(reason="ssrf")`. Резолв DNS → проверка **всех** A/AAAA против SSRF-списка **до** соединения; повторная проверка после редиректа (редиректы запрещены по умолчанию).
7. Таймаут жёсткий (default 5s), размер ответа ограничен (default 1 MiB), иначе `EgressDenied(reason="budget")`.
8. Любой отказ → trace-событие `egress_denied`, прогон **не падает**, а фиксирует отказ как наблюдаемое поведение (это часть honesty).

**Cassette binding:**
- Ключ записи: `(host, method, path, sha256(body), allowlist_version)`.
- Значение: `{status, headers_subset, body_bytes, recorded_at, policy_hash}`.
- `policy_hash` = хеш allowlist+deny-list+SSRF-конфига на момент записи. При replay policy_hash **не** обязан совпадать (иначе replay ломается при смене политики), но несовпадение пишется в trace как `policy_drift`.
- Replay: `--egress-replay-only` читает cassette, сеть не трогает. `doctor` проверяет: cassette читается, хеши совпадают, нет «дырок» (запрос без ответа).
- Fingerprint bundle включает `egress_policy_hash` и `cassette_manifest_hash`.

**Безопасность:**
- SSRF-фильтр обязателен (см. п.6). Allowlist — по hostname, не по IP.
- Никаких редиректов, никаких `file://`, `ftp://`, `gopher://`.
- Прокси-переменные окружения **игнорируются** (иначе allowlist обходится).
- Логи egress не содержат тел запросов/ответов по умолчанию (только хеши).

**Honesty wording (в `explain` и honesty matrix):**
- «`local` — сеть недоступна by construction; прогон детерминирован.»
- «`hybrid` — egress разрешён только для перечисленных хостов; отказы фиксируются как события, не как ошибки.»
- «Replay без сети даёт тот же trace, что и запись, при совпадении cassette-манифеста; при `policy_drift` trace помечается.»
- «Мы **не** гарантируем, что внешний сервис ведёт себя так же при replay — cassette фиксирует наблюдаемое, не контракт.»

## UX_GAPS

**Новичок:**
- Нет `chronoforge quickstart` — одной команды «seed → explore → explain → bundle» с человекочитаемым выводом.
- `--help` не разделён на «local-режим» и «hybrid-режим»; флаги egress пугают.
- Нет примера cassette в репо (`examples/cassettes/hello.json`) — непонятно, как выглядит.
- Honesty matrix только в тексте; нужна `honesty.html` (см. ниже) и `honesty.md` рядом с README.
- Ошибки `EgressDenied` — коды без расшифровки; нужна таблица `reason → что делать`.

**Специалист:**
- Нет `chronoforge doctor --json` — только человекочитаемый вывод; CI не распарсит.
- `explain` не принимает `--trace=path` для объяснения **чужого** trace (только своего прогона).
- Нет `chronoforge diff traceA traceB` — сравнение двух прогонов (полезно для shrink-верификации).
- `bundle fingerprint` не показывает, какие поля изменились между версиями схемы.
- Нет `--seed-range=a..b` для `explore` (только один seed или список).
- Shrink не пишет `shrink_report.json` (что выкинуто, что осталось, почему остановились).

**Общее:**
- Нет `CHRONOFORGE_*` env-переменных для дефолтов (кроме флагов) — в CI неудобно.
- Нет `--quiet`/`--verbose` единообразно по всем командам.

## MUST_WAVE2

Одна интенсивная сборка, реалистично:

1. **Choice-sequence shrink** (HIGH) — ddmin по choice-последовательности, `shrink_report.json`, интеграция в `explore` и CLI `chronoforge shrink --by=choice`.
2. **Liveness/starvation инварианты** (HIGH) — базовые: `no_starvation(node, window)`, `progress_or_quiescent`, детект retry-loop; в `explore` как проверяемые свойства; в `explain` — EN/RU формулировки.
3. **Hybrid net v0** (HIGH) — режимы `local|hybrid`, `--egress-allow`, `--egress-cassette`, `--egress-replay-only`, SSRF-фильтр, deny-by-default, cassette binding с `policy_hash`, trace-события `egress_denied`/`policy_drift`. Без реальных сетевых вызовов в тестах — только mock-сервер на loopback (и он же в SSRF-тестах как «должен быть запрещён»).
4. **Disk faults v0** (MED) — `ENOSPC`, `EIO`, `EROFS`, `corrupt_cassette` как Faults-типы; cassette-write путь уважает их; `doctor` проверяет cassette-integrity.
5. **`doctor --json` + honesty.html** (MED) — машиночитаемый doctor, статическая HTML-страница honesty matrix (генерится из одного источника правды, не руками).
6. **Rust-ускорение — НЕ в этой волне.** Только подготовка: `chronoforge_core` crate-скелет + `maturin` в `pyproject.toml` + fallback-детект в `doctor`. Реальное ускорение — wave3.

MCP server — сознательно в LATER (см. ниже), потому что зависит от стабилизации CLI/doctor-контракта.

## BUILD_SPEC

**Файлы (новые/изменённые):**

```
src/chronoforge/
  shrink/
    __init__.py
    choice_ddmin.py        # NEW: ddmin по choice-sequence
    report.py              # NEW: shrink_report.json schema
  invariants/
    __init__.py
    liveness.py            # NEW: no_starvation, progress_or_quiescent, retry_loop
  net/
    __init__.py
    policy.py              # NEW: EgressPolicy, allowlist/denylist, SSRF-фильтр
    egress.py              # NEW: EgressClient (mockable), cassette binding
    cassette_egress.py     # NEW: запись/чтение egress-cassette, policy_hash
  faults/
    disk.py                # NEW: ENOSPC/EIO/EROFS/corrupt_cassette
  doctor/
    checks.py              # EDIT: +cassette-integrity, +egress-policy, +rust-accel-warn
    json_out.py            # NEW: --json
  honesty/
    matrix.py              # EDIT: +egress/liveness/disk строки
    render_html.py         # NEW: honesty.html из matrix.py
  cli.py                   # EDIT: --net, --egress-*, shrink --by=choice, doctor --json
crates/
  chronoforge_core/
    Cargo.toml             # NEW: скелет, пустой #[pymodule]
    src/lib.rs             # NEW: __abi_version__ = 0
pyproject.toml             # EDIT: [tool.maturin], fallback-детект
tests/
  test_shrink_choice.py    # NEW: property-based, hypothesis
  test_liveness.py         # NEW: starvation/retry-loop кейсы
  test_egress_policy.py    # NEW: deny-by-default, SSRF, allowlist, replay
  test_egress_cassette.py  # NEW: policy_hash, policy_drift, replay без сети
  test_disk_faults.py      # NEW: ENOSPC/EIO/EROFS/corrupt
  test_doctor_json.py      # NEW: схема JSON, стабильность полей
  test_honesty_html.py     # NEW: рендер из matrix, нет ручных строк
  test_rust_fallback.py    # NEW: без chronoforge_core всё работает, doctor WARN
examples/
  cassettes/
    hello.json             # NEW: пример egress-cassette
  honesty.html             # NEW: сгенерированный пример
```

**Команды:**

```bash
# сборка (без ломки pip install -e .)
pip install -e .
maturin develop --manifest-path crates/chronoforge_core/Cargo.toml  # опционально

# тесты
pytest -q
pytest -q tests/test_egress_policy.py -k ssrf
pytest -q tests/test_shrink_choice.py --hypothesis-seed=0

# CLI smoke
chronoforge doctor --json | jq .
chronoforge explore --seed=1 --net=local
chronoforge shrink --by=choice --trace=trace.json
chronoforge explore --seed=1 --net=hybrid --egress-allow=example.com \
  --egress-cassette=examples/cassettes/hello.json
chronoforge explore --seed=1 --net=hybrid --egress-replay-only \
  --egress-cassette=examples/cassettes/hello.json
chronoforge explain --trace=trace.json --lang=ru
```

**Тесты (обязательные к прохождению):**
- `test_egress_policy.py::test_deny_by_default` — без `--net=hybrid` любой egress → `EgressDenied`.
- `test_egress_policy.py::test_ssrf_loopback` — `127.0.0.1`, `::1`, `169.254.169.254`, `10.0.0.1` → deny.
- `test_egress_policy.py::test_redirect_blocked` — 302 на allowlist-хост → deny.
- `test_egress_cassette.py::test_replay_no_network` — monkeypatch socket → replay проходит.
- `test_egress_cassette.py::test_policy_drift` — смена allowlist → trace содержит `policy_drift`, replay не падает.
- `test_shrink_choice.py::test_minimal_witness` — shrink даёт witness, который всё ещё падает, и меньше исходного.
- `test_liveness.py::test_starvation_detected` — узел без сообщений N тиков → инвариант срабатывает.
- `test_disk_faults.py::test_enospc_cassette` — запись cassette при ENOSPC → trace-событие, не crash.
- `test_doctor_json.py::test_schema_stable` — поля JSON не пропадают между прогонами.
- `test_rust_fallback.py::test_no_rust` — `chronoforge_core` отсутствует → всё работает, doctor WARN.
- `test_honesty_html.py::test_single_source` — HTML генерится из `matrix.py`, ручных строк нет.

**Definition of done для wave2:**
- Все тесты зелёные, `pip install -e .` работает без Rust.
- `doctor --json` валиден по схеме, `honesty.html` открывается в браузере.
- `explore --net=hybrid` без `--egress-allow` падает с кодом 2 и внятным сообщением.
- `shrink --by=choice` даёт `shrink_report.json` с diff.
- Liveness-инварианты видны в `explain` EN/RU.
- Ни одного сетевого вызова в тестах, кроме loopback-mock (и он в SSRF-тестах как «должен быть запрещён»).

## LATER

- **MCP server** — после стабилизации `doctor --json` и CLI-контракта; MCP-обёртка над уже стабильными командами, не раньше.
- **Rust-ускорение (реальное)** — wave3: SeedTree, VirtualClock, ddmin, trace-hash. Сейчас только скелет + fallback.
- **HTML honesty console как интерактив** — wave2 даёт статический `honesty.html`; интерактив (фильтры, поиск) — потом.
- **Полные liveness/starvation-инварианты** — wave2 даёт базовые; формальная верификация (TLA+-подобное) — отдельно, вне scope.
- **Disk faults сверх v0** — `EIO` на чтение cassette, частичная запись, fsync-семантика — wave3.
- **Egress: POST/PUT, аутентификация, rate-limit** — wave2 только GET/HEAD; остальное — по мере надобности, с тем же deny-by-default.
- **PyO3 abi3 + wheels для CI** — wave3, вместе с реальным ускорением.
- **VOPR-style seed+commit интеграция** — обсудить с VOPR-дисциплиной отдельно; в wave2 не тянем.
- **FoundationDB-sim backend** — вне scope, отдельный трек.
- **`chronoforge diff traceA traceB`** — полезно, но не блокирует wave2; в UX_GAPS зафиксировано.
