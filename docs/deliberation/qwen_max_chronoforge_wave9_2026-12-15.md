# Qwen Max wave9

Runner: qwen4-max @ https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1

# DUP ChronoForge 0.1.9 — repro-MCP + BlackBox sibling

Позиция: я — DST/MCP-архитектор. Ниже — спека и must-волна. DeepSeek/Qwen Max — **peer-слоты**, их ответы не имитирую; в BUILD_SPEC даны задания и ожидаемые слепые зоны. Всё fail-closed: `ready:false` — константа 0.1.9, не флаг.

---

## MISSED_AFTER_018

### На пальцах (beginner)
Агент правил код → хочет одним вызовом проверить «баг ещё воспроизводится?». Инструмент берёт **записанный баг-бандл**, прогоняет его на **текущем коде** с тем же seed, сравнивает отпечаток трассы. Главная ловушка: **совпало = баг жив = фикс НЕ сработал**. Не совпало ≠ «починено»: могло просто окружение уплыть.

### HIGH

| # | Дыра | Почему больно | Куда |
|---|---|---|---|
| H1 | Инверсия семантики `same_trace_hash` | Агент/док трактуют `true` как «ок». `true` = REPRODUCED = фикс не работает | MCP_REPRO_SPEC.verdict |
| H2 | Нет дискриминатора «фикс vs дрейф» | `hash!=recorded` при другом TZ/locale/версии python = ложное «починено» | double-replay + env fingerprint |
| H3 | Нет determinism-probe | Нестабильный харнесс даёт «NOT_REPRODUCED» с 1-го раза; агент празднует шум | mode=`replay_twice`, FLAKY |
| H4 | stdout-загрязнение MCP stdio | CLI `repro/--emit-env` печатает в stdout; переиспользование в tool ломает JSON-RPC framing; `argparse`/`sys.exit` убивает сервер | M4 |
| H5 | «Нет live egress» как обещание, а не как enforcement | Replay произвольной команды ≠ герметичность. Заявлять hermetic без sandbox — dishonesty | policy=deny + detector + `hermetic:false`, runner whitelist |
| H6 | Bundle = недоверенные данные с командами | Prompt-injection через бандл: «выполни это», подмена entrypoint, zip-slip, `..`, symlink-escape | guard-библиотека, dir-only bundles |
| H7 | Tamper-loop агента | Агент правит тест/бандл/ожидаемый exit_code вместо кода → «зелено» | bundle_hash pin + ledger + immutable-check |
| H8 | Retry-until-green | Повтор того же вызова до удачного исхода = отмывание флака | idempotency cache, `cached:true`, FLAKY при расхождении |
| H9 | BlackBox merge-соблазн | Общий процесс/список тулов → циклы записи, размытая ответственность, «кто это записал» | два MCP, one-way file bridge |
| H10 | LLM-спаны BlackBox объявлены replayable | Ответ модели не детерминирован seed’ом; «repro агента» — ложь | span-kind classification, `replayable:false` |
| H11 | Normalizer/algo version drift | Пересчёт хэша новой нормализацией поверх старого бандла → тихая ложная дивергенция | `NORMALIZER_MISMATCH` → BLOCKED |

### MED

| # | Дыра | Фикс |
|---|---|---|
| M1 | Имя `chronoforge_repro` vs старые `run/verify_bundle` (без префикса) | canonical prefix для новых, alias `repro` (deprecated), `tools/list_changed` |
| M2 | Cursor: только stdio, лимит описаний/тулов, игнор `structuredContent` | компактное описание ≤ ~600 симв., дубль JSON в text-block |
| M3 | Таймаут клиента (~60s) vs долгий replay | `timeout_s` cap 600, default 120, verdict TIMEOUT ≠ NOT_REPRODUCED |
| M4 | Orphan-процессы (pytest-xdist, воркеры) после отмены | kill process group, `notifications/cancelled`, cleanup |
| M5 | Параллельные вызовы на один workspace | single-flight lock `.chronoforge/lock`, verdict BUSY |
| M6 | seed как JSON number | uint64 > 2^53 теряет точность в JS → **seed:string** |
| M7 | Legacy-бандлы 0.1.8 без `expected_exit_code`/`norm_version` | `BUNDLE_LEGACY` → INCONCLUSIVE, не «сравним как-нибудь» |
| M8 | Артефакты пишутся внутрь бандла | runs только в `.chronoforge/runs/<run_id>/`, бандл read-only |
| M9 | Секреты/PII из BlackBox попадают в бандл | redaction-проход до import, `redacted:true` обязательен |
| M10 | `honesty` не знает словарь repro | добавить NOT_REPRODUCED≠FIXED, запрет «PASS/verified» |
| M11 | Три-состояние полей | `same_trace_hash: bool|null`, `exit_code: int|null` (+`signal`) |
| M12 | Нет tree fingerprint | tool сам считает git commit + dirty-diff hash, не доверяет агенту |

### LOW
L1 `--emit-env` путь в ответе относительный, не абсолютный (утечка.home). L2 CRLF/NFC в трассах. L3 Windows case-insensitive обход `..`. L4 `doctor` не проверяет наличие двух серверов в Cursor config. L5 CHANGELOG без schema-версий. L6 нет `outputSchema` → агент парсит прозу. L7 run_id не в логах stderr → нечем коррелировать. L8 нет лимита байт ответа → раздувание контекста Cursor.

### Peer-слоты (gaps, не ответы)
- **DeepSeek**: силён в коде/схеме; ожидаемая слепая зона — H1/H2 (инверсия и дрейф), M6 (uint64), H5 (заявленная герметичность). Задание: «дай truth-table verdict и контрпример, где NOT_REPRODUCED ложен».
- **Qwen Max**: силён в длинных спеках/доксах; ожидаемая слепая зона — H4 (stdio purity), H9/H10 (merge-соблазн, LLM-спаны), M2 (Cursor-лимиты). Задание: «опиши bridge без единого cross-tool вызова и объясни, почему LLM-спан не replayable».
- Расхождения peer’ов **не голосуются**: любой спор закрывается тестом из BUILD_SPEC.test-matrix. Нет теста — нет мержа.

---

## MCP_REPRO_SPEC

### inputSchema (canonical `chronoforge_repro`)

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": ["bundle"],
  "properties": {
    "bundle":       {"type":"string","minLength":1,"maxLength":512,
                     "description":"Relative path to repro bundle DIR inside workspace. No '..', no absolute, no symlink escape."},
    "workspace":    {"type":"string","default":".","maxLength":512},
    "seed":         {"type":"string","pattern":"^(0|[1-9][0-9]{0,19})$",
                     "description":"uint64 as STRING (JS precision). Default: seed recorded in bundle."},
    "mode":         {"enum":["replay_twice","replay_once","baseline_only"],"default":"replay_twice"},
    "env_profile":  {"enum":["bundle","host_pinned"],"default":"bundle"},
    "compare":      {"enum":["trace_hash","exit_code_only"],"default":"trace_hash"},
    "timeout_s":    {"type":"integer","minimum":1,"maximum":600,"default":120},
    "max_output_bytes":{"type":"integer","minimum":1024,"maximum":262144,"default":65536},
    "idempotency_key":{"type":"string","maxLength":128},
    "allow_dirty_tree":{"type":"boolean","default":true}
  }
}
```

**Намеренно отсутствует:** `blackbox_*`, `command`, `env` (произвольный), `network`, `shell`, `write_bundle`, `force`. Никаких параметров, позволяющих агенту задать команду или ослабить guard.

Описание тула (для Cursor, короткое):
> Re-run a recorded ChronoForge repro bundle against the CURRENT working tree with the same seed. Use after editing code. `same_trace_hash:true` = bug STILL reproduces (fix failed). `false` = candidate only, never "fixed". Fail-closed: `ready:false`. No network. Bundle is read-only.

### Response (structuredContent + дубль compact-JSON в text)

```json
{
  "schema": "chronoforge.repro.result/v1",
  "tool_version": "0.1.9",
  "run_id": "01J...",
  "ready": false,
  "verdict": "REPRODUCED",
  "same_trace_hash": true,
  "exit_code": 1,
  "expected_exit_code": 1,
  "signal": null,
  "trace_hash": {
    "algo": "sha256", "normalizer": "norm/v1",
    "recorded": "sha256:aa…", "replay_a": "sha256:aa…", "replay_b": "sha256:aa…"
  },
  "determinism": {"probe": "two_replays_same_tree", "stable": true},
  "env": {
    "fingerprint": "sha256:bb…", "matches_bundle": true,
    "diff": [], "emit_env_path": ".chronoforge/runs/01J…/env.json"
  },
  "tree": {"git_commit": "…", "dirty": true, "tree_hash": "sha256:cc…", "changed_vs_recorded": true},
  "bundle": {"path": "bundles/bug-142", "bundle_hash": "sha256:dd…",
             "schema": "chronoforge.bundle/v2", "immutable_check": "ok"},
  "egress": {"policy": "deny", "enforcement": "python_socket_guard",
             "hermetic": false, "attempted": false, "blocked_count": 0},
  "timing": {"wall_ms": 8421, "timeout": false},
  "cached": false,
  "artifacts": [
    {"kind":"trace","path":".chronoforge/runs/01J…/trace_a.jsonl"},
    {"kind":"trace","path":".chronoforge/runs/01J…/trace_b.jsonl"},
    {"kind":"stderr","path":".chronoforge/runs/01J…/stderr_a.log"}
  ],
  "agent_next": "Bug still reproduces. Keep fixing source. Do NOT edit bundle or tests.",
  "claims": {"fixed": false, "certified": false, "human_review_required": true},
  "blackbox": {"bridge": "absent", "recording_ref": null, "merged_tools": false},
  "errors": []
}
```

### Truth-table (fail-closed; порядок проверки сверху вниз)

| Условие | verdict | same_trace_hash | isError |
|---|---|---|---|
| path/`..`/symlink/runner/egress/schema/normalizer нарушение | `BLOCKED` | `null` | true |
| crash / timeout / lock | `ERROR` / `TIMEOUT` / `BUSY` | `null` | true |
| bundle tampered vs ledger | `BLOCKED:BUNDLE_TAMPERED` | `null` | true |
| `env.matches_bundle=false` | `ENV_DIVERGED` | `null` | false |
| `replay_a != replay_b` | `FLAKY` | `null` | false |
| tree не менялся, а hash отличается от recorded | `INCONCLUSIVE` | `false` | false |
| hash совпал (и exit_code совпал) | `REPRODUCED` | `true` | false |
| hash differs, stable, env ok, tree changed | `NOT_REPRODUCED` | `false` | false |

`NOT_REPRODUCED` — **кандидат**, не сертификат. `ready:false` всегда. Слова PASS/verified/fixed запрещены в выводе тула.

### Границы (жёстко)
- **Path**: reject `..` в любом сегменте после normpath; absolute; `~`; UNC/drive; NUL; percent-encoding; symlink, чей realpath вне workspace; workspace вне `CHRONOFORGE_ROOT`. Bundle — **только каталог**, архивы в 0.1.9 не принимаем (zip-slip surface = 0).
- **Egress**: `policy=deny`. Runner whitelist 0.1.9 = `python -m` / `pytest` с socket-guard (запрет connect/create_connection + DNS). Прочие runner’ы → `BLOCKED:RUNNER_UNSUPPORTED`. Детект попытки → `BLOCKED:EGRESS_ATTEMPT`, не «мокнули тихо». `hermetic:false` — честно, OS-sandbox нет.
- **Env**: TZ=UTC, LC_ALL=C, PYTHONHASHSEED=seed, SOURCE_DATE_EPOCH из бандла, OMP_NUM_THREADS=1, scrub `*_PROXY`, `*_TOKEN`, `AWS_*`. Никаких секретов хоста в replay.
- **Normalizer**: strip wall_ts/pid/tid, `<TMP>`/`<WS>` плейсхолдеры, sorted keys, LF, NFC, fixed float repr, logical-seq ordering. `bundle.norm_version != tool.norm_version` → BLOCKED.
- **Budget**: timeout kill process-group; output cap; single-flight lock; cache key = `sha256(bundle_hash|tree_hash|seed|env_fp|norm_ver|mode|tool_ver)`.

### Agent fix-loop (Cursor)
1. Правка **исходника** (не теста, не бандла).
2. `chronoforge_repro{bundle:"bundles/bug-142"}`.
3. `REPRODUCED` → фикс не сработал, идти дальше (бюджет ≤5 итераций, потом эскалация человеку).
4. `NOT_REPRODUCED` → **не заявлять фикс**: далее `run` (полный набор) + `shrink_verify`, затем human review.
5. `FLAKY` → стоп, чинить детерминизм; правки кода бессмысленны.
6. `ENV_DIVERGED` → `--emit-env`, пинить окружение, код не трогать.
7. `BLOCKED/ERROR` → сообщить человеку, не обходить guard.

`.cursor/rules/chronoforge.mdc` (фрагмент):
> After any source edit, call `chronoforge_repro`. `same_trace_hash:true` means the bug is still there. Never edit files under `bundles/`. Never claim "fixed" from `NOT_REPRODUCED` alone. `ready:false` is expected; do not ask to flip it. dup-blackbox is a separate MCP server — never expect its tools inside ChronoForge.

### BlackBox — только docs/bridge, НЕ merge
- Два сервера в Cursor config, два процесса, два tool-list. ChronoForge **не** MCP-клиент, BlackBox **не** вызывает chronoforge-тулы.
- Bridge = **one-way file handoff**, выключен по умолчанию, включается явным `CHRONOFORGE_BLACKBOX_DIR`.
- Направление: BlackBox `recording.jsonl` → CLI `chronoforge import-blackbox --in … --out bundles/…` (CLI, не MCP-тул) → обычный бандл. Обратно: ChronoForge отдаёт `bundle_hash`/`run_id`, BlackBox сам прикрепляет их к своей записи.
- Классификация спанов: `subprocess|fs|http_recorded` → replayable-кандидат; `llm|tool_call_agent|human` → `replayable:false`, в бандл не идут. Redaction обязателен.
- Нет каталога → `blackbox.bridge:"absent"`, это **не** ошибка. Contract-тест: пересечение tool-lists = ∅; ни одного cross-process вызова.

---

## MUST_WAVE9 (0.1.9)

| ID | Must | Acceptance (бинарно) |
|---|---|---|
| **M1** | **`chronoforge_repro` MCP tool** | schema выше; truth-table реализован полностью; `ready:false` во всех ответах; golden-тест на каждый verdict |
| M2 | Determinism + env-дискриминатор | `replay_twice` default; расхождение a/b → FLAKY; env fingerprint diff → ENV_DIVERGED; тест «фикс-имитация через TZ» даёт ENV_DIVERGED, не NOT_REPRODUCED |
| M3 | Общий guard (path/egress/runner), **retrofit `run`/`shrink_verify`/`verify_bundle`** | один модуль; `..`/symlink/absolute тесты красные→зелёные на всех тулах; egress-attempt → BLOCKED |
| M4 | Protocol hygiene | stdout только JSON-RPC; логи в stderr; нет `sys.exit`/`argparse` в tool-пути; subprocess stdout захвачен; `outputSchema` + text-дубль; alias `repro` deprecated; `tools/list_changed`; framing-smoke тест |
| M5 | Bundle integrity + ledger + cache | bundle read-only, hash pin, tamper → BLOCKED; `.chronoforge/ledger.jsonl` append-only; повтор идентичных входов → `cached:true`; legacy v1 → INCONCLUSIVE |
| M6 | honesty/doctor/version | honesty содержит словарь repro и запрет PASS/fixed; doctor проверяет 2 сервера, bridge-status, python/git; version отдаёт schema-версии + hash tool-list |
| M7 | BlackBox bridge v1 (docs + CLI import) | `docs/bridge-blackbox-v1.md` + `import-blackbox`; off-by-default; LLM-спаны `replayable:false`; contract-тест «нет merge, нет cross-call» |

Не делаем в 0.1.9: async jobs, архивы/подписи бандлов, OS-sandbox, multi-seed sweep, любые `ready:true`, любые BlackBox-тулы внутри ChronoForge.

---

## BUILD_SPEC

### Дерево
```
src/chronoforge/
  guards/paths.py        # resolve_contained(), reject_traversal(), reject_symlink_escape()
  guards/egress.py       # socket_guard(), egress_report()
  guards/runner.py       # RUNNER_WHITELIST, build_argv()
  core/envfp.py          # fingerprint(), pin_env(), emit_env()
  core/normalize.py      # norm/v1, NORM_VERSION
  core/tracehash.py      # canonical_jsonl(), sha256_stream()
  core/verdict.py        # truth_table() -> Verdict  (единственное место логики)
  core/tree.py           # git_commit(), dirty_diff_hash()
  core/bundle.py         # load_v2(), hash_pin(), legacy_detect()
  core/ledger.py         # append(), cache_key(), single_flight_lock()
  mcp/server.py          # stdio only; stdout=JSON-RPC
  mcp/tools/repro.py     # тонкая обёртка: validate -> core -> render
  cli/import_blackbox.py # one-way, redaction, span classification
docs/bridge-blackbox-v1.md
tests/…
```
Правило: `mcp/tools/*` не содержит бизнес-логики и не импортирует `cli/*`. CLI и MCP делят `core/*` — иначе H4 вернётся.

### Псевдокод verdict
```python
def decide(ctx) -> Verdict:
    if ctx.guard_violation:      return BLOCKED(ctx.reason)
    if ctx.bundle_tampered:      return BLOCKED("BUNDLE_TAMPERED")
    if ctx.schema_legacy:        return INCONCLUSIVE("BUNDLE_LEGACY")
    if ctx.norm_mismatch:        return BLOCKED("NORMALIZER_MISMATCH")
    if ctx.timeout or ctx.crash: return TIMEOUT() if ctx.timeout else ERROR()
    if not ctx.env_matches:      return ENV_DIVERGED(same=None)
    if ctx.a_hash != ctx.b_hash: return FLAKY(same=None)
    same = (ctx.a_hash == ctx.recorded_hash) and (ctx.exit_code == ctx.expected_exit_code)
    if same:                     return REPRODUCED(same=True)
    if not ctx.tree_changed:     return INCONCLUSIVE(same=False)
    return NOT_REPRODUCED(same=False)   # claims.fixed = False, всегда
```

### Test-matrix (минимум)
- **Unit**: `..`/absolute/symlink/UNC/NUL/percent; uint64 seed строкой; tri-state null; normalizer mismatch; legacy bundle.
- **Golden**: 8 verdict-фикстур, побайтовый JSON-снапшот (schema стабильна).
- **Adversarial**: (a) TZ-сдвиг имитирует фикс → ENV_DIVERGED; (b) флакающий тест → FLAKY; (c) правка бандла → BLOCKED; (d) бандл с `command: rm -rf` → BLOCKED; (e) сетевой вызов в replay → BLOCKED; (f) повтор вызова → cached, не «зелено»; (g) `print()` в коде-под-тестом → framing цел.
- **Protocol**: JSON-RPC framing smoke, cancel → нет orphan-процессов, параллельный вызов → BUSY.
- **Bridge**: tool-list intersection = ∅; LLM-спан не импортируется; bridge absent ≠ error.
- CI: все adversarial — **блокирующие**. Peer-расхождение без теста → не мержится.

### Cursor config (два сервера, без merge)
```json
{"mcpServers":{
  "chronoforge":{"command":"chronoforge","args":["mcp","serve"],"env":{"CHRONOFORGE_ROOT":"${workspaceFolder}"}},
  "dup-blackbox":{"command":"dup-blackbox","args":["mcp","serve"]}
}}
```

### Peer-промпты
- DeepSeek: «Реализуй `verdict.py` + 8 golden-фикстур. Контрпример, где NOT_REPRODUCED ложен, обязателен. seed — строка. Никаких PASS.»
- Qwen Max: «`docs/bridge-blackbox-v1.md` + описание тула ≤600 симв. Покажи, что LLM-спан не replayable, и что merge tool-lists запрещён. Опиши H4 (stdout purity) как release-blocker.»

### Release checklist 0.1.9
schema-версии в CHANGELOG · `version` отдаёт hash tool-list · doctor зелёный на чистом workspace · все adversarial зелёные · `ready:false` grep по всем ответам · ни одного «PASS/fixed/verified» в выводе · README: «NOT_REPRODUCED — кандидат, не сертификат».

---

## LATER

- **0.2.0**: async jobs (`job_id`, `notifications/progress`), снятие deprecated-alias `repro`, единый префикс всех тулов.
- **0.2.x**: OS-sandbox (Linux landlock/seccomp, macOS sandbox-exec) → только тогда обсуждать `hermetic:true`; generic runner unlock.
- **0.2.x**: архивные бандлы + подпись/проверка происхождения; multi-seed sweep как отдельный тул; plugin-нормализаторы с версионированием.
- **0.3**: двусторонний BlackBox-handshake (по-прежнему два MCP, обмен только артефактами), cross-machine env-attestation.
- **Вне roadmap**: любой live egress; любой `ready:true` без отдельного governance-протокола и human-review; слияние ChronoForge и BlackBox в один сервер.
