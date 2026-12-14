# Qwen Max wave10

Runner: qwen4-max @ https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1

# DUP ChronoForge — wave10 planning
`status: planning_only · ready=false · verdict=unresolved · peers(DeepSeek, Qwen Max)=pending_external`
Ниже — только мои архитектурные решения. Ответы DeepSeek/Qwen Max не синтезирую: под них выделены слоты в `PEERS.yaml` (см. M8), их вердикты не повышают наш verdict.

---

## MISSED_AFTER_019

### HIGH

| id | дыра | почему больно |
|---|---|---|
| G-019-01 | **Нет repro-envelope**: `repro --repeat` сравнивает «выходы», но не объявлено, что входит в класс эквивалентности (ts, pid, tmpdir, addr, hashseed, thread order, locale, float repr) | repeat=2 даёт ложно-зелёный (маски нет — сравниваем вердикт, а не трассу) или ложно-красный (tmpdir различается). Детерминизм не доказан, а декларирован |
| G-019-02 | **cassette strict-schema без fingerprint и без compat-политики**: `schema_version` есть, но нет `schema_id=H(canon(schema))`, нет правила unknown-field, нет матрицы core↔schema↔bundle↔MCP | кассета 0.1.7 молча принимается ядром 0.1.9 → тихий дрейф семантики |
| G-019-03 | **blackbox_ref: нет digest-pin и TOCTOU-контроля**; path reject не покрывает reparse points (symlink/junction), ADS `file:stream`, UNC/`\\?\`, 8.3 `~1`, trailing dot/space, case-collision | `unresolved` без path — правильно, но с path мы читаем меняющийся файл sibling'а. Это дыра и в честности, и в границе BlackBox |
| G-019-04 | **honesty без ledger**: заявления не append-only, не hash-chained, не crash-consistent | honesty можно переписать задним числом → инструмент честности становится инструментом утверждений |
| G-019-05 | **exit codes: нет tri-state под частичный отказ**; shrink нашёл меньше, но verify упал/таймаут → код неотличим от «нормально». MCP `isError` не разведён с «defect найден» | агент трактует defect как ошибку инструмента и ретраит вечно; либо таймаут читается как «дефектов нет» |
| G-019-06 | **budget 42: не определена семантика исчерпания** и не гарантирована детерминированность учёта (шаги vs wall-clock) | «42 шага, не нашли» ≠ «дефектов нет». Сейчас это неотличимо в выводе. Плюс budget не в envelope → repro сравнивает несравнимое |
| G-019-07 | **vacuity узкая**: похоже только «оракул не сработал». Нет классов empty-corpus / all-skipped / trivially-true / unreachable-trigger / zero-transitions / oracle-disabled; counters не в bundle | `verify_bundle` может «подтвердить» вакуумный прогон. Vacuity обязана перепроверяться при верификации, а не только при генерации |
| G-019-08 | **bundle не портируем по построению**: разделители, case-fold, exec-bit, symlink внутри zip, reserved Win-имена, NFD/NFC | bundle, собранный на ubuntu, верифицируется на windows иначе → verify_bundle даёт ложное подтверждение |

### MED

| id | дыра |
|---|---|
| G-019-09 | Нет `corpus_fingerprint` → результаты shrink несравнимы между прогонами; нет журнала редукций и нет флага `minimal_witness=false` (минимальность не доказана, а подразумевается) |
| G-019-10 | Egress не запрещён по умолчанию; попытка сети не логируется как нарушение (IP-pin — LATER, но default-deny нужен сейчас) |
| G-019-11 | `doctor` не даёт machine-readable capability fingerprint и он не связан с bundle → replay на другой ФС/locale/arch тихо расходится |
| G-019-12 | `emit_env` без allowlist → в bundle уезжают секреты; при этом простая вырезка ломает repro (нужен redaction-digest) |
| G-019-13 | Нет session-lock: две MCP-сессии пишут один ledger/cassette-dir; stale-lock по pid уязвим к PID-reuse |
| G-019-14 | Нет разделения logical time / wall clock; timeout попадает в класс детерминизма |
| G-019-15 | Cancel/Ctrl-C → полусобранный bundle без маркера `incomplete` |
| G-019-16 | `contracts.GAPS`: нет CI-гейта целостности (все `gap_ref` из кода/доков существуют; `fixed_in ≤ current`; нет «висячих» fixed) |
| G-019-17 | BEGINNER: нет карточки «лестница вердиктов» и объяснения, почему `ready=false` — норма. Новичок читает `ok` как «продукт готов» |
| G-019-18 | Нет CLI↔MCP parity-теста на один и тот же verdict-object |

### LOW

| id | дыра |
|---|---|
| G-019-19 | `repro` vs `verify_bundle` — пересекающаяся ментальная модель, нет decision-table «какой инструмент когда» |
| G-019-20 | install.sh не идемпотентен, нет uninstall; exe/zip без checksum-манифеста |
| G-019-21 | PEERS-граница («BlackBox — sibling, не merge») не проверяется CI-инвариантом |
| G-019-22 | Нет glossary RU/EN → дрейф терминов (vacuity / вакуумность / пустота) |
| G-019-23 | «Без телеметрии» — заявление без теста |
| G-019-24 | Провенанс/лицензии примерного корпуса не зафиксированы |

---

## MUST_WAVE10 (0.1.10)

Восемь пунктов. Всё — локально, без гипервизора, без обязательного PyPI.

**M1. REPRO_ENVELOPE v1 + канонизация + repeat≥3.**
Явный список полей `in_class` / `masked{field, reason_code}`. Два режима: `identical_env` (ожидаем byte-digest) и `varied_env` (варьируем PYTHONHASHSEED∈{0,1,42}, TZ, LC_ALL, cpu_count → ожидаем trace-equivalence). Расхождение вердикта в `varied_env` → `unresolved`, не `defect`. Закрывает G-019-01, -14.

**M2. CASSETTE_ID + schema fingerprint + COMPAT-матрица.**
`schema_id = H("CF1/schema"||canon(schema))`, `cassette_id = H("CF1/cassette"||canon(payload))`. Unknown field → `rejected` (fail-closed). `COMPAT.yaml`: core↔schema↔bundle_format↔MCP_protocol; неизвестный major → `rejected`. Старый bundle → `rejected` + путь миграции с потолком `unresolved`. G-019-02.

**M3. HONESTY_LEDGER v1.**
Append-only JSONL + hash-chain (`prev_hash`, `seq`, `session_id`, `self_hash`), fsync + atomic head-rename + dir-fsync, crash-recovery с записью `kind=recovery`. Новый MCP-инструмент `ledger_verify`. `honesty` обязан печатать блок `not_proven` и никогда не выдаёт «зелёный» вердикт. G-019-04, -13.

**M4. CASE_ID registry + corpus fingerprint + shrink-сертификат.**
`registry/cases.yaml` (детерминированный id, status active/quarantined/retired, supersedes, gap_refs). `corpus_digest` — order-independent. shrink возвращает журнал редукций и **всегда** `minimal_witness=false` в 0.1.10. Cross-corpus сравнение → `rejected`. G-019-09, частично -16.

**M5. BLACKBOX_REF contract + import-blackbox CLI (sibling, read-only).**
Digest-pin в момент ссылки; re-fstat после чтения (dev/ino/size/mtime_ns) → `E_BB_TOCTOU=rejected`. Матрица path-reject (reparse/ADS/UNC/device/8.3/trailing/case-collision/`..`). Без path или без digest → `unresolved` **терминально**. `import-blackbox` копирует в локальные кассеты с provenance; в дерево BlackBox не пишет никогда; default `--dry-run`, запись только по `--commit`. G-019-03, -21.

**M6. VERDICT LATTICE + EXIT_CODES v2 + MCP mapping.**
Вердикты: `defect`, `no_defect_within_budget`, `vacuous`, `unresolved`, `rejected`, `error`. Модификаторы: `budget_exhausted`, `migrated`, `minimal_witness=false`, `ready=false` (константа). Явный оператор агрегации «worst-trust wins». Exit-коды: `0` запрещён для verdict-инструментов. MCP: `isError=false` для 10–14, `true` для 20–24. G-019-05, -06, -18.

**M7. BUNDLE v3: portability + doctor-pin + env-allowlist + no-egress + incomplete.**
Reject-лист непортируемых записей; `doctor_fingerprint` внутри manifest с классами `strict|relaxed` (дрейф семантического подмножества → потолок `unresolved`); `emit_env` по allowlist с `redaction_map_digest`; `sys.addaudithook` на socket → попытка egress = `rejected` + запись в ledger; маркер `incomplete` при cancel. Vacuity-counters обязательны в manifest, `verify_bundle` их перепроверяет. G-019-07, -08, -10, -11, -12, -15.

**M8. CI-гейты + docs + peer-слоты.**
Гейты: `exit_codes_sync`, `gaps_integrity`, `compat_matrix`, `no_green_tokens`, `no_blackbox_merge`, `ledger_crash_recovery`, `bundle_portability_corpus`, `repro_varied_env`, `beginner_smoke`, `cli_mcp_parity`, `coverage_vacuity` (skip на обеих платформах = провал гейта). Docs: BEGINNER-карточка вердиктов, SPECIALIST-спеки envelope/ledger/path-matrix. `PEERS.yaml`: слоты `deepseek`, `qwen_max` со `status: pending`, шаблоном запроса и списком требуемых артефактов; правило — внешние вердикты advisory, локально не переверифицированное = `unresolved`. G-019-16, -17, -19, -21, -23.

---

## BUILD_SPEC

### Дерево
```
chronoforge/
  envelope/   canon.py  repro_envelope.py        # M1
  cassette/   schema.py  fingerprint.py  compat.py
  ledger/     chain.py  honesty_ledger.py  lock.py
  registry/   case_id.py  corpus.py
  bridge/     paths.py  blackbox_ref.py  import_blackbox.py
  verdict/    lattice.py  exit_codes.py  mcp_map.py
  bundle/     writer.py  verify.py  portable.py  env_allowlist.py  egress_guard.py
  contracts/  GAPS.yaml  EXIT_CODES.yaml  COMPAT.yaml  PEERS.yaml  ENV_ALLOWLIST.yaml
  mcp/        server.py
```

### Канонизация (M1)
- JSON: sorted keys, UTF-8 **NFC**, без float — только int или decimal-string; `-0`→`0`; NaN/Inf → `rejected`.
- Пути: относительные, `/`, без `..`; флаг `fs_case_sensitive` пишется, а не подразумевается.
- Маски с reason-кодами: `MASK_TS, MASK_PID, MASK_TMP, MASK_ADDR, MASK_HASHSEED, MASK_THREAD, MASK_LOCALE, MASK_HOST`.
- Идемпотентность: property-тест `canon(canon(x)) == canon(x)`.
- Классы: `E1` byte-digest manifest · `E2` trace-equivalence (маски применены) · `E3` verdict-equivalence. Default `repro` = **E2 + вердикт**; `--strict` = E1.
- `budget` и `corpus_digest` — часть envelope; несовпадение → `rejected: E_ENVELOPE_MISMATCH` (не «сравнили как получилось»).

### Verdict / exit codes (M6)
```yaml
0:  ok_meta            # только version/doctor/help; CI запрещает для verdict-tools
2:  usage_error
10: defect
11: no_defect_within_budget
12: vacuous
13: unresolved
14: rejected
20: error_internal
21: error_io
22: error_lock
23: error_timeout      # внешний вердикт, всегда unresolved
24: error_cancelled    # bundle.incomplete=true
```
Агрегация (worst-trust): `rejected > error > unresolved > vacuous > defect > no_defect_within_budget`.
MCP: 10–14 → `isError=false` + structured verdict; 20–24 → `isError=true`; JSON-RPC error — только протокол.

### Ledger (M3)
```json
{"seq":17,"prev_hash":"sha256:…","session_id":"…","logical_ts":42,
 "kind":"claim","payload":{…allowlist…},
 "self_hash":"sha256:H('CF1/ledger'||canon(record_without_self_hash))"}
```
Запись: lock → append+fsync → temp head+fsync → rename → dir-fsync.
Lock: `{host, pid, boot_id, session_id, heartbeat}`; stale → `E_LOCK_STALE` (fail-closed), снятие только `--force-unlock` с записью `kind=lock_break`.
Recovery: хвост без валидного `self_hash` обрезается, пишется `kind=recovery{truncated_bytes}`.
`ledger_verify` → `{chain_intact, length, head_hash, breaks:[…], ready:false}`.

### Vacuity (M7)
`V1 empty_corpus · V2 all_skipped · V3 trivially_true · V4 unreachable_trigger · V5 zero_transitions · V6 oracle_disabled`.
Counters в manifest обязательны; их отсутствие → `rejected: E_BUNDLE_NO_COUNTERS`. Vacuity → вердикт `vacuous` + case → `quarantined`.

### Bundle manifest v3 (M7)
```json
{"bundle_id":"…","format_version":3,"core_version":"0.1.10",
 "schema_id":"…","envelope_digest":"…","corpus_digest":"…",
 "case_ids":[…],"cassette_digests":[…],
 "doctor_fingerprint":"…","env_allowlist_digest":"…","redaction_map_digest":"…",
 "budget":{"explore":42,"spent":42,"shrink":128,"shrink_spent":91},
 "vacuity_counters":{…},"verdict":"no_defect_within_budget",
 "budget_exhausted":true,"minimal_witness":false,
 "ledger_head_hash":"…","incomplete":false,"migrated":false,"unsigned":true,
 "ready":false,"entry_table":[{"path":"…","digest":"…","kind":"file"}]}
```
Reject-лист записей: abs path, `..`, `\`, drive letter, non-NFC, case-collision, symlink/hardlink, reserved Win-имена (CON/NUL/AUX/…), trailing dot/space, depth>12, entry>8 MiB, total>64 MiB.
Миграция: `bundle migrate --to 3` → `migrated=true`, `original_digest`, **потолок вердикта `unresolved` навсегда**.

### BlackBox path matrix (M5)
`reject`: symlink/junction/любой reparse на любом компоненте · ADS (`:` в имени) · UNC/`\\?\`/`\\.\` · 8.3 (`~\d`) · trailing dot/space · case-collision внутри каталога · `..` · non-NFC.
`resolve`: lstat по компонентам → open read-only → digest → re-fstat → сравнение. Расхождение → `E_BB_TOCTOU=rejected`.
`import-blackbox --from <dir|manifest> [--case ID] [--dry-run|--commit] [--out cassettes/]` → `import_report.json` со статусами `imported|unresolved|rejected`; агрегат по worst-trust.
CI-инвариант: в `chronoforge/**` нет импортов внутренностей BlackBox — только `bridge/schema`; запись в sibling-дерево запрещена тестом.

### Egress (M7)
`sys.addaudithook`: `socket.connect|socket.getaddrinfo|urllib.Request` → `E_EGRESS_ATTEMPT=rejected` + ledger-запись. Allowlist пуст в 0.1.10. IP-pin — LATER.

### Тесты / CI
ubuntu + windows, jobs: `unit`, `property(canon,chain)`, `path_matrix` (Win-кейсы на posix → `skipped_reason`, но `coverage_vacuity` требует, чтобы каждый класс был покрыт хотя бы на одной платформе), `ledger_crash` (subprocess kill), `toctou_race` (best-effort; результат `unresolved` допустим, fail-open — нет), `bundle_malicious_corpus`, `repro_varied_env`, `cli_mcp_parity`, `beginner_smoke` (ожидает 11 или 13 и `ready=false`), `gaps_integrity`, `no_green_tokens`, `no_blackbox_merge`.

### Docs
- BEGINNER: карточка «лестница вердиктов», «почему `ready=false` — это норма, а не поломка», 3 команды с ожидаемым **не-зелёным** выводом, decision-table `run / shrink_verify / repro / verify_bundle / honesty / ledger_verify`.
- SPECIALIST: envelope+canon spec, ledger wire-format, path-reject matrix, COMPAT, vacuity-классы, «что 0.1.10 не доказывает».
- PEERS: sibling-граница; слоты DeepSeek/Qwen Max = `pending`, шаблон запроса + требуемые артефакты (их bundle/кассеты), правило «advisory, не повышает verdict».

### Нюансы / ловушки (проверить на ревью)
1. `repeat` с тем же seed ничего не доказывает — нужен `varied_env`.
2. Hash-chain без fsync+dir-fsync — театр.
3. Digest без re-fstat — TOCTOU, а не пиннинг.
4. `isError=true` на `defect` → бесконечные ретраи агента.
5. Skip тестов на обеих платформах = вакуумный CI.
6. Budget в wall-clock → нерепродуцируемый учёт.
7. `corpus_digest`, зависящий от порядка, ломает сравнение shrink.
8. Float в каноне → платформенный дрейф.
9. Мигрированный bundle не имеет права на сильный вердикт.
10. Stale-lock по pid без boot_id → PID-reuse.
11. `honesty` со списком claims без `not_proven` — маркетинг.
12. Внешний peer-вердикт, влитый как наш, — laundering; только локальная переверификация.
13. `minimal_witness=true` без исчерпывания набора операторов — ложь; в 0.1.10 всегда false.

### Приёмка 0.1.10
Все 8 M закрыты гейтами; `GAPS.yaml` содержит `fixed_in: 0.1.10` для G-019-01…-18, -21, -23; остальные — `fixed_in: null`. Релизный артефакт сопровождается `manifest.sha256`, `honesty`-выгрузкой и `ledger_head_hash`. `ready=false` — в каждом выводе. Откат: `format_version=3` читается только 0.1.10+, поэтому 0.1.9 остаётся рабочим параллельно (никакого in-place апгрейда кассет).

---

## LATER

| тема | почему не сейчас |
|---|---|
| Полный replay-contract v2 (детерминизм планировщика, interleavings, seed-space coverage) | требует контроля шедулинга; без гипервизора — только частичный, не заявлять как полный |
| Egress allowlist + IP-pin + DNS-pin | нужен сетевой стенд и политика доверия; default-deny уже в wave10 |
| Merkle-corpus + частичный replay | после стабилизации `corpus_digest` |
| *nix portable tar (mtime=0, uid/gid=0, sorted) + reproducible-tar тест | после portability-reject-листа; zip-путь приоритетнее |
| Rust wire (parity-harness, differential vs Python core) | не переписывать ядро; сначала wire-контракт и差分-тесты |
| PyPI publish (wheels, attestations) | не блокер 0.1.10; install A/B/C/D покрывает |
| Подпись ledger/bundle (ed25519, ротация ключей) | сейчас `unsigned:true` честно объявлен |
| Федерация case_id между peers, слияние sibling-ledger'ов | слияние деревьев BlackBox — **никогда** (non-goal) |
| Гипервизорная изоляция, soak/long-run, GUI/TUI | явные non-goals продукта |
| Слоты Grok/Claude в PEERS | внешние ревьюеры; я их не подменяю и их выводы не генерирую |

`итог: план готов к реализации, продукт — нет. ready=false.`
