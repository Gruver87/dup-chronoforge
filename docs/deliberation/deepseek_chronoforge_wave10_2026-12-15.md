# DeepSeek wave10

Runner: deepseek-chat @ https://api.deepseek.com/v1

# DUP ChronoForge — Wave10 planning note (после v0.1.9)

Статус: **fail-closed, ready=false**. Ниже — только план и спека; ничего не «закрыто» до реализации и прогона CI. BlackBox остаётся sibling, не merge. Никаких PASS/soak-заявлений.

---

## MISSED_AFTER_019

Разбор дыр, которые волна 0.1.9 не закрыла и которые не попали в явный LATER. Классификация: **high** — ломает доверие к воспроизводимости или контракту; **med** — ломает эргономику/аудит; **low** — косметика/долг.

### HIGH

1. **`repro` без стабильного `case_id`.** Сейчас `blackbox_ref` без path → `unresolved`, но сам факт «этот прогон = этот кейс» нигде не зафиксирован. Два прогона с одинаковым входом не сшиваются. Нет реестра, нет ссылки из bundle → case. Это дыра в основе replay-contract.
2. **Honesty без сессии.** `honesty` отвечает по одному вызову; нет ledger'а «что было заявлено в этой сессии MCP». Клиент может получить `honesty=true` на шаге N и `false` на шаге N+1 без трассировки. Аудит невозможен.
3. **`verify_bundle` не проверяет egress-контекст.** Bundle, снятый на машине A с другим IP/прокси, верифицируется как валидный на B. Нет поля `egress_fingerprint` и нет политики «mismatch → fail-closed».
4. **`import-blackbox` отсутствует как CLI.** BLACKBOX_BRIDGE описан в доках, MCP принимает `blackbox_ref`, но нет оффлайн-пути «взять артефакт sibling'а → нормализовать → положить в cassette». Это делает bridge односторонним и непроверяемым в CI.
5. **Corpus fingerprint не определён.** `explore budget 42` есть, но нет отпечатка корпуса входов, по которому можно сказать «этот shrink_verify гонялся на том же корпусе». Shrink без fingerprint — не воспроизводим.

### MED

6. **`contracts.GAPS` не связан с `case_id`.** `since/fixed_in` есть, но нельзя спросить «какие gaps относятся к кейсу X». Реестр кейсов и реестр гэпов живут раздельно.
7. **EXIT_CODES sync test покрывает только MCP-путь.** CLI (`import-blackbox`, будущий `replay`) не сверяется с таблицей кодов. Рассинхрон появится тихо.
8. **`doctor` не проверяет наличие sibling BlackBox и версию bridge-контракта.** `blackbox_ref` может быть «валиден по форме», но bridge несовместим.
9. **Install A/B/C/D: нет проверки, что установленный бинарь отвечает на `version` и `doctor`.** Установка «прошла», а бинарь не стартует — ловится только вручную.
10. **Cassette strict-schema не версионирует саму схему отдельно от `schema_version` ядра.** При смене strict-schema старые кассеты неотличимы от «повреждённых».
11. **`emit_env` не пишет, какие переменные были *отброшены* как секреты.** Нет negative-лога → нельзя доказать, что секрет не утёк.
12. **Path reject в `repro` не логирует причину отказа.** Отказ есть, следа нет — плохо для аудита.

### LOW

13. **Docs: BEGINNER не упоминает `repro` вообще.** 5-минутный вход не покрывает главный новый инструмент.
14. **PURPOSE non-goals не перечисляет «не заменяет BlackBox» явно.** Читатель может решить, что merge планируется.
15. **PEERS не фиксирует версию bridge-контракта с BlackBox.** «sibling» без номера контракта — размыто.
16. **Нет `*nix portable tar`** — установка на Linux без root возможна только через install.sh (сеть/шелл). Оффлайн-переносимость страдает.
17. **Rust wire не начат** — ок, но нет даже заглушки-контракта (что именно должно быть на проводе).
18. **PyPI publish отложен** — ок, но нет `pyproject`-метаданных, готовых к публикации (classifiers, urls), чтобы не переделывать.
19. **Нет единого `CHANGELOG`-фрагмента на волну.** `contracts.GAPS` есть, changelog — нет.
20. **Логи MCP не имеют correlation id между `run` → `shrink_verify` → `verify_bundle`.** Отладка цепочки — вручную.

---

## MUST_WAVE10

Цель 0.1.10: закрыть **high**-дыры 1–5 и минимально связать их с med 6, 8, 11. Без гипервизора, без обязательного PyPI. Всё реализуемо локально + в CI ubuntu/windows.

1. **`case_id` registry (файловый, append-only).**
   - `cases/<case_id>.json`: `{case_id, created_at, input_digest, cassette_ref, blackbox_ref?, gaps[]}`.
   - `case_id = sha256(canonical(input))[:16]` — детерминированный, без счётчика.
   - `repro` при `emit_env` пишет/обновляет запись; при `blackbox_ref` без path → `unresolved` **и** запись с `blackbox_ref: null, status: unresolved`.
   - `verify_bundle` сверяет `case_id` из bundle с реестром; mismatch → fail-closed.

2. **Honesty session ledger.**
   - MCP-сессия получает `session_id` (uuid4, выдаётся на `doctor`/первом вызове).
   - Каждый `honesty`-ответ пишется в `sessions/<session_id>.jsonl`: `{ts, tool, claim, evidence_ref, verdict}`.
   - `honesty` без `session_id` → работает как раньше, но помечается `session: none` (не fail, но видно).
   - Новый MCP-метод `honesty_ledger(session_id)` — read-only.

3. **Egress fingerprint в bundle + политика.**
   - Поле `egress: {mode: "none"|"declared", fingerprint: sha256(...)|null}`.
   - `emit_env` пишет `mode: none` по умолчанию; `--egress-pin <file>` → `declared` + fingerprint.
   - `verify_bundle` при `declared` и несовпадении → `exit 4` (новый код, синхронизировать с EXIT_CODES).
   - При `none` — предупреждение в отчёте, не fail (иначе ломаем существующие кассеты).

4. **`import-blackbox` CLI (оффлайн-путь bridge).**
   - `chronoforge import-blackbox --ref <id> --artifact <path> --out <cassette>`.
   - Валидирует артефакт по bridge-контракту (версия контракта — см. п.6), нормализует в cassette strict-schema, пишет `case_id` в реестр.
   - Без `--artifact` и без сети → `unresolved`, exit-код из таблицы, **не** тихий успех.
   - Покрыть EXIT_CODES sync test для CLI-пути (закрывает med 7 частично).

5. **Corpus fingerprint.**
   - `corpus_fingerprint = sha256(sorted(input_digest[]))` по корпусу, на котором гонялся `shrink_verify`.
   - Пишется в `shrink_verify`-отчёт и в `case_id`-запись.
   - `verify_bundle` сверяет, если поле присутствует; отсутствие — warning, не fail (обратная совместимость).

6. **Bridge-контракт версионирован + `doctor` проверяет sibling.**
   - `BLACKBOX_BRIDGE.md` получает `bridge_contract_version: 1`.
   - `doctor` проверяет: наличие sibling-бинаря (если сконфигурирован), совпадение `bridge_contract_version`, доступность `blackbox_ref`-резолвера. Несовпадение → `doctor` возвращает `degraded`, не `ok`.
   - PEERS фиксирует версию контракта (закрывает low 15).

7. **`emit_env` negative-log + path-reject reason.**
   - `emit_env` пишет `redacted: [VAR_NAMES]` (только имена, не значения) в отчёт.
   - Path reject в `repro` логирует `{reason, path_hash}` (хэш пути, не путь) в session ledger.
   - Закрывает med 11, 12.

8. **Docs-патч (beginner + specialist) в той же волне.**
   - BEGINNER: раздел «repro за 60 секунд» + «case_id: что это».
   - PURPOSE: явный non-goal «не заменяет и не мержит BlackBox».
   - CHANGELOG-фрагмент `0.1.10.md` со ссылками на gaps.
   - Закрывает low 13, 14, 19.

**Явно НЕ входит в MUST_WAVE10:** `*nix portable tar`, Rust wire, PyPI publish, полный replay-contract (только его фундамент — case_id + egress + corpus fingerprint).

---

## BUILD_SPEC

Формат: модуль → контракт → тесты → fail-closed поведение. Всё локально, CI ubuntu+windows.

### S1. `chronoforge/cases.py` — case_id registry

```
CaseRecord = {
  case_id: str,            # sha256(canonical(input))[:16]
  created_at: iso8601,
  input_digest: str,       # sha256(canonical(input))
  cassette_ref: str|null,
  blackbox_ref: str|null,
  blackbox_status: "resolved"|"unresolved",
  corpus_fingerprint: str|null,
  egress: {mode, fingerprint},
  gaps: [str],             # ссылки в contracts.GAPS
  schema_version: int
}
```

- Хранилище: `cases/<case_id>.json`, append-only (перезапись запрещена; при конфликте — `exit 5`, новый код).
- `canonical(input)` = JSON с сортировкой ключей, UTF-8, без пробелов.
- API: `register(record) -> case_id`, `get(case_id) -> CaseRecord|None`, `link_gap(case_id, gap_id)`.
- Fail-closed: битый JSON в `cases/` → `verify_bundle` падает, `doctor` → `degraded`.

### S2. `chronoforge/honesty_ledger.py`

- `session_id`: uuid4, выдаётся MCP-сервером на старте; хранится в памяти процесса + пишется в `sessions/<id>.jsonl`.
- Запись: `{ts, session_id, tool, claim, evidence_ref, verdict: "true"|"false"|"unknown"}`.
- `honesty_ledger(session_id)` — read-only, возвращает список; неизвестный `session_id` → пустой список + `warning`, не fail.
- Ротация: файл > 10 МБ → новый суффикс `.1`, старый не удаляется (аудит).

### S3. Egress pin

- CLI: `--egress-pin <file>` (JSON `{ip, asn?, note?}`) → `fingerprint = sha256(canonical(file))`.
- Bundle-поле `egress` обязательно в новой strict-schema (v+1); старые кассеты без поля → `mode: none` при чтении (миграция на чтение, не на запись).
- `verify_bundle`: `declared` + mismatch → `exit 4`. `none` → warning в отчёте.
- EXIT_CODES: добавить `4 = EGRESS_MISMATCH`, `5 = CASE_CONFLICT`. Sync test обновить.

### S4. `import-blackbox` CLI

```
chronoforge import-blackbox \
  --ref <blackbox_ref> \
  --artifact <path> \
  --out <cassette.json> \
  [--bridge-contract 1]
```

- Шаги: (1) прочитать artifact, (2) проверить `bridge_contract_version` == 1, (3) нормализовать в cassette strict-schema, (4) `register(case_id)` с `blackbox_status: resolved`, (5) записать cassette.
- Нет `--artifact` → `unresolved`, exit из таблицы (не 0).
- Сеть не используется. Если artifact — URL → отказ `exit 2` (path reject).
- Тест: EXIT_CODES sync для CLI-пути (med 7).

### S5. Corpus fingerprint

- `shrink_verify` собирает `input_digest[]` по прогнанному корпусу → `corpus_fingerprint = sha256(sorted(...))`.
- Пишется в отчёт `shrink_verify` и в `CaseRecord.corpus_fingerprint`.
- `verify_bundle`: поле есть → сверка; нет → warning (обратная совместимость с 0.1.9-кассетами).

### S6. `doctor` + bridge contract

- `doctor` возвращает `{status: "ok"|"degraded"|"fail", checks: [...]}`.
- Checks: `binary_version`, `bridge_contract_version` (если sibling сконфигурирован), `blackbox_resolver`, `cases_dir_writable`, `sessions_dir_writable`.
- `degraded` ≠ `ok`; MCP-клиент обязан различать (в honesty-ответе `doctor_status`).
- `BLACKBOX_BRIDGE.md`: шапка `bridge_contract_version: 1`; PEERS: строка «BlackBox bridge contract v1».

### S7. `emit_env` redaction log + path-reject reason

- `emit_env` → отчёт `{emitted: [...], redacted: [NAMES_ONLY]}`. Значения секретов не логируются никогда.
- `repro` path reject → запись в session ledger `{tool: "repro", event: "path_reject", reason, path_hash}`.
- Тест: подсунуть `AWS_SECRET_ACCESS_KEY` в env → в отчёте только имя, значения нет (grep по значению в логах = 0 совпадений).

### S8. Docs + changelog

- `docs/BEGINNER.md`: +60-секундный repro-раздел, +case_id абзац.
- `docs/PURPOSE.md`: non-goal «не заменяет/не мержит BlackBox».
- `CHANGELOG/0.1.10.md`: список закрытых gaps со ссылками `since/fixed_in`.
- `contracts.GAPS`: обновить `fixed_in: "0.1.10"` для закрытых; новые gaps (из LATER) — `since: "0.1.10"`.

### Тест-матрица (CI ubuntu+windows)

| Тест | Что проверяет | Fail-closed |
|---|---|---|
| `test_case_id_deterministic` | одинаковый input → одинаковый case_id | да |
| `test_case_conflict` | перезапись записи → exit 5 | да |
| `test_honesty_ledger_append` | jsonl растёт, read-only метод не мутирует | да |
| `test_egress_mismatch` | declared + mismatch → exit 4 | да |
| `test_egress_none_warn` | none → warning, не fail | нет (warn) |
| `test_import_blackbox_no_artifact` | → unresolved, не 0 | да |
| `test_import_blackbox_url_reject` | URL → exit 2 | да |
| `test_corpus_fingerprint_stable` | порядок входа не влияет | да |
| `test_doctor_degraded_on_bridge_mismatch` | degraded ≠ ok | да |
| `test_emit_env_no_secret_value` | значение секрета не в логах | да |
| `test_exit_codes_sync_cli` | CLI-путь сверен с таблицей | да |
| `test_old_cassette_read_compat` | 0.1.9-кассета читается с warning | нет (warn) |

Все «да» — при провале CI красный, релиз не собирается. Никаких soak/PASS-заявлений в отчётах волны.

---

## LATER

Явно отложено за пределы 0.1.10; фиксируем как gaps с `since: "0.1.10"`, чтобы не потерять.

- **Полный replay-contract**: детерминированный реплей с побайтовым сравнением выходов и политикой «replay drift → fail». Фундамент (case_id + egress + corpus fingerprint) — в 0.1.10, сам контракт — 0.1.11+.
- **`*nix portable tar`**: оффлайн-перенос без install.sh; нужен отдельный CI-джоб на tar-распаковку в чистый контейнер.
- **Rust wire**: сначала контракт на проводе (сообщения, версии, ошибки), потом реализация. Без контракта — не начинать.
- **PyPI publish**: подготовить `pyproject`-метаданные (classifiers, urls, license) в 0.1.10 как low-долг, публикация — отдельным решением, не блокирует волну.
- **Correlation id через MCP-цепочку** `run → shrink_verify → verify_bundle` (low 20): полезно, но не блокирует high-дыры.
- **Cassette strict-schema version как отдельное поле** (med 10): сделать вместе с миграцией на чтение в 0.1.11, чтобы не плодить двойную миграцию.
- **Install A/B/C/D smoke-проверка `version`+`doctor`** (med 9): добавить в CI-джоб установки, но не в MUST — установка уже покрыта, это усиление.
- **`contracts.GAPS` ↔ `case_id` двусторонняя связь** (med 6): в 0.1.10 только `link_gap` (односторонне case→gap); обратный индекс — позже.
- **Merge с BlackBox** — не план вообще. Sibling навсегда; любые предложения merge отклонять на уровне PURPOSE non-goals.

---

Итог: 0.1.10 закрывает 5 high-дыр (case_id, honesty ledger, egress pin, import-blackbox CLI, corpus fingerprint) + 3 связки med/low (bridge contract в doctor, redaction log, docs). Всё локально, CI ubuntu+windows, без гипервизора и без PyPI. Статус продукта после волны — по-прежнему **ready=false** до фактического прогона и ревью; эта записка — план, не доказательство.
