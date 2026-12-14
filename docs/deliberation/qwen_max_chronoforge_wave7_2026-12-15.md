# Qwen Max wave7

Runner: qwen4-max @ https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1

# DUP ChronoForge 0.1.7 — архитектурный разбор

`ready=false`. Ни один пункт ниже не является заявлением о проверенности — это план гейтов. Терминология статусов: `ok | violated | inconclusive | blocked`. «Зелёный» без выполненного контракта = `inconclusive`.

**Оси сверки с peers** (по классу возможностей, не по маркетингу; `?` — не уверен в текущем состоянии peer):
VOPR → непрерывная проверка инвариантов *на каждом шаге* + state-checker; Antithesis/OpenThesis → покрытие/достижимость и «bug found = артефакт-репро»; faultline → каталог немезисов как расписание; Hairspring/Moonpool/Moirae `?` → шarding/параллельный explore без потери детерминизма; Roomba/ProofPack → install/MCP UX и «одна команда → воспроизведение». Наш дифференциал — **replay-контракт + census + canary**, а не масштаб поиска.

---

## MISSED_AFTER_016

### HIGH

**H1. Replay-контракт не является объектом.** Bundle несёт seed/cassette, но не *условия воспроизводимости*: interpreter+patch, `sched_abi`, `cassette_schema`, env-allowlist-hash, хэши зависимостей, platform/libc. `verify_bundle` на чужой машине даёт «зелёный» по несовместимому окружению. Нюанс: `PYTHONHASHSEED` ставится **до** старта интерпретатора → нужен re-exec с sentinel-переменной против петли re-exec.

**H2. Нет census источников недетерминизма.** Патчится `time/sleep`, но остаются: `os.urandom`, `secrets`, `uuid4`/`uuid1` (MAC), глобальный `random`, `tempfile`-имена, `id()` как tie-break, порядок `set`/`frozenset`, `os.listdir`/`glob`/`Path.iterdir`, порядок `getaddrinfo` (RFC 6724), float в ключах выбора, `heapq` при равных ключах проваливается в сравнение объектов (адресной порядок / `TypeError`), `repr` с `0x...`.

**H3. Shrink не залочен на сигнатуру отказа и не имеет виртуального бюджета.** Минимизатор «переезжает» на другой баг — и это выглядит как успешная минимизация. Wall-clock timeout делает результат shrink невоспроизводимым. `--verify` в том же процессе наследует прогретое состояние.

**H4. Vacuity считается по «не упало», а не по «оракул вычислялся и выбор был».** Нет негативного контроля: заведомо сломанный SUT **обязан** быть пойман. Без canary харнесс структурно способен врать в плюс.

**H5. Egress/SSRF проверяется на URL, а не на подключении.** DNS rebinding (resolve→connect race), `::ffff:127.0.0.1`, decimal `2130706433` / octal `0177.0.0.1` / `127.1`, trailing dot `localhost.`, IDN/гомоглифы, userinfo `http://allowed@evil/`, redirect на внутренний, `HTTP_PROXY/ALL_PROXY/NO_PROXY`, переиспользование пула соединений между политиками, `file://`/`gopher://`, `169.254.169.254` / `fd00:ec2::254`, `0.0.0.0`. Replay-режим не запрещает сеть **жёстко**.

**H6. Bundle как вектор атаки.** tar/zip-slip, symlink/hardlink/device внутри архива, decompression bomb, `pickle`/`yaml.load` в кассетах (RCE при загрузке), секреты в заголовках/URL, права 0644, неатомарная запись кассеты при Ctrl+C → «валидная» partial-кассета.

**H7. MCP-гигиена.** Нет гарантии чистоты stdout (`print`, `rich.Console()` по умолчанию → stdout ломает JSON-RPC), нет песочницы путей/`roots`, нет лимитов вывода и отмены, `honesty` не перечисляет «что НЕ проверено».

**H8. CI не гейтит главное.** Нет cross-OS `record→replay`, нет двойного прогона с **байтовым** сравнением bundle, нет canary-гейта, тесты идут по исходникам, а не по установленному wheel (не видно отсутствующего `package_data`). macOS `continue-on-error` делает бейдж нечестным.

### MED

**M1.** Байтовая воспроизводимость архива: `gzip mtime`, tar `uid/gid/uname/gname/mtime/порядок/pax`, zip `date_time`/`external_attr`/уровень сжатия.
**M2.** `.gitattributes`: `autocrlf` мутирует кассеты и бинарные фикстуры на Windows-checkout — «дрейф» появляется до запуска.
**M3.** Exit codes: коллизия с argparse `2`; нет `result.json` со `schema_version`; нет правила «`0` только при `ok`»; Windows-усечение >255 и отрицательные returncode; SIGINT не выделен. Отдельно: «найден баг» — это **успех продукта** с ненулевым кодом, CI обязан это различать.
**M4.** Doctor не разделяет «могу записывать» / «могу воспроизводить»: APFS case-insensitive (коллизии корпусных имён), MAX_PATH 260, права на symlink, консоль cp1251 → `UnicodeEncodeError` на box-drawing, proxy-env, locale/TZ.
**M5.** `init --force` без бэкапа и маркера владения = тихая потеря пользовательских файлов.
**M6.** Explore: нет дедупа корпуса по сигнатуре покрытия, нет детерминированного порождения `seed=H(master,i)`, нет resume, бюджет только wall-clock.
**M7.** Docs не исполняются в CI → дрейф команд. Нет `LIMITS` / `THREAT_MODEL` / `REPLAY_CONTRACT`. RU/EN-паритет не проверяется.
**M8.** Нет liveness-детектора: quiescence с ненулевыми pending timers = deadlock, сейчас читается как `ok`.
**M9.** Redaction ломает replay-матчинг: ключ кассеты считается по уже отредактированному значению.
**M10.** Нет метрик качества shrink и нет «repro одной командой» из bundle (ProofPack-класс).

### LOW

**L1.** `NO_COLOR`, ASCII-fallback, TTY-детект, прогресс только в stderr.
**L2.** `--version` без git-sha и версий схем.
**L3.** ANSI/log-injection при печати чужих логов (`\x1b]0;…\a`, `\x1b[2J`, подделка строк через `\n`).
**L4.** Нет completion, нет `--json` у всех команд, нет алиаса `repro`.
**L5.** `install.sh` без sha256/пиннинга версии; `install.bat`: пробелы в `%~dp0`, execution policy, наличие `curl` vs `certutil`.
**L6.** Unsigned exe/SmartScreen не описан честно; SBOM/attestation нет.
**L7.** Glama Dockerfile: root, непиннутый base, нет лимитов.

---

## MUST_WAVE7

Восемь пунктов, одна сборка, без гипервизора, без обязательной публикации на PyPI.

**W1 — REPLAY_CONTRACT v1 + fail-closed verify** *(H1, M3, M4)*
Контракт — объект в bundle: `contract_version`, `sched_abi`, `cassette_schema`, interpreter, platform, env-allowlist-hash, deps-hash. `verify_bundle` при несовпадении → `blocked`, exit 21. Ослабление — только явным флагом, и тогда статус `inconclusive`, никогда `ok`. Doctor отдаёт `capabilities: {record, replay}` раздельно.
*Критерий:* перенос bundle ubuntu→windows без совпадения контракта не даёт `ok`.

**W2 — DETERMINISM CENSUS + tripwires** *(H2, M2)*
Fail-closed перехват неброкеренных источников внутри sim-scope: entropy, real clock, fs-order, `id()`/address-repr, float-в-ключе-выбора. Отчёт `determinism_census` в `result.json`. Пиннинг `PYTHONHASHSEED/UTF-8/TZ=UTC/LC_ALL` через re-exec с sentinel. `.gitattributes` на бинарные фикстуры.
*Критерий:* тест с `os.urandom` внутри sim падает с exit 22, а не «проходит».

**W3 — CANARY / ANTI-VACUITY GATE** *(H4, M8)*
`selftest --canary`: три заведомо сломанных SUT (недетерминизм, нарушение инварианта, deadlock) — каждый **обязан** быть обнаружен, иначе exit 11 и блокировка релиза. Per-oracle vacuity: `choice_entropy`, `distinct_choice_points`, `nemesis_fired`, `oracle_evaluations`. `ok` запрещён при нулевой энтропии или ни одного вычисления оракула.
*Критерий:* CI-гейт «canary не пойман → сборка красная».

**W4 — SHRINK: signature-lock + виртуальный бюджет** *(H3, M10)*
Сигнатура = `(oracle_id, exception_type, нормализованный хвост traceback, invariant_id)`. Смена сигнатуры = откат шага. Бюджет в vsteps, не в секундах. `--verify` = 2 реплея в **свежих** процессах с пиннингом env. Метрики shrink в отчёте. Wall-truncation → `inconclusive`.
*Критерий:* один вход → байтово один минимизированный выход, дважды.

**W5 — EGRESS v2 + жёсткое разделение record/replay** *(H5, M9)*
Политика применяется к **resolved IP в момент connect**, IP пинуется, Host/SNI остаются исходными, TLS-верификация не ослабляется. Нормализация IP-форм/IDN/trailing-dot/userinfo, re-check на каждом redirect, нейтрализация proxy-env, allowlist схем. Replay = только кассета; промах → exit 41, сеть физически запрещена. Redaction по умолчанию, ключ кассеты — от исходного значения.

**W6 — BUNDLE: воспроизводимые байты + безопасное извлечение + repro** *(H6, M1, M10)*
Архив: сортировка, `mtime=0`, `uid/gid=0`, пустые `uname/gname`, фиксированные права, без gzip-mtime. Manifest sha256, запрет pickle/`yaml.load`, safe-extract (traversal/symlink/bomb/абсолютные пути), права 0600, атомарная запись кассеты (`tmp`+`os.replace`), partial-кассета помечается и не реплеится. `chronoforge repro <bundle>` — одна команда.

**W7 — MCP contract hardening** *(H7, L3)*
Тест чистоты stdout, логи только в stderr, `additionalProperties:false`, песочница workspace+`roots` (resolve → is_relative_to), лимиты вывода с маркером усечения, cancel/timeout → `inconclusive`, `structuredContent`+`outputSchema`, annotations, санитизация ANSI. `honesty` возвращает `ready:false` и явный список непроверенного.

**W8 — CI, который гейтит + docs-as-tests + PyPI-подготовка (без публикации)** *(H8, M7, L5, L6, L7)*
Job'ы: cross-OS record→replay, double-run byte-identical bundle, canary, тесты **на установленном wheel**, извлечение и исполнение docs-команд. Actions пинованы по SHA, `permissions: contents: read`, `timeout-minutes`, `persist-credentials:false`. macOS — non-gating и **явно вынесен из бейджа/required**. PyPI: только `python -m build` + `twine check` + файл workflow с Trusted Publishing, отключённый (`workflow_dispatch`, без токена).

> **Линия отсечения:** если не влезаем — W8 урезается до CI-гейтов и wheel-тестов; docs-as-tests и PyPI-подготовка уезжают в 0.1.8. W1–W7 не режутся.

---

## BUILD_SPEC

### Файлы

```
src/chronoforge/
  contract.py            # W1: fingerprint, compare, compat matrix
  census.py              # W2: реестр источников + отчёт
  guards/{entropy,clock,fsorder,hashseed,floatkey}.py
  canary/{run.py,suts/nondet.py,suts/invariant.py,suts/deadlock.py}
  shrink/{signature.py,budget.py}
  net/{policy.py,normalize.py,redact.py}
  bundle/{pack.py,safe_extract.py,manifest.py}
  repro.py
  mcp/{server.py,schema.py,limits.py,sandbox.py}
  result.py              # result.json v1 + карта exit codes
  cli.py                 # --json везде, NO_COLOR, stderr-прогресс
tests/
  test_contract_mismatch.py        test_census_tripwires.py
  test_canary_must_be_caught.py    test_shrink_signature_lock.py
  test_shrink_determinism.py       test_egress_normalize_matrix.py
  test_replay_no_network.py        test_bundle_reproducible_bytes.py
  test_bundle_safe_extract.py      test_mcp_stdout_purity.py
  test_mcp_sandbox.py              test_exit_codes.py
  test_docs_commands.py            test_cross_os_replay.py   # CI-only marker
tools/{docs_extract.py,ci_gate.py}
.github/workflows/{ci.yml,release-prep.yml}   # release-prep: dispatch-only, без токена
docs/{REPLAY_CONTRACT,THREAT_MODEL,LIMITS,DETERMINISM_CENSUS}.md
.gitattributes  .github/dependabot.yml  MANIFEST.in (или hatch include)
```

### Карта exit codes (фиксировать в `result.py` и `EXIT_CODES.md`)

```
0 ok · 10 violated(инвариант) · 11 canary не пойман
20 drift · 21 contract mismatch · 22 census: неброкеренный источник
30 doctor blocked · 40 egress denied · 41 cassette miss(replay) · 42 unsafe bundle
50 budget → inconclusive · 51 cancelled · 60 usage(перекрыть argparse 2) · 70 internal
```
Правило: `exit 0` **только** при `status=="ok"`; `result.json` пишется в `finally` даже при падении.

### Команды

```bash
chronoforge doctor --json                      # capabilities.record / capabilities.replay
chronoforge init --dry-run ; chronoforge init --force --backup
chronoforge run --seed 12345 --mode record --json out/
chronoforge run --seed 12345 --mode replay --json out/   # сеть запрещена
chronoforge shrink --signature-lock --budget-vsteps 200000 --verify 2 --json
chronoforge verify-bundle out/bundle.tar --strict        # mismatch → 21
chronoforge repro out/bundle.tar                          # одна команда
chronoforge selftest --canary                             # не поймал → 11
chronoforge explore --shards 4 --seed-master 7 --resume corpus/
python -m build && twine check dist/*                     # без публикации
```

### Тесты — что именно утверждают

- `test_bundle_reproducible_bytes`: два прогона одного seed → `sha256(archive)` идентичен; отдельно на разных FS.
- `test_cross_os_replay`: артефакт record с ubuntu → replay на windows/macos; при несовпадении контракта ожидается 21, а не `ok`.
- `test_canary_must_be_caught`: параметризация тремя SUT; отсутствие детекта = падение теста.
- `test_shrink_determinism`: identical minimized ChoiceLog дважды; `test_shrink_signature_lock`: подмена бага отклоняется.
- `test_egress_normalize_matrix`: таблица ≥24 враждебных URL/IP-форм → все `40`.
- `test_replay_no_network`: сокет-патч, считающий любые `connect` → тест падает при одном вызове.
- `test_bundle_safe_extract`: `../`, абсолютный путь, symlink, hardlink, bomb-ratio → `42`.
- `test_mcp_stdout_purity`: subprocess MCP-сервера, каждая строка stdout парсится как JSON-RPC.
- `test_exit_codes`: соответствие кодов карте, включая перекрытие argparse и Windows-диапазон.
- `test_docs_commands`: извлечение блоков с маркером `<!-- cf-run exit=N -->` и реальное исполнение.
- Wheel-тест: `pip install dist/*.whl` в чистый venv → `selftest --canary` (ловит отсутствующий `package_data`).

### CI-гейты (required)

`gate:double-run-bytes` · `gate:cross-os-replay` · `gate:canary` · `gate:wheel-install` · `gate:docs-commands` · `gate:mcp-stdout`.
macOS-очередь: `timeout-minutes`, non-gating, отдельный статус в отчёте; бейдж агрегирует **только** required.

---

## LATER

Rust-ядро (wiring, не скелет) · portable *nix tar · SBOM/attestation/подпись релиза · coverage-guided корпус (`sys.monitoring` 3.12) и дедуп по сигнатуре покрытия · swarm-explore с детерминированным шардированием по seed-диапазонам · каталог немезисов как расписание (partition/delay/dup/reorder/disk-full/clock-skew) · непрерывные инварианты на каждом шаге (VOPR-класс) · MCP `resources`/`prompts`/elicitation · подписанный Windows-exe · публикация на PyPI (файлы готовы в 0.1.7, публикация — отдельное решение) · docs-as-tests, если сработала линия отсечения.

**Что 0.1.7 не делает и не должен обещать:** детерминизм уровня ядра/гипервизора, воспроизведение реальных гонок ОС, перф-утверждения, кросс-версионный replay Python. Это идёт в `LIMITS.md` прямым текстом, и `honesty` обязано возвращать это списком. `ready=false`.
