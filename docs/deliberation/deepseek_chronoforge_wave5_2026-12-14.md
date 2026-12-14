# DeepSeek wave5

Runner: deepseek-chat @ https://api.deepseek.com/v1

## MISSED_AFTER_014

**HIGH**
- **MCP отсутствует полностью** — нет `mcp_server.py`, нет `server.json`, нет Glama-записи. Cursor/Claude Desktop не могут вызвать `run`, `shrink --verify`, `verify-bundle` напрямую. Это главный разрыв с DUP-семейством (agent-roomba/faultline/proofpack уже имеют MCP).
- **Rust skeleton не подключён** — висит мёртвым грузом в дереве, вводит в заблуждение (`cargo build` не участвует в CI, не упомянут в INSTALL). Либо wire, либо явно пометить `experimental/not-wired` в README и `docs/GAPS.md`.
- **Нет `docs/GAPS.md` / `PEERS.md` gap-таблицы** — PEERS.md есть, но без явного «что у Hairspring/VOPR/Antithesis есть, а у нас нет» (MCP, doctor-отчёт в JSON, replay-артефакт). Пользователь просил peers/gaps — сейчас только peers.

**MED**
- **`doctor` не отдаёт машиночитаемый отчёт** — для MCP-обёртки нужен `doctor --json` (сейчас, судя по описанию, человекочитаемый). Без него MCP-tool `doctor` будет парсить текст.
- **`shrink --verify` не имеет стабильного JSON-контракта** — MCP-tool должен вернуть структурированный результат (shrink-план + verify-статус + vacuity/drift флаги). Нужен `--json`.
- **`verify-bundle` не описан как отдельная подкоманда** — в списке ядра есть `bundle`, но `verify-bundle` как контракт (exit code + JSON) не зафиксирован. MCP-tool без него не сделать честно.
- **Нет `chronoforge mcp` CLI-entry** — только `scripts/mcp_server.py` неудобно для Windows-пользователей (нужен python в PATH). Нужен единый entry.
- **Cursor snippet отсутствует в README** — beginner не знает, куда вставлять `mcpServers`.
- **Нет stdio smoke-теста** — MCP без автотеста «initialize → tools/list → tools/call» ломается молча.

**LOW**
- **Glama badges не добавлены** — в agent-roomba есть, у нас нет.
- **`docs/GLAMA.md` отсутствует** — listing notes (как в proofpack) негде вести.
- **`server.json` schema-версия не зафиксирована** — нужен явный `$schema` MCP registry.
- **Нет `ready:false` / `never PASS` в MCP-ответах** — легко случайно вернуть «ok:true» и нарушить инвариант DUP.
- **Windows `.bat` не умеет запускать MCP** — `install.bat` ставит exe/zip, но не проверяет `chronoforge mcp --selftest`.
- **Нет `--allow-egress` явного запрета в MCP** — hybrid egress+SSRF есть в ядре, но MCP-граница не описана (MCP НЕ должен включать live egress без явного allow-флага в inputSchema).
- **Нет `docs/MCP.md`** — beginner-инструкция «Cursor → Settings → MCP → добавить» отсутствует.

## MCP_SPEC

### Протокол
- **stdio JSON-RPC 2.0**, `protocolVersion: "2024-11-05"` (как в agent-roomba).
- Методы: `initialize`, `tools/list`, `tools/call`, `ping`. Никаких `resources/*`, `prompts/*` в 0.1.5 (LATER).
- Транспорт: stdin/stdout, UTF-8, построчный JSON (NDJSON). Логи — только в stderr.
- Все ответы `tools/call` содержат `content: [{type:"text", text: <JSON-string>}]` и **обязательное поле `ready: false`** в JSON-payload. Никогда `PASS`.

### Tool names (ровно три, snake_case, префикс `chronoforge_`)
1. `chronoforge_run`
2. `chronoforge_shrink_verify`
3. `chronoforge_verify_bundle`

Плюс один вспомогательный (read-only, без побочных эффектов):
4. `chronoforge_doctor`

### inputSchema (JSON Schema draft-07, `additionalProperties: false`)

**`chronoforge_run`**
```json
{
  "type": "object",
  "additionalProperties": false,
  "required": ["cassette"],
  "properties": {
    "cassette": {"type": "string", "description": "path to cassette file (relative to cwd)"},
    "seed": {"type": "string", "description": "seed hex; optional, default from cassette"},
    "max_steps": {"type": "integer", "minimum": 1, "maximum": 1000000},
    "allow_egress": {"type": "boolean", "default": false,
      "description": "MUST be false unless user explicitly opts in; live egress disabled by default"},
    "timeout_ms": {"type": "integer", "minimum": 100, "maximum": 600000, "default": 30000}
  }
}
```
Возврат (JSON в text):
```json
{
  "ready": false,
  "tool": "chronoforge_run",
  "ok": true,
  "exit_code": 0,
  "seed": "…",
  "steps": 1234,
  "vacuity": {"vacuous": false, "reasons": []},
  "drift": {"drifted": false, "delta": 0},
  "egress_used": false,
  "artifact_dir": ".chronoforge/runs/<id>",
  "note": "DST run; ready=false; never PASS"
}
```

**`chronoforge_shrink_verify`**
```json
{
  "type": "object",
  "additionalProperties": false,
  "required": ["cassette"],
  "properties": {
    "cassette": {"type": "string"},
    "seed": {"type": "string"},
    "verify": {"type": "boolean", "default": true,
      "description": "re-run shrunk cassette to confirm failure reproduces"},
    "max_iters": {"type": "integer", "minimum": 1, "maximum": 10000, "default": 500}
  }
}
```
Возврат:
```json
{
  "ready": false,
  "tool": "chronoforge_shrink_verify",
  "ok": true,
  "exit_code": 0,
  "original_steps": 1234,
  "shrunk_steps": 42,
  "verified": true,
  "vacuity": {"vacuous": false, "reasons": []},
  "drift": {"drifted": false, "delta": 0},
  "shrunk_cassette_path": ".chronoforge/shrink/<id>.cassette",
  "note": "shrink+verify; ready=false; never PASS"
}
```

**`chronoforge_verify_bundle`**
```json
{
  "type": "object",
  "additionalProperties": false,
  "required": ["bundle"],
  "properties": {
    "bundle": {"type": "string", "description": "path to bundle dir or .zip"},
    "strict": {"type": "boolean", "default": true}
  }
}
```
Возврат:
```json
{
  "ready": false,
  "tool": "chronoforge_verify_bundle",
  "ok": true,
  "exit_code": 0,
  "bundle": "…",
  "checks": [
    {"name": "manifest", "ok": true},
    {"name": "cassette_hash", "ok": true},
    {"name": "seed_tree", "ok": true},
    {"name": "vacuity", "ok": true},
    {"name": "drift", "ok": true}
  ],
  "note": "bundle verify; ready=false; never PASS"
}
```

**`chronoforge_doctor`**
```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "json": {"type": "boolean", "default": true}
  }
}
```
Возврат: `{ready:false, tool:"chronoforge_doctor", checks:[…], ok:bool, note:"…"}`.

### Ошибки
- Неизвестный tool → JSON-RPC error `-32601`.
- Невалидный input → `-32602` + `data: {ready:false, errors:[…]}`.
- Внутренняя ошибка → `-32603` + `data: {ready:false, message, exit_code}`.
- **Никогда** не возвращать `isError:false` с `ok:true` при ненулевом exit_code ядра.

### CLI entry
- **`chronoforge mcp`** — основной entry (Rust/Go/что угодно ядро; если ядро Python — тот же бинарь). Запускает stdio-сервер.
- **`chronoforge mcp --selftest`** — прогоняет initialize→tools/list→tools/call(doctor) и выходит 0/1. Используется в CI и в `install.bat`.
- **`scripts/mcp_server.py`** — тонкая обёртка (subprocess → `chronoforge mcp`), для пользователей без установленного бинаря; в README указать оба пути.
- **`package.json` script `"mcp": "chronoforge mcp"`** (если есть npm-обвязка) — как в agent-roomba.

### server.json (MCP registry schema)
```json
{
  "$schema": "https://raw.githubusercontent.com/modelcontextprotocol/registry/main/schema/server.json",
  "name": "dup-chronoforge",
  "version": "0.1.5",
  "description": "DST + MCP for DUP ChronoForge: run, shrink --verify, verify-bundle. ready=false; never PASS.",
  "homepage": "https://github.com/Gruver87/dup-chronoforge",
  "repository": {"type": "git", "url": "https://github.com/Gruver87/dup-chronoforge"},
  "license": "MIT",
  "transport": {"type": "stdio"},
  "command": "chronoforge",
  "args": ["mcp"],
  "tools": [
    "chronoforge_run",
    "chronoforge_shrink_verify",
    "chronoforge_verify_bundle",
    "chronoforge_doctor"
  ],
  "ready": false,
  "never_pass": true
}
```

### Glama
- **README badges**: `Glama MCP` (badge), `MCP 2024-11-05`, `ready=false`.
- **`docs/GLAMA.md`** — listing notes: что сервер делает, что НЕ делает (live egress без allow, delete, PASS), как проверить `--selftest`, ссылка на `docs/MCP.md`.
- **`docs/MCP.md`** — beginner: Cursor → Settings → MCP → Add server; specialist: JSON-RPC примеры, exit codes, границы.

### Cursor `mcpServers` snippet (README + docs/MCP.md)
```json
{
  "mcpServers": {
    "chronoforge": {
      "command": "chronoforge",
      "args": ["mcp"],
      "env": {"CHRONOFORGE_READY": "false"}
    }
  }
}
```
Windows-вариант: `"command": "chronoforge.exe"`, либо `"command": "python", "args": ["scripts/mcp_server.py"]`.

### Границы (MCP НЕ делает)
- **НЕ** включает live egress без `allow_egress:true` в inputSchema (по умолчанию false; hybrid egress+SSRF остаётся в ядре, MCP только пробрасывает флаг).
- **НЕ** удаляет файлы/кассеты/бандлы (никаких `delete`, `rm`, `clean` tools).
- **НЕ** возвращает `PASS` / `ok:true` при `ready:false` — инвариант DUP.
- **НЕ** запускает `init --force` через MCP (только CLI).
- **НЕ** ходит в сеть за Glama/registry во время `tools/call`.
- **НЕ** принимает абсолютные пути вне cwd без явного `allow_abs_path` (LATER; в 0.1.5 — только относительные, иначе `-32602`).

## MUST_WAVE5

Одна сборка **0.1.5**, must-минимум:

1. **MCP обязателен**: `mcp_server.py` (stdio JSON-RPC 2024-11-05), `chronoforge mcp` + `--selftest`, 4 tool'а (`run`, `shrink_verify`, `verify_bundle`, `doctor`), `ready:false` во всех ответах, `server.json`, `docs/MCP.md`, `docs/GLAMA.md`, Glama badges в README, Cursor snippet.
2. **`doctor --json`** — машиночитаемый отчёт (нужен MCP-tool'у и CI).
3. **`shrink --verify --json`** — стабильный JSON-контракт (shrunk_steps, verified, vacuity, drift).
4. **`verify-bundle --json`** — отдельная подкоманда с exit code + JSON (checks[]).
5. **`docs/GAPS.md` + обновлённый `PEERS.md`** — таблица «Hairspring/VOPR/Antithesis/faultline/Moonpool/Moirae vs мы»: MCP, doctor-JSON, replay, shrink-verify. Явно: Rust skeleton = `not wired` (или wire, если успеваем).
6. **`install.bat` + `build_exe/smoke/zip`** — не ломать; добавить `chronoforge mcp --selftest` в smoke; zip содержит `server.json`, `docs/MCP.md`, `docs/GLAMA.md`.

## BUILD_SPEC

### Файлы (новые/изменённые)
```
mcp_server.py                      # NEW: stdio JSON-RPC 2024-11-05, 4 tools
server.json                        # NEW: MCP registry schema
docs/MCP.md                        # NEW: beginner + specialist
docs/GLAMA.md                      # NEW: listing notes
docs/GAPS.md                       # NEW: peers/gaps таблица
PEERS.md                           # EDIT: добавить gap-колонку
README.md                          # EDIT: Glama badges, mcpServers snippet, mcp entry
src/cli/mcp.rs (или .py)           # NEW: `chronoforge mcp` + `--selftest`
src/cli/doctor.rs                  # EDIT: --json
src/cli/shrink.rs                  # EDIT: --verify --json
src/cli/verify_bundle.rs           # NEW/EDIT: --json
tests/mcp_stdio_smoke.py           # NEW: initialize→tools/list→tools/call
tests/mcp_contract_test.py         # NEW: ready:false, never PASS, schema
install.bat                        # EDIT: mcp --selftest в smoke
build_exe/smoke                    # EDIT: mcp --selftest
build_exe/zip                      # EDIT: включить server.json, docs/MCP.md, docs/GLAMA.md
```

### Команды
```bash
# сборка
cargo build --release            # или python -m build, зависит от ядра
# smoke MCP без Cursor
chronoforge mcp --selftest
python tests/mcp_stdio_smoke.py
# контракт
python tests/mcp_contract_test.py
# Windows
install.bat
build_exe\smoke.bat
build_exe\zip.bat
```

### stdio smoke без Cursor (`tests/mcp_stdio_smoke.py`)
Псевдо-логика:
1. `Popen(["chronoforge","mcp"], stdin=PIPE, stdout=PIPE, stderr=PIPE)`.
2. Отправить `{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","clientInfo":{"name":"smoke","version":"0"}}}`.
3. Прочитать ответ, проверить `result.protocolVersion == "2024-11-05"`.
4. Отправить `tools/list` → проверить 4 имени.
5. Отправить `tools/call` `chronoforge_doctor` → распарсить `content[0].text` как JSON → `ready == false`.
6. Отправить `tools/call` `chronoforge_run` с фикстурой-кассетой → `ready == false`, `ok` bool, `exit_code` int.
7. Закрыть stdin, дождаться exit 0.

### Контракт-тест (`tests/mcp_contract_test.py`)
- Ни один ответ не содержит `"PASS"` и `"ok": true` при `ready: true`.
- Все `tools/call` payload'ы имеют `ready: false`.
- `allow_egress` по умолчанию false; при `true` — явный флаг в ответе `egress_used`.
- Неизвестный tool → `-32601`.
- Невалидный input → `-32602` + `data.ready == false`.
- Абсолютный путь вне cwd → `-32602`.

### CI
- `mcp_stdio_smoke.py` и `mcp_contract_test.py` — обязательные шаги.
- `chronoforge mcp --selftest` — в `build_exe/smoke` и `install.bat`.
- Windows job: `install.bat` → `chronoforge mcp --selftest` → exit 0.

## LATER

- MCP `resources/*` (кассеты как ресурсы) и `prompts/*` (шаблоны shrink/verify).
- `chronoforge mcp --http` (SSE/streamable HTTP) — только после stdio-стабилизации.
- `allow_abs_path` в inputSchema с явным предупреждением.
- Rust skeleton: либо wire в 0.2.0, либо удалить; в 0.1.5 — только пометка `not wired` в GAPS.
- Replay-артефакт (`chronoforge replay <run-id>`) — как у Antithesis/OpenThesis, отдельная волна.
- Glama auto-sync (webhook/CI) — после ручной записи.
- MCP-tool `chronoforge_explore` (explore уже есть в ядре, но не в must 0.1.5).
- Moirae/Moonpool-подобные метрики покрытия — отдельный отчёт, не в MCP.
