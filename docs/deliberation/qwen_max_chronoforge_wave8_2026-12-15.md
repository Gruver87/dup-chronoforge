# Qwen Max wave8

Runner: qwen4-max @ https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1

# DUP ChronoForge — WAVE 8 (0.1.7 → 0.1.8)

`ready = false` · fail-closed по умолчанию · без гипервизора · PyPI — только подготовка
Позиция одного архитектора DST; кросс-модельного консенсуса не заявляю.

---

## MISSED_AFTER_017

### HIGH

| ID | Дыра | Мельчайший нюанс, который её делает больной |
|---|---|---|
| H-01 | **Нет объявленного determinism-envelope и tripwire** | CI гоняет ubuntu+windows, но **не сравнивает `trace_digest` между ними**. Две зелёные ОС ≠ детерминизм. Утечки: `hash(str)` без `PYTHONHASHSEED`, итерация `set`/`dict`-из-`set`, `os.listdir`/`glob`/`iterdir` (порядок FS), `id()`/`repr(obj)` с адресом в трейсе, `time.*`, `random`/`secrets`/`uuid4`/`os.urandom`, `socket`, реальные потоки, `float` (`-0.0`, порядок суммирования, `NaN/Inf`), `TZ`/locale |
| H-02 | **Формат кассеты не заморожен** | Нет JSON Schema v1 c `additionalProperties:false`. Python `json` **молча берёт последний дубликат ключа**; молча принимает `NaN/Infinity`; `int`-ключи dict после round-trip становятся строками. Нет лимитов размера/глубины, нет compat-матрицы и явного отказа при replay чужой `schema_version` |
| H-03 | **Нет корпуса регрессий** | Найденный баг не превращается в вечный тест. Нет стабильного **bug fingerprint** → дедуп невозможен, `explore` переоткрывает одно и то же. Fingerprint по номерам строк/адресам ломается при каждом рефакторе |
| H-04 | **Семантика неполноты отсутствует** | `explore --budget-steps` при исчерпании бюджета неотличим от «багов нет». Нет `status=incomplete`, нет метрики покрытия/разнообразия расписаний, нет resume-чекпойнта, нет деривации под-сидов (`seed → blake2(seed‖worker‖epoch)`), нет vacuity-guard для explore (есть только для shrink) |
| H-05 | **MCP-контракт мягкий** | Любой `print` в SUT/библиотеке ломает JSON-RPC по stdout. Нет negotiation `schema_version`, нет drift-теста `glama.json ↔ tools/list`, нет budget/cancel/timeout, нет workspace-jail, нет детерминированного порядка ключей и cap на размер ответа |
| H-06 | **Безопасность артефактов** | Если где-то `pickle`/`yaml.load` — кассета = RCE. Распаковка repro: zip-slip, symlink-escape, `tarfile` без `filter="data"`. В bundle утекают `$HOME`, имя юзера, весь `env` (токены). Path traversal через MCP-аргументы |
| H-07 | **`contracts.GAPS` декларативен, не enforced** | Нет команды `ready`, которая при открытом high-гэпе возвращает `ready=false` + ненулевой код. Version drift: `pyproject` / `__version__` / `glama.json` / MCP `serverInfo` / `install.sh` ref / `.bat` / docs-бейдж |
| H-08 | **Windows-специфика не закрыта тестом** | CRLF в кассете, `cp1251` консоль, case-insensitive коллизии имён кассет, `MAX_PATH` 260, `os.replace` при заблокированном AV файле, PyInstaller: `freeze_support()`, spawn-реимпорт `__main__`, `__file__` vs `importlib.resources`. `.exe` не проверяется на **паритет дайджеста** с pip-установкой |

### MED

- **M-01** shrink: нет различения `local_minimal` / `global_minimal` (второе недоказуемо — заявлять нельзя), нет отдельного `--shrink-steps`, нет проверки **тождества предиката** (shrink «переезжает» на другой баг), нет proof-артефакта с числом отклонённых соседей.
- **M-02** fault-модель неполна: torn/partial write, порядок `fsync`/`rename`, `ENOSPC`/`EIO`, dup/reorder/drop, clock backward, restart-after-crash. Нет каталога fault-ID.
- **M-03** виртуальные часы не покрывают `asyncio.loop.time`/`call_later`/timeout; wall-clock допустим **только как abort → `incomplete`**, не как исход.
- **M-04** exit codes: нет контрактного теста полноты/стабильности; нет отдельных кодов для determinism-violation / incomplete / replay-incompatible.
- **M-05** `init --force .bak`: молча перезаписывает предыдущий `.bak`; нет `--restore`; нет поведения при занятом файле.
- **M-06** `repro` без `verify`: не сверяет env-fingerprint и версию → «реплей прошёл» на другом окружении ничего не значит.
- **M-07** docs-drift: команды из BEGINNER/INSTALL не исполняются в CI; RU/EN расходятся; нет матрицы «симптом → код → действие».
- **M-08** event-log без `schema_version` и стабильного порядка; в трейс попадают длительности и абсолютные пути → дайджест нестабилен.
- **M-09** зависимости не запинены, нет lock, нет offline-install и no-egress теста.
- **M-10** Glama Dockerfile не pinned по digest, offline-build не проверен, root-user.

### LOW

L-01 глоссарий DST RU/EN + «DST за 60 секунд» · L-02 `--json` везде, стабильный порядок ключей, логи только в stderr · L-03 LICENSE/NOTICE/CHANGELOG, single-source версии · L-04 `NO_COLOR`, не-TTY, прогресс без wall-clock · L-05 примеры SUT (kv/queue/cache) + «первый баг за 5 минут» · L-06 uninstall/upgrade, `DUP_HOME`/XDG, uvx-cache вне workspace · L-07 `python -O` стрипает `assert` (инварианты только через явный `raise`), pinned `recursionlimit`, порядок warnings · L-08 SBOM/provenance — подготовка.

---

## MUST_WAVE8 (0.1.8)

**W8-01 · DETERMINISM_ENVELOPE + tripwire + cross-gate дайджестов.**
Манифест `envelope.json`: что детерминировано, что вынесено на границу (boundary-leder). Runtime-firewall патчит `time/random/secrets/uuid4/os.urandom/socket/threading/open` вне allowlist → `DeterminismViolation`, не «повезло». CI сравнивает `trace_digest` ubuntu↔windows и py3.11/3.12/3.13. Расхождение = провал гейта, не warning.

**W8-02 · Cassette v1 frozen + security-валидатор.**
JSON Schema v1 (`additionalProperties:false`), канонический JSON (`sort_keys`, `ensure_ascii=False`, `separators`, `allow_nan=False`), запрет не-строковых ключей, reject дубликатов через `object_pairs_hook`, cap размера/глубины, только JSON (никакого pickle/yaml.load). Compat-матрица + `cassette-migrate` и **явный отказ** при несовместимости. Safe-extract repro (zip-slip/symlink/`filter="data"`).

**W8-03 · Corpus + bug fingerprint.**
Каждый найденный баг → минимальная кассета в `corpus/`, CI реплеит весь корпус. Fingerprint = `blake2b(predicate_id ‖ invariant_id ‖ normalized_qualname_frames)` — без адресов, номеров строк, путей, времени. Дедуп и регрессия становятся возможными.

**W8-04 · Explore: неполнота первоклассна.**
`status ∈ {ok, violated, incomplete, unknown}`; исчерпан бюджет → `incomplete` + `ready=false` + отдельный exit-код. Метрики: уникальные abstract-state хэши, покрытые пары enabled-actions, префиксы расписаний. Resume-чекпойнт, деривация под-сидов, vacuity-guard на explore.

**W8-05 · MCP hardening.**
stdout — только JSON-RPC (тест-страж), логи в stderr; negotiation `schema_version`; drift-тест `glama.json ↔ tools/list ↔ serverInfo`; budget/cancel/timeout на каждый вызов; workspace-jail (realpath + запрет symlink-escape); детерминированный вывод, cap размера + курсор; маппинг ошибок в exit-codes.

**W8-06 · `contracts.GAPS` enforced + `ready` + `doctor` + version single-source.**
Реестр гэпов: `id, severity, status, since, closing_test, owner`. Тест: каждый `closing_test` существует. `ready` fail-closed: открытый high или неизвестное состояние → `ready=false`, ненулевой код. `doctor --json` — env-fingerprint по allowlist (без секретов). Один источник версии + drift-тест по 7 местам.

**W8-07 · Windows/portable-exe паритет + атомарность записи.**
Launchers выставляют `PYTHONHASHSEED=0 PYTHONUTF8=1 PYTHONUNBUFFERED=1 TZ=UTC`; все `open(..., encoding="utf-8", newline="\n")`; пути в манифестах — `as_posix()`; ID кассет — lower base32/blake2s-16 (case-insensitive FS, короткий путь). Атомарная запись `tmp+os.replace`, при блокировке — **fail-closed**, а не «retry как повезёт» (retry-исход пишется в boundary-ledger). CI: `.exe` даёт тот же `trace_digest`, что pip. `install.sh`: `set -euo pipefail`, без sudo, checksum, offline-режим.

**W8-08 · Docs beginner+specialist, исполняемые.**
BEGINNER RU/EN: «первый баг за 5 минут» на встроенном SUT. Specialist: `DETERMINISM_ENVELOPE.md`, `CASSETTE_V1.md`, `FAULT_MODEL.md`, `SHRINK.md`, `MCP_CONTRACT.md`, `THREAT_MODEL.md`. CI исполняет команды из доков и сверяет RU/EN структуру. Матрица troubleshooting «симптом → exit-code → действие». PyPI — **только подготовка**: метаданные, sdist/wheel, `twine check`, SBOM; publish не выполняется и не требуется.

---

## BUILD_SPEC

### Файлы (новые/изменяемые)

```
src/dup_chronoforge/
  envelope.py            # манифест + tripwire + boundary-ledger
  canon.py               # canonical JSON, digest, scrub (пути/адреса/длительности)
  cassette/
    schema_v1.json
    validate.py          # dup-keys, NaN, depth/size, non-str keys
    migrate.py           # v0→v1, refusal policy
  corpus.py              # add/list/replay/prune + fingerprint
  explore/
    scheduler.py         # seed derivation, resume, coverage
    faults.py            # каталог fault-ID
  shrink.py              # predicate identity, local_minimal proof
  repro.py               # pack/verify/unpack --safe, env allowlist
  mcp/
    server.py            # stdout guard, negotiation, jail, budget
    manifest.py          # tools ↔ glama.json
  contracts/gaps.json    # enforced registry
  ready.py  doctor.py  versions.py
schemas/{envelope,trace,event,gaps,coverage,minimality}.json
docs/{DETERMINISM_ENVELOPE,CASSETTE_V1,FAULT_MODEL,SHRINK,MCP_CONTRACT,THREAT_MODEL}.md
docs/{BEGINNER.ru,BEGINNER.en,INSTALL,TROUBLESHOOTING,EXIT_CODES}.md
corpus/.gitkeep  examples/{kv,queue,cache}/
glama.json  Dockerfile.glama  packaging/{sbom.py,check_meta.sh}
```

### Команды

```bash
dup-chronoforge doctor --json
dup-chronoforge ready --json                      # fail-closed, open high → non-zero
dup-chronoforge envelope --check --strict
dup-chronoforge determinism-check --repeat 3 --seed 0xC0FFEE
dup-chronoforge cassette-validate --schema v1 --strict --max-bytes 8388608 --max-depth 64
dup-chronoforge cassette-migrate --to 1 --dry-run
dup-chronoforge explore --seed S --budget-steps 20000 --resume --coverage-report cov.json
dup-chronoforge shrink --cassette C --predicate P --shrink-steps 5000 --proof minimality.json
dup-chronoforge corpus add --from-run R ; corpus replay --all
dup-chronoforge repro pack R -o R.dup ; repro verify R.dup ; repro unpack --safe R.dup
dup-chronoforge mcp --stdio ; mcp-manifest --json
dup-chronoforge contracts gaps --json ; contracts verify
dup-chronoforge schema dump --all
```

### Тесты (маркер `gate`)

| Файл | Инвариант |
|---|---|
| `test_envelope_tripwire.py` | каждая утечка (time/random/urandom/socket/thread/listdir/`id`) → `DeterminismViolation`, не тихий проход |
| `test_digest_matrix.py` | один seed → identical `trace_digest` на 2 ОС × 3 Python × 3 повтора; `.exe` ≡ pip |
| `test_canon.py` | `-0.0`, `NaN/Inf`, non-str keys, dup-keys, порядок ключей, scrub адресов/путей/длительностей |
| `test_cassette_schema.py` | `additionalProperties`, caps, отказ на чужой `schema_version`, migrate round-trip |
| `test_artifact_security.py` | zip-slip, symlink-escape, traversal, bomb (size/depth), отсутствие pickle/yaml.load, scrub секретов в bundle |
| `test_corpus_regression.py` | все кассеты реплеятся; fingerprint стабилен при рефакторе строк/путей |
| `test_explore_incomplete.py` | бюджет исчерпан → `incomplete`, `ready=false`, отдельный код; vacuity-guard; resume даёт тот же хвост |
| `test_shrink_identity.py` | предикат не меняется; `local_minimal` без заявки на глобальность; детерминизм при равном сиде |
| `test_mcp_stdout_purity.py` | «шумный» SUT с `print` не ломает JSON-RPC; negotiation; jail; budget/cancel; cap+cursor |
| `test_manifest_drift.py` | tools ↔ glama.json ↔ serverInfo ↔ версия (7 мест) |
| `test_gaps_enforced.py` | open high → `ready=false`; каждый `closing_test` существует |
| `test_exit_codes.py` | таблица полна, коды не переиспользованы, `unknown → fail-closed` |
| `test_windows_io.py` | CRLF, cp1251-консоль, case-collision, длинный путь, locked `os.replace` → fail-closed |
| `test_docs_exec.py` | команды из BEGINNER/INSTALL исполняются; RU/EN структурный паритет |
| `test_no_egress.py` | ни одного сетевого вызова в run/install/offline |
| `test_dash_O.py` | инварианты живы под `python -O` |

### CI

```
gate: ubuntu-latest × windows-latest × py{3.11,3.12,3.13}
  → pytest -m gate ; artifact: trace_digest.json, coverage.json, envelope.json
digest-equality (needs gate): сравнение всех артефактов; расхождение = fail
security: test_artifact_security + no_egress + dash_O
windows-exe: build PyInstaller → parity digest
docs-exec: команды доков + RU/EN parity + drift
macos: continue-on-error, НЕ гейт, артефакты собираются и попадают в digest-отчёт как informational
packaging-prep: build sdist/wheel + twine check + SBOM (без publish)
```

### Exit codes (расширение, старые номера не переиспользовать)

`0 ok` · `1 violated (баг найден)` · `2 usage` · `3 contract/schema invalid` · `4 determinism violation` · `5 incomplete (budget)` · `6 env unsupported` · `7 io/workspace` · `8 replay incompatible` · `9 internal invariant` · `130 interrupted`.
Неизвестное состояние → `9` + `ready=false`.

### Критерий приёмки волны

0.1.8 готова к тегу, когда: все `gate` зелёные на 2 ОС × 3 Python, `digest-equality` совпал, `.exe` ≡ pip, корпус реплеится, `ready --json` возвращает `ready=false` **только** по перечисленным открытым гэпам (иначе — баг гейта). Ни один отчёт не содержит формулировки «багов нет» — только `ok (bounded, coverage=X)` или `incomplete`.

---

## LATER

- macOS как полноценный гейт (когда очередь runners перестанет врать) + `*nix portable` артефакт.
- PyPI publish: trusted publishing, attestations, SBOM-релиз (подготовка уже в 0.1.8).
- DPOR / partial-order reduction и coverage-guided планировщик вместо случайного блуждания.
- Многопроцессный explore с детерминированной деривацией сидов и слиянием корпусов; распределённый режим.
- Реальные адаптеры SUT: sqlite/FS/HTTP-клиент через boundary-ledger; fault-драйверы как плагины.
- Moirae-подобный scenario-DSL и Moonpool-подобные workload-профили; Roomba/ProofPack-экспорт отчёта.
- Связка с формальной спецификацией (TLA+/инварианты) и Antithesis/OpenThesis-совместимый экспорт трейсов.
- TUI/интерактивный просмотр расписания, timeline-diff двух реплеев.
- Внешний аудит — опционально, не блокирует релиз и не входит в гейт.
