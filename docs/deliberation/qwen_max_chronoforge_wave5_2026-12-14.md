# Qwen Max wave5

Runner: qwen4-max @ https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1

# MISSED_AFTER_014

## HIGH

| # | Дыра | Почему больно |
|---|---|---|
| H1 | MCP нет вообще: нет stdio-точки, `tools/list`, `server.json` | Cursor не может вызвать `run/shrink/verify-bundle`. Hairspring уже doctor+MCP — мы отстаём по интерфейсу, не по ядру |
| H2 | Нет стабильного машинного контракта результата (`result@1`) | MCP начнёт парсить человеческий stdout → хрупко, ломается на первом баннере/варнинге |
| H3 | Нет policy-слоя для неинтерактивного вызова | Агент передаст `..`, абсолютный путь, `--force`, `egress=live`, чужой workspace. Сейчас это CLI-руки пользователя, а не недоверенный вызов |
| H4 | Env-контракт детерминизма не зафиксирован и не проверен | `PYTHONHASHSEED`, TZ, locale, `SOURCE_DATE_EPOCH`, wall-clock/абсолютные пути/hostname/pid в бандле → `verify-bundle` даёт drift между exe/source и Win/Linux |
| H5 | Frozen-exe + spawn не проверен для серверного режима | PyInstaller: `freeze_support()`, повторный spawn, баннер в stdout, cp1251, CRLF → протокол мёртв или процесс висит |
| H6 | Нет single-flight, таймаутов, cancel | Два параллельных вызова трут одни артефакты; Cursor висит на длинном run |
| H7 | `vacuity`/`drift` не в ответе наружу | Агент видит «сбоев не найдено» и делает вывод «корректно». Это ложная уверенность — главный риск продукта |

## MED

- M1: exit codes не оформлены как контракт (таблица + имена + совместимость с 0.1.4).
- M2: `shrink --verify` не декларирует k-из-k повторов и «не сошёлся за бюджет» → сейчас неотличимо от успеха.
- M3: `doctor` не проверяет MCP-готовность (stdio purity, frozen, права на `.chronoforge/`, версия протокола).
- M4: install A/B/C smoke не покрывает `mcp`; PATH/пробелы/OneDrive/长 путь/SmartScreen не описаны для серверного режима.
- M5: `PEERS.md` без честных пробелов против Hairspring / VOPR / Antithesis+OpenThesis / faultline / Moonpool / Moirae.
- M6: нет `docs/MCP.md` в двух уровнях (beginner 5 минут / specialist протокол+политика).
- M7: кассеты: запись новой кассеты = скрытый live egress; в MCP нет запрета по умолчанию.
- M8: нет redakции секретов в ChoiceLog/bundle → токены уезжают в контекст модели.
- M9: `notifications/cancelled` и EOF-shutdown не определены.

## LOW

- L1: Glama: нет `glama.json`, `Dockerfile.mcp`, badges, `docs/GLAMA.md`.
- L2: нет JSON-схем в репо и валидации в CI; нет `--version --json`.
- L3: `.gitignore` для `.chronoforge/`, риск коммита кассет.
- L4: stderr не структурирован (JSON-lines) → диагностика «сервер не виден» мучительна.
- L5: README без сквозного примера «seed → bundle → verify».
- L6: метаданные для листинга (description ≤ ~100 симв., keywords, license).

---

# MCP_SPEC

## Инструменты (5, snake_case, без точек — совместимость клиентов)

### 1. `chronoforge_run`
```json
{
  "type": "object",
  "additionalProperties": false,
  "required": ["target"],
  "properties": {
    "target":   {"type":"string","minLength":1,"maxLength":512,
                 "description":"Сценарий относительно корня workspace, напр. scenarios/transfer.py"},
    "seed":     {"type":["string","null"],"pattern":"^[0-9a-f]{1,16}$","default":null},
    "steps":    {"type":"integer","minimum":1,"maximum":200000,"default":5000},
    "runs":     {"type":"integer","minimum":1,"maximum":64,"default":1},
    "egress":   {"type":"string","enum":["replay","off"],"default":"replay"},
    "cassette": {"type":["string","null"],"maxLength":512},
    "budget_ms":{"type":"integer","minimum":100,"maximum":120000,"default":30000},
    "bundle":   {"type":"boolean","default":true},
    "tags":     {"type":"array","maxItems":8,"items":{"type":"string","maxLength":32}}
  }
}
```
`seed:null` → генерируется, **обязательно возвращается** (`seed_source:"generated"`), повтор возможен только по возвращённому seed.

### 2. `chronoforge_shrink`
```json
{
  "type":"object","additionalProperties":false,
  "properties":{
    "target":{"type":"string","maxLength":512},
    "seed":{"type":["string","null"],"pattern":"^[0-9a-f]{1,16}$"},
    "bundle":{"type":["string","null"],"maxLength":512},
    "verify":{"type":"boolean","default":true},
    "verify_repeats":{"type":"integer","minimum":1,"maximum":10,"default":3},
    "budget_ms":{"type":"integer","minimum":500,"maximum":180000,"default":60000},
    "egress":{"type":"string","enum":["replay","off"],"default":"replay"}
  },
  "anyOf":[{"required":["bundle"]},{"required":["target","seed"]}]
}
```
`verify:false` → результат помечается `verified:false` и **не может** нести `reproduced_failure`; только `unverified_shrink`.

### 3. `chronoforge_verify_bundle`
```json
{
  "type":"object","additionalProperties":false,"required":["bundle"],
  "properties":{
    "bundle":{"type":"string","minLength":1,"maxLength":512},
    "strict":{"type":"boolean","default":true},
    "recompute_digest":{"type":"boolean","default":true},
    "replay":{"type":"boolean","default":false},
    "budget_ms":{"type":"integer","minimum":100,"maximum":120000,"default":20000}
  }
}
```

### 4. `chronoforge_doctor`
```json
{"type":"object","additionalProperties":false,
 "properties":{"scope":{"type":"string","enum":["env","mcp","all"],"default":"all"}}}
```
Только чтение. Никакого `fix`.

### 5. `chronoforge_capabilities`
```json
{"type":"object","additionalProperties":false,"properties":{}}
```
Версии, protocolVersion, список tools, активная политика, лимиты, honesty-манифест, `ready:false`.

## Единый результат (`result@1`) — всегда JSON, всегда `ready:false`

Возврат: `content:[{"type":"text","text":"<compact JSON>"}]`. `structuredContent` дублирует JSON **только** если клиент согласовал ≥ 2025-06-18; на 2024-11-05 — нет.

```json
{
  "schema": "dup.chronoforge.result@1",
  "tool": "chronoforge_run",
  "ready": false,
  "outcome": "no_failure_observed",
  "claim": "bounded-observation-only",
  "exit_code": 0,
  "seed": "9f3a2c",
  "seed_source": "generated",
  "determinism": {
    "virtual_ticks": 4812, "choices_logged": 137,
    "drift": {"detected": false, "fields": []},
    "env_lock": {"PYTHONHASHSEED":"0","TZ":"UTC","SOURCE_DATE_EPOCH":"1700000000"}
  },
  "vacuity": {"vacuous": false, "choices_exercised": 137, "branches_seen": 9},
  "egress": {"mode":"replay","cassette_id":"c-71b2","live_requests":0},
  "evidence": {"bundle":".chronoforge/mcp/9f3a2c-a01/bundle.json",
               "choicelog":".chronoforge/mcp/9f3a2c-a01/choicelog.jsonl"},
  "repro_cli": "chronoforge run scenarios/transfer.py --seed 9f3a2c --steps 5000",
  "not_proven": ["корректность вне исследованных расписаний",
                 "отсутствие гонок при реальном параллелизме",
                 "поведение живого egress"],
  "limits": ["steps<=5000","budget_ms=30000","один процесс, один seed"],
  "truncated": false,
  "version": {"chronoforge":"0.1.5","python":"3.11.9","platform":"win32"}
}
```

`outcome` ∈ `reproduced_failure | no_failure_observed | inconclusive | unverified_shrink | refused | error`.
**Слова `PASS` нет нигде.** `no_failure_observed` ≠ корректность; это наблюдение в границах бюджета. `ready:false` даже когда все проверки doctor зелёные (`checks_passed`, не «system ready»).

`isError`: finding = **успешный вызов** (`isError:false`, `outcome:reproduced_failure`). `isError:true` только для policy-refusal / error / невалидного домена. Мусор в JSON-RPC → протокольная ошибка.

## stdio protocol

- JSON-RPC 2.0, **NDJSON**: одно сообщение = одна строка `\n`, UTF-8, без pretty-print.
- **stdout — только протокол.** Логи, баннеры, прогресс, traceback → stderr (JSON-lines). Ни одного `print()` из ядра в режиме mcp.
- `initialize` → `protocolVersion:"2024-11-05"`, `capabilities:{"tools":{"listChanged":false}}`, `serverInfo:{"name":"dup-chronoforge","version":"0.1.5"}`. Другая версия клиента → отвечаем своей поддерживаемой; строгий клиент пусть отвалится (fail-closed).
- Методы: `initialize`, `notifications/initialized`, `ping`, `tools/list`, `tools/call`, `notifications/cancelled`. Ресурсов/промптов/HTTP/SSE в 0.1.5 нет.
- До `initialize` любой `tools/*` → `-32002 NOT_INITIALIZED`. Неизвестный метод → `-32601`. Битый JSON → `-32700`. Unknown tool / лишнее поле → `-32602`.
- Ошибки: `-32001 REFUSED_POLICY`, `-32003 BUSY`, `-32004 BUDGET_EXCEEDED`, `-32005 NOT_FOUND`.
- **Single-flight**: один job на процесс. Второй параллельный `tools/call` → `BUSY`, не очередь.
- Таймаут: `budget_ms` + жёсткий потолок 120 s; превышение → `inconclusive` + `BUDGET_EXCEEDED`, дети убиваются.
- `_meta.progressToken` есть → `notifications/progress` раз в 2 s (иначе Cursor режет по своему таймауту).
- `notifications/cancelled` → best-effort отмена job, ответ не отправляется.
- EOF на stdin → graceful shutdown, kill детей, exit 0. Никакого демона/сокета.
- Ответ ≤ 64 KiB: `truncated:true` + путь к полному артефакту. Тела кассет и секреты не возвращаются никогда (redaction по allowlist-ключам).

## CLI entry

- `chronoforge mcp` — основной (console_scripts).
- `python -m dup_chronoforge.mcp_server` — эквивалент.
- `scripts/mcp_server.py` — тонкий shim для source-запуска.
- `chronoforge mcp --selftest` — прогоняет stdio-smoke в процессе, печатает отчёт **в stderr**, exit по таблице кодов. Проверка установки без Cursor.
- `chronoforge mcp --print-config cursor` — печатает snippet и выходит (не сервер).
- Frozen: `mcp` вызывает ядро **in-process**, без re-spawn exe; `multiprocessing.freeze_support()` первой строкой.

## server.json

```json
{
  "$schema": "https://static.modelcontextprotocol.io/schemas/2025-09-29/server.schema.json",
  "name": "io.github.Gruver87/dup-chronoforge",
  "description": "Deterministic simulation testing: seeded runs, verified shrink, bundle verification. Never reports PASS.",
  "version": "0.1.5",
  "repository": {"url": "https://github.com/Gruver87/dup-chronoforge", "source": "github"},
  "packages": [{
    "registryType": "pypi",
    "identifier": "dup-chronoforge",
    "version": "0.1.5",
    "transport": {"type": "stdio"},
    "packageArguments": [{"type": "positional", "value": "mcp"}],
    "environmentVariables": [
      {"name":"CHRONOFORGE_MCP_ROOT","description":"Абсолютный корень workspace; всё вне — REFUSED","isRequired":true},
      {"name":"CHRONOFORGE_MCP_BUDGET_MS","description":"Потолок бюджета, по умолчанию 30000","isRequired":false},
      {"name":"CHRONOFORGE_MCP_READONLY","description":"1 = запретить запись артефактов","isRequired":false}
    ]
  }]
}
```
Публикация в registry — отдельный ручной шаг, **не гейт 0.1.5**. Файл валиден локально, и этого достаточно.

## Glama

- `glama.json`: `{"$schema":"https://glama.ai/mcp/schemas/server.json","maintainers":["Gruver87"]}`
- `Dockerfile.mcp`: `python:3.11-slim`, non-root uid 10001, `pip install dup-chronoforge==0.1.5`, `ENV CHRONOFORGE_MCP_ROOT=/work`, `ENTRYPOINT ["chronoforge","mcp"]`, сеть в рантайме не нужна.
- README badges:
  `[![dup-chronoforge MCP](https://glama.ai/mcp/servers/@Gruver87/dup-chronoforge/badge)](https://glama.ai/mcp/servers/@Gruver87/dup-chronoforge)`
- `docs/GLAMA.md`: имя, короткое описание, 5 tools, honesty-формулировки («no PASS, ready:false»), политика egress, лимиты, что листинг/сборка Glama — внешние и не влияют на готовность.

## Cursor `.cursor/mcp.json`

```json
{
  "mcpServers": {
    "chronoforge": {
      "command": "C:\\Tools\\chronoforge\\chronoforge.exe",
      "args": ["mcp"],
      "env": {
        "CHRONOFORGE_MCP_ROOT": "C:\\Users\\me\\proj",
        "PYTHONHASHSEED": "0",
        "PYTHONIOENCODING": "utf-8"
      }
    }
  }
}
```
Вариант B (uvx): `"command":"uvx","args":["--from","dup-chronoforge==0.1.5","chronoforge","mcp"]`.
Вариант C (venv): `"command":"C:\\proj\\.venv\\Scripts\\python.exe","args":["-m","dup_chronoforge.mcp_server"]`.
**`${workspaceFolder}` в mcp.json не разворачивается надёжно — только абсолютные пути.** Auto-run инструментов оставить выключенным.

## Границы — чего MCP НЕ делает

- **Никакого live egress.** `egress ∈ {replay,off}`; запись новых кассет запрещена; `live` — только CLI с существующим hybrid-allow+SSRF, вне MCP.
- Никаких delete/overwrite исходников, `init --force`, `pip install`, git-операций, shell-строк.
- Запись только в `.chronoforge/mcp/<run_id>/` внутри `CHRONOFORGE_MCP_ROOT`; `..`, симлинки наружу, абсолютные чужие пути → `REFUSED_POLICY`.
- Никаких `PASS`, «verified correct», «production ready», soak-формулировок; `ready:false` всегда.
- Никакого L1/blockchain/anchoring, никаких обязательных внешних аудитов, никаких сетевых вызовов в рантайме.
- Никакого HTTP/SSE-транспорта, демона, прослушивания портов.
- Rust-скелет не подключён и не выдаётся за работающий.

---

# MUST_WAVE5 (0.1.5, одна сборка)

**M1 — MCP (обязателен).** `mcp_server.py` + 5 tools + NDJSON stdio 2024-11-05 + policy/single-flight/budget/cancel + `chronoforge mcp`, `--selftest`.

**M2 — `result@1` + `--json` в CLI.** Один envelope из ядра; `run/shrink/verify-bundle/doctor --json`; схема в репо; golden-тесты. MCP и CLI не расходятся ни полем.

**M3 — Env-lock + scrub бандла + cross-OS verify.** Фикс `PYTHONHASHSEED/TZ/locale/SOURCE_DATE_EPOCH`; scrub wall-clock, абс-путей, hostname, pid; `sort_keys`, `/` в путях; одинаковый digest Win/Linux; расхождение → `inconclusive` + `drift.detected:true`, не «ок».

**M4 — Frozen-safe Windows.** `freeze_support()`, in-process вызов ядра, запись байтов в `sys.stdout.buffer` только `\n`, UTF-8 независимо от cp1251, console-subsystem, ноль баннеров; smoke A/B/C расширен `mcp --selftest`.

**M5 — Honesty surface.** `vacuity` + `drift` + `not_proven` + `limits` в каждом ответе; `verify_repeats` k-из-k; «shrink не сошёлся» → `inconclusive`; `doctor --scope mcp`; `docs/EXIT_CODES.md` без перенумерации кодов 0.1.4; CI-grep на запрет `PASS`/`ready":true`.

**M6 — Docs + discovery.** `docs/MCP.md` (beginner 5 минут / specialist протокол+политика+troubleshooting), обновлённый `PEERS.md` с честными пробелами, README snippet+badge, `server.json`, `glama.json`, `Dockerfile.mcp`, `docs/GLAMA.md`, `.gitignore`, CHANGELOG 0.1.5.

---

# BUILD_SPEC

## Файлы
```
src/dup_chronoforge/
  mcp_server.py            # транспорт+dispatch, тонкий, без логики DST
  mcp_tools.py             # 5 хендлеров поверх core API
  mcp_policy.py            # root-jail, allowlist, single-flight, budget, redaction
  result.py                # result@1 + exit-code map
  schemas/result@1.json
  schemas/tools@1.json     # golden дамп tools/list
scripts/mcp_server.py
scripts/mcp_stdio_smoke.py
docs/MCP.md docs/GLAMA.md docs/EXIT_CODES.md docs/PEERS.md docs/INSTALL.md(+mcp)
server.json glama.json Dockerfile.mcp
tests/test_mcp_protocol.py tests/test_mcp_policy.py tests/test_mcp_contract.py
tests/test_result_schema.py tests/test_env_lock.py tests/test_bundle_crossplatform.py
tests/test_exit_codes_compat.py tests/test_honesty_surface.py
.github/workflows/ci.yml   # matrix: ubuntu-latest + windows-latest
```

## Команды
```bash
python -m pip install -e ".[dev]"
python -m pytest -q
chronoforge doctor --scope all --json
chronoforge mcp --selftest
python scripts/mcp_stdio_smoke.py --cmd "chronoforge mcp"
python scripts/mcp_stdio_smoke.py --exe dist/chronoforge.exe   # после build_exe
python -m jsonschema -i sample_result.json src/dup_chronoforge/schemas/result@1.json
docker build -f Dockerfile.mcp -t dup-chronoforge-mcp .
```

## stdio smoke без Cursor
`scripts/mcp_stdio_smoke.py`: спавнит процесс, шлёт NDJSON, читает stdout построчно с таймаутом 20 s.
1. `initialize` → `protocolVersion=="2024-11-05"`, есть `tools`.
2. `notifications/initialized`.
3. `tools/list` → ровно 5 имён, все inputSchema с `additionalProperties:false`.
4. `tools/call chronoforge_capabilities` → `ready==false`.
5. `tools/call chronoforge_doctor` → JSON валиден по `result@1`.
6. `tools/call chronoforge_run` (мини-сценарий, steps=200, egress=off) → есть `seed`, `evidence.bundle`.
7. `tools/call chronoforge_verify_bundle` по этому bundle → `outcome!="error"`.
8. `ping` → `{}`; EOF → exit 0, детей нет.

Ассерты: **каждая** строка stdout парсится как JSON-RPC; ни одной строки не содержит `"PASS"` и `"ready": true`; весь шум только в stderr; ни одного абсолютного пути в результате.

Ручной вариант (bash):
```bash
printf '%s\n' \
 '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"smoke","version":"0"}}}' \
 '{"jsonrpc":"2.0","method":"notifications/initialized"}' \
 '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
 | chronoforge mcp > out.jsonl 2> err.log
python -c "import json,sys;[json.loads(l) for l in open('out.jsonl',encoding='utf-8')];print('stdout pure')"
```
PowerShell: `Get-Content lines.jsonl | .\dist\chronoforge.exe mcp > out.jsonl 2> err.log`.

## Тесты (ключевые ассерты)
| Тест | Ассерт |
|---|---|
| protocol | битый JSON → `-32700`; unknown method → `-32601`; `tools/call` до init → `-32002`; unknown tool → `-32602` |
| schema strict | лишнее поле в args → отказ, не игнор |
| policy jail | `../`, абсолютный чужой путь, симлинк наружу → `REFUSED_POLICY`, файловая система не тронута |
| policy egress | `egress:"live"` / попытка записи кассеты → `REFUSED_POLICY`, 0 сетевых вызовов |
| single-flight | второй параллельный call → `BUSY`, артефакты первого целы |
| budget | steps=1e6, budget_ms=200 → `inconclusive` + `BUDGET_EXCEEDED`, дети убиты |
| cancel | `notifications/cancelled` → job остановлен, ответа нет |
| honesty | во всех 5 ответах есть `ready:false`, `not_proven`, `limits`; `vacuous:true` запрещает `no_failure_observed` как «чисто» |
| shrink | `verify:false` → `unverified_shrink`; не сошёлся → `inconclusive` |
| env lock | два прогона одного seed → идентичный digest; `TZ`/`PYTHONHASHSEED` извне не меняют результат |
| cross-OS | digest bundle Win == Linux (CI matrix) |
| exit codes | все коды 0.1.4 сохранены; новые только в свободных слотах |
| frozen | `--exe` smoke проходит; нет повторного spawn; stdout без CRLF и без баннера |
| unicode | сценарий с кириллицей/emoji в имени → не падает на cp1251 |
| size | ответ >64 KiB → `truncated:true` + путь |
| redaction | секрет в env/кассете не появляется ни в результате, ни в бандле |

## CI
`ubuntu + windows` × `source + frozen`: pytest → `mcp --selftest` → stdio smoke → schema validate → grep-запрет `PASS`/`ready:true` в `src/` и `docs/`. Windows-джоб дополнительно гоняет smoke по zip-распаковке из пути с пробелом.

---

# LATER

- `chronoforge_explore` как tool (нужен budget/fan-out-контракт, иначе агент устроит ферму).
- `resources` (`chronoforge://bundle/<id>`), `prompts`, tool annotations (`readOnlyHint`), `structuredContent` по умолчанию, протокол 2025-06-18.
- Live egress в MCP: двойной opt-in (env + аргумент + allow_hosts + SSRF-проверка), отдельная волна с threat-model.
- Streamable HTTP / multi-root workspace / несколько jobs.
- Публикация в MCP registry и Glama-индексация (внешние, не гейты).
- Coverage-guided explore и pruning расписаний (пробел против VOPR / Antithesis+OpenThesis), распределённый seed-планировщик (Moonpool), DSL сценариев (Moirae), doctor auto-fix (Hairspring) — всё честно записано в `PEERS.md` как «нет», не как «скоро».
- Rust-ядро: остаётся skeleton, wiring — отдельная волна с бенчмарком и parity-тестами против Python; до тех пор в доках прямо «not wired».
- Телеметрия — только opt-in, по умолчанию выключена.
