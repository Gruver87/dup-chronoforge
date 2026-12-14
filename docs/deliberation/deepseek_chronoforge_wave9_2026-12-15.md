# DeepSeek wave9

Runner: deepseek-chat @ https://api.deepseek.com/v1

# DUP ChronoForge v0.1.8 → v0.1.9: `chronoforge_repro` MCP + strengthen

Ниже — строго по секциям. Всё fail-closed, `ready:false` по умолчанию, без PASS/soak. BlackBox — sibling, не merge.

---

## MISSED_AFTER_018

### HIGH

**H1. Нет MCP-пути для fix-loop.** Агент в Cursor после правки кода не может одной tool-call перепроверить, что фикс реально закрыл баг. Сейчас: `run` (запуск), `shrink_verify` (минимизация), `verify_bundle` (проверка артефакта) — но нет «repro того же кейса с тем же seed и сравнение trace_hash». Агент вынужден либо звать CLI через shell (вне MCP-контракта, не аудируется), либо гадать. Это ломает главный сценарий продукта: «AI сам себе QA».

**H2. `--emit-env` без MCP-эквивалента.** CLI умеет отдавать env-снимок, но MCP не отдаёт. Агент не может воспроизвести окружение между двумя вызовами (до/после фикса) — `same_trace_hash` без env-пина превращается в лотерею (разные PATH/локаль/часы → разный hash → ложный «фикс не сработал»).

**H3. Нет контракта `same_trace_hash`.** Нигде не зафиксировано: что именно хэшируется (trace events? exit code? stdout? env?), как считается (sha256 канонизированного JSONL?), что значит «same» при недетерминизме (retry N раз? majority?). Без этого `chronoforge_repro` будет возвращать `same_trace_hash: true/false` без семантики — агент не сможет доверять.

**H4. BlackBox bridge отсутствует даже в docs.** Sibling `dup-blackbox` пишет flight-recorder лог. ChronoForge не умеет: (a) приложить свой repro-bundle как BlackBox-артефакт, (b) прочитать BlackBox-запись как вход для repro. Агент, у которого оба MCP в Cursor, не имеет документированного способа связать «что я делал» (BlackBox) с «воспроизведи это» (ChronoForge). Риск: пользователь начнёт просить merge — надо заранее дать явный bridge-контракт на уровне файлов/URI, не tools.

### MED

**M1. Path traversal не описан для MCP.** CLI, вероятно, режет `..`, но MCP-слой (`run`, `verify_bundle`) — нет явного контракта. `chronoforge_repro` обязан наследовать reject `..`, absolute paths вне workspace, symlink-escape.

**M2. Нет `bundle_id` / адресации repro-кейса.** `verify_bundle` принимает bundle, но нет стабильного идентификатора «этот конкретный repro» (seed + case + env-hash). Агент не может сказать «перепроверь ровно тот кейс, что упал 3 шага назад».

**M3. Нет таймаута/бюджета на repro.** Fix-loop агента может зациклиться: правка → repro → fail → правка → repro. Нужен `max_wall_ms` и явный `budget_exceeded` в ответе, иначе Cursor-агент сожжёт токены/время.

**M4. `honesty` не покрывает repro-утверждения.** Если агент скажет «я перепроверил фикс», `honesty` tool должен уметь проверить: был ли реальный `chronoforge_repro` вызов с `same_trace_hash:true` в этой сессии? Сейчас — нет.

**M5. Нет различия «fix verified» vs «flake».** Один repro-прогон не отличает «фикс сработал» от «повезло». Нужен `repeat: N` (default 1, max 5) и агрегат `stable: true/false`.

### LOW

**L1. Нет `chronoforge_repro --dry-run`** (только план: какой bundle, какой seed, какой env-hash — без запуска). Полезно для агента, который хочет показать пользователю «что сейчас перепроверю».

**L2. Нет machine-readable `next_action`** в ответе (`retry_with_seed`, `shrink_first`, `env_drift`, `fix_confirmed`). Агент парсит строки — плохо.

**L3. `version` tool не отдаёт `mcp_schema_version`** — при добавлении `chronoforge_repro` старые клиенты не поймут, есть ли тул.

**L4. Нет примера «Cursor fix-loop» в README** — 5 строк кода, как агент вызывает `chronoforge_repro` после Edit. Без примера тул не будет использован.

**L5. BlackBox bridge не имеет версии формата** (`bridge_schema: "cf-bb/1"`), иначе рассинхрон siblings.

---

## MCP_REPRO_SPEC

### Имя и позиционирование

`chronoforge_repro` — **единственная** новая tool в 0.1.9. Отдельный tool, не флаг у `run`. Причина: агент должен уметь вызвать «перепроверь фикс» одной tool-call без пересборки параметров `run`.

### inputSchema (JSON Schema, draft 2020-12)

```json
{
  "name": "chronoforge_repro",
  "description": "Re-run a previously captured repro case (bundle or seed+case) and compare trace_hash against the recorded baseline. Fail-closed: returns ready:false unless same_trace_hash is explicitly true AND exit_code matches expectation. No live egress. Rejects '..' and paths outside workspace.",
  "inputSchema": {
    "type": "object",
    "additionalProperties": false,
    "required": ["source"],
    "properties": {
      "source": {
        "type": "object",
        "description": "Where the repro case comes from. Exactly one of bundle_path | case_id | blackbox_ref.",
        "additionalProperties": false,
        "properties": {
          "bundle_path": {
            "type": "string",
            "description": "Relative path inside workspace to a repro bundle dir/file. '..' and absolute paths rejected."
          },
          "case_id": {
            "type": "string",
            "pattern": "^[a-z0-9][a-z0-9._-]{2,63}$",
            "description": "Stable id of a case previously recorded by run/shrink_verify."
          },
          "blackbox_ref": {
            "type": "string",
            "description": "Opaque ref emitted by dup-blackbox (sibling MCP). Read-only bridge; ChronoForge does NOT call BlackBox tools. Format: 'bb://<session>/<event>'."
          }
        },
        "oneOf": [
          {"required": ["bundle_path"]},
          {"required": ["case_id"]},
          {"required": ["blackbox_ref"]}
        ]
      },
      "seed": {
        "type": "integer",
        "minimum": 0,
        "maximum": 4294967295,
        "description": "Override seed. If omitted, uses seed pinned in bundle/case. If provided and differs from pinned, response sets seed_overridden:true and ready:false."
      },
      "repeat": {
        "type": "integer",
        "minimum": 1,
        "maximum": 5,
        "default": 1,
        "description": "Number of consecutive runs to check stability. stable:true only if all repeats match baseline trace_hash and exit_code."
      },
      "max_wall_ms": {
        "type": "integer",
        "minimum": 100,
        "maximum": 600000,
        "default": 30000,
        "description": "Hard wall-clock budget for the whole repro call. Exceeding → budget_exceeded:true, ready:false."
      },
      "env": {
        "type": "object",
        "additionalProperties": false,
        "properties": {
          "mode": {"type": "string", "enum": ["pinned", "current"], "default": "pinned"},
          "emit": {"type": "boolean", "default": false, "description": "Include env snapshot in response (MCP equivalent of CLI --emit-env)."}
        }
      },
      "dry_run": {
        "type": "boolean",
        "default": false,
        "description": "Return plan only (bundle, seed, env_hash, expected trace_hash). No execution."
      }
    }
  }
}
```

**Границы (жёстко, fail-closed):**

- `bundle_path`: только относительный, внутри workspace root; reject `..`, ведущий `/`, `~`, Windows drive, symlink-escape (realpath must be under root). Иначе `error.code = "path_rejected"`, `ready:false`.
- `blackbox_ref`: **только чтение** файла/URI, который BlackBox положил в известную папку (`~/.dup/blackbox/` или workspace `.dup/blackbox/`). ChronoForge **не вызывает** BlackBox MCP tools. Если файла нет — `error.code = "blackbox_ref_unresolved"`, `ready:false`.
- **Нет live egress**: repro не делает сетевых вызовов; если кейс требует сети — `error.code = "egress_forbidden"`, `ready:false`. (Проверка: sandbox-флаг в раннере; при отсутствии — отказ.)
- `seed` override → `seed_overridden:true`, `ready:false` (нельзя «подкрутить» seed и объявить фикс).
- `repeat > 1` при `stable:false` → `ready:false` (flake не PASS).

### Ответ (JSON, стабильная форма)

```json
{
  "tool": "chronoforge_repro",
  "schema_version": "cf-repro/1",
  "ready": false,
  "same_trace_hash": false,
  "exit_code": 1,
  "expected_exit_code": 0,
  "stable": false,
  "repeats": 1,
  "seed": 12345,
  "seed_overridden": false,
  "case_id": "case-abc123",
  "bundle_path": ".dup/bundles/case-abc123",
  "blackbox_ref": null,
  "trace_hash": "sha256:…",
  "baseline_trace_hash": "sha256:…",
  "env_hash": "sha256:…",
  "env_mode": "pinned",
  "env_snapshot": null,
  "wall_ms": 842,
  "budget_exceeded": false,
  "dry_run": false,
  "next_action": "fix_not_confirmed",
  "error": null,
  "honesty": {
    "claims_verified": false,
    "reason": "same_trace_hash=false"
  }
}
```

**Семантика `ready`:** `true` **только если** одновременно:
1. `dry_run == false`
2. `error == null`
3. `budget_exceeded == false`
4. `seed_overridden == false`
5. `same_trace_hash == true`
6. `exit_code == expected_exit_code`
7. `stable == true` (при `repeat>1` — все повторы совпали; при `repeat==1` — `stable` = `same_trace_hash && exit_code==expected`)

Иначе — `ready:false`. Никаких «частично готово».

**`next_action` enum:** `fix_confirmed` | `fix_not_confirmed` | `env_drift` | `seed_mismatch` | `flake_detected` | `budget_exceeded` | `path_rejected` | `egress_forbidden` | `blackbox_ref_unresolved` | `bundle_invalid`.

**`trace_hash` контракт (фиксируем в docs):**
- Канонизация: JSONL событий трейса, отсортированных по `(ts, seq)`, поля с фиксированным порядком ключей, без абсолютных путей (заменяются на `<workspace>/…`), без таймстампов wall-clock (только монотонные `seq`).
- Хэш: `sha256` от канонизированного байтстрима.
- `env_hash`: `sha256` от отсортированного `KEY=VALUE` env-снимка, исключая `PWD`, `OLDPWD`, `SHLVL`, `_`, `RANDOM`, `SECONDS`.
- `same_trace_hash` = `trace_hash == baseline_trace_hash` (строгое равенство строк).

### Как агент использует после правки кода (Cursor fix-loop)

1. Агент получил падение: вызвал `run` → в ответе `case_id`, `bundle_path`, `baseline_trace_hash`, `expected_exit_code`.
2. Агент правит код (Edit/Write в Cursor).
3. Агент вызывает **одну** tool-call:
   ```json
   {"source": {"case_id": "case-abc123"}, "repeat": 2, "max_wall_ms": 60000}
   ```
4. Смотрит `ready` и `next_action`:
   - `ready:true, next_action:"fix_confirmed"` → фикс подтверждён, можно коммитить.
   - `ready:false, next_action:"fix_not_confirmed"` → править дальше.
   - `ready:false, next_action:"env_drift"` → вызвать `chronoforge_repro` с `env.mode:"current"` + `env.emit:true`, сравнить `env_hash`, попросить пользователя зафиксировать env.
   - `ready:false, next_action:"flake_detected"` → `repeat:5`, если снова нестабильно — `shrink_verify` перед фиксом.
5. Перед коммитом агент вызывает `honesty` — тот проверяет, что в сессии был `chronoforge_repro` с `ready:true` и `same_trace_hash:true` для этого `case_id`. Без этого `honesty` возвращает `claims_verified:false`.

### Связь с BlackBox (только docs/bridge, НЕ merge tools)

- **Не merge.** `chronoforge_repro` не вызывает `blackbox_*` tools. BlackBox не вызывает `chronoforge_*` tools.
- **Bridge на уровне файлов/URI.** BlackBox при записи события может эмитить `bb://<session>/<event>` и класть рядом `repro_hint.json` с полями `{case_id?, bundle_path?, seed?}`. ChronoForge читает **только** `repro_hint.json` по `blackbox_ref` (read-only, path-checked).
- **Обратный bridge.** `chronoforge_repro` при `ready:true` может (опционально, флаг `emit_blackbox_hint:true` в будущем 0.2.0) писать `.dup/blackbox/hints/<case_id>.json` — BlackBox читает как обычный файл. В 0.1.9 — только docs, без записи.
- **Документ:** `docs/bridge/blackbox.md` с версией `bridge_schema: "cf-bb/1"`, примером `repro_hint.json`, и явной фразой: «два MCP, два продукта, связь только через файлы в `.dup/`».

---

## MUST_WAVE9 (0.1.9)

Must (обязательно к релизу):

1. **`chronoforge_repro` MCP tool** — по спеке выше, с `ready:false` fail-closed, path-reject, `same_trace_hash`, `exit_code`, `repeat`, `max_wall_ms`, `dry_run`.
2. **`trace_hash` + `env_hash` контракт** — зафиксирован в `docs/contracts/trace_hash.md`, реализован в ядре, покрыт тестами (канонизация, исключения env, стабильность между запусками).
3. **`case_id` адресация** — `run` и `shrink_verify` возвращают `case_id` + `bundle_path` + `baseline_trace_hash`; `chronoforge_repro` принимает `case_id`.
4. **`honesty` расширен** — проверяет наличие `chronoforge_repro` с `ready:true` для заявленного `case_id` в текущей сессии; иначе `claims_verified:false`.
5. **`docs/bridge/blackbox.md`** — bridge-контракт `cf-bb/1`, `repro_hint.json`, явное «не merge tools». Плюс `blackbox_ref` в `inputSchema` (read-only, `blackbox_ref_unresolved` при отсутствии).
6. **Cursor fix-loop пример** — `docs/examples/cursor-fix-loop.md`: 5 шагов, JSON вызовов, разбор `next_action`.

Must-not (запреты релиза):
- Никакого merge tool lists с BlackBox.
- Никакого live egress в repro.
- Никакого `ready:true` при `seed_overridden` или `budget_exceeded`.

---

## BUILD_SPEC

**Структура (предложение):**

```
src/
  mcp/
    tools/
      repro.ts            # chronoforge_repro handler
      honesty.ts          # расширение: session ledger
    schemas/
      repro.input.json    # JSON Schema (source of truth)
      repro.output.json
  core/
    trace_hash.ts         # канонизация + sha256
    env_hash.ts           # env snapshot + hash + exclusions
    case_store.ts         # case_id ↔ bundle_path ↔ baseline
    path_guard.ts         # reject '..', abs, symlink-escape
    budget.ts             # max_wall_ms enforcement
  bridge/
    blackbox_ref.ts       # read-only resolve bb:// → repro_hint.json
docs/
  contracts/trace_hash.md
  bridge/blackbox.md
  examples/cursor-fix-loop.md
tests/
  repro.spec.ts           # ready:false матрица (7 условий)
  path_guard.spec.ts      # '..', abs, symlink
  trace_hash.spec.ts      # канонизация, env exclusions
  honesty.spec.ts         # claims_verified false без repro
  bridge.spec.ts          # blackbox_ref unresolved → ready:false
```

**Ключевые инварианты (тесты обязательны):**
- `ready === true` ⟺ все 7 условий из спеки. Табличный тест на 2^7 комбинаций (или pairwise).
- `path_guard`: `../etc/passwd`, `/etc/passwd`, `C:\…`, symlink → `path_rejected`, `ready:false`.
- `trace_hash` детерминирован между двумя прогонами одного кейса (fixture).
- `env_hash` не зависит от `PWD`, `SHLVL`, `_`, `RANDOM`.
- `budget_exceeded` при `max_wall_ms` < фактического времени → `ready:false`.
- `honesty` без `chronoforge_repro` в сессии → `claims_verified:false`.
- `blackbox_ref` без файла → `blackbox_ref_unresolved`, `ready:false`.
- `seed` override → `seed_overridden:true`, `ready:false`.

**Версионирование:** `schema_version: "cf-repro/1"` в ответе; `version` tool отдаёт `mcp_schema_version: "1.9"` и список tools с версиями схем.

**Fail-closed по умолчанию:** любой необработанный exception в handler → `{ready:false, error:{code:"internal", message:…}, same_trace_hash:false, exit_code:null}`. Никогда не `ready:true` по умолчанию.

---

## LATER

- **0.2.0:** `emit_blackbox_hint:true` — запись `.dup/blackbox/hints/<case_id>.json` (обратный bridge, всё ещё файлы, не tools).
- **0.2.0:** `chronoforge_repro` с `compare_to: "previous_run"` — сравнение с последним прогоном в сессии, не только с baseline.
- **0.2.x:** `chronoforge_repro --matrix` — прогон по нескольким `case_id` одним вызовом (batch fix-loop), с агрегатным `ready`.
- **0.2.x:** `honesty` ledger персистентный (`.dup/sessions/<id>.jsonl`), чтобы проверять claims между перезапусками Cursor.
- **0.3.0:** `bridge_schema: "cf-bb/2"` — BlackBox эмитит `repro_hint.json` автоматически при записи события с `case_id`.
- **0.3.x:** sandbox-профиль для repro (seccomp/namespaces) с явным `egress_forbidden` на уровне ядра, не только флага.
- **LATER (не сейчас):** UI-панель в Cursor extension; интеграция с CI (repro в PR-check); мульти-workspace path_guard.

---

**Итог:** 0.1.9 = `chronoforge_repro` (fail-closed, `ready:false`, `same_trace_hash`, `exit_code`, path-reject, budget) + `trace_hash`/`env_hash` контракт + `case_id` + `honesty` ledger + `docs/bridge/blackbox.md` (read-only, не merge) + Cursor fix-loop пример. BlackBox остаётся sibling: связь только через файлы в `.dup/`, версия bridge `cf-bb/1`.
