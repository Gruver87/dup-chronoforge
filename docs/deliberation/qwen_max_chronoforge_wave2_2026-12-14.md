# Qwen Max — ChronoForge wave2

**Runner: qwen4-max @ https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1**

---

## MISSED_AFTER_011

**HIGH**

1. **Детерминизм не enforced, только задекларирован.** Есть `VirtualClock`, но нет перехвата реальных источников: `time.time/monotonic`, `random`, `os.urandom`, `uuid4`, `id()`, `set/dict`-порядок, `PYTHONHASHSEED`, потоки, `asyncio`-таймауты SUT, locale/TZ. Static `lint` это не ловит. Нужен runtime-guard + `det`-аудит, иначе весь DST — декорация.
2. **Offline-first не enforced.** Любой `httpx/requests/socket` внутри SUT сегодня уходит в реальную сеть молча. Это одновременно дыра детерминизма и дыра безопасности. Deny-by-default guard отсутствует.
3. **Shrink не по choice-sequence.** Send-list ddmin не уменьшает interleaving/fault-решения → witness не минимален и часто не воспроизводим «одной ручкой». Нет единого лога решений и replay-by-choices.
4. **Только safety.** Нет liveness/starvation, нет детектора quiescence/deadlock (пустой run-queue + пустые таймеры + непустой mailbox + незакрытые обязательства). Нет объявления fairness-предположений → любые liveness-утверждения сейчас нечестны.
5. **Vacuous truth.** Honesty matrix есть, но нет ledger «инвариант реально срабатывал». Инвариант с ложной антецедентой = зелёный ноль. Классическая дыра DST-отчётов.
6. **Crash без durability-модели.** `crash` есть, персистентного состояния нет → recovery/crash-consistency не проверяется вообще (torn write, stale read, потерянный ack, дубль после рестарта).
7. **Контракт реплея не fail-closed.** `bundle+fingerprint` есть, но нет `replay --strict`, который отказывается при drift (версия Python, deps, платформа, hashseed, версия схемы trace/cassette, версия backend-протокола).

**MED**

8. Fault-модель бедная: нет corruption/truncation, gray failure (intermittent), slow-drip/backpressure, clock skew между узлами, коррелированных отказов, restart-with-same-identity vs new-identity, at-least-once + dedup-key.
9. `explore` — вероятно random/sweep, без coverage-guided (edge-bitmap + state-novelty) и без portfolio планировщиков (random / PCT-depth / bounded-DFS). FoundationDB-дисциплина: buggify + coverage, а не «много сидов».
10. Нет seed-corpus как актива (VOPR seed+commit): дедуп по trace-hash, регрессионный банк, обязательный replay корпуса на каждый коммит.
11. Trace — JSON, растёт линейно, OOM на длинных прогонах; нет streaming-hash, нет first-divergence diff двух трейсов.
12. Cassette: нет версии схемы/миграции, content-addressing, redaction, size-cap, отчёта о покрытии/неиспользованных записях, гарантии «replay никогда не проваливается в сеть».
13. Нет границы «неподдерживаемое»: subprocess, threads, C-расширения, реальный event loop. Должно быть явно `unsupported → fail-closed`, а не «поведение не определено».
14. `doctor` не проверяет окружение на детерминизм и активность guard'ов.
15. Нет machine-output (NDJSON+schema) и таксономии exit-кодов → CI-интеграция хрупкая.
16. Нет plugin-точек (`faults`, `invariants`, `backends`, `net.transport`) — Hairspring-дисциплина бэкендов не закрыта.

**LOW**

17. HTML honesty console (offline, single-file) — нет.
18. MCP server — нет (и это скорее плюс: замораживать API до стабилизации choice-log нельзя).
19. Windows/пути/сепараторы в fingerprint; воспроизводимые wheels; SBOM.
20. Адаптеры к популярным агентным фреймворкам + pytest-встраивание.
21. Glossary RU/EN, коды ошибок с «что делать дальше», exit-code table в docs.

---

## RUST_PLAN

**Принцип границы:** Rust — *сервер структур и алгоритмов*, Python — *семантика и оракул*. **Никаких callback'ов Rust→Python.** Python драйвит цикл, Rust отвечает на запросы данными. Это даёт тривиальную parity-проверку и не тянет GIL в горячий цикл редукции.

**Выносим (и почему):**

| Модуль | Почему Rust | Выигрыш |
|---|---|---|
| `rng` (SeedTree-стримы, ChaCha8/PCG, PCT-приоритеты) | горячий вызов на каждое решение scheduler | аллокации/байт-точность |
| `hash` (canonical streaming trace-hash, blake3) | вызов на каждое событие, доминирует в длинных прогонах | 5–20× на запись |
| `choice` (ChoiceLog: append, slice, splice, hierarchical ddmin planning, кеш кандидатов) | редукция — миллионы операций над массивами | основной выигрыш shrink |
| `cov` (edge-bitmap, novelty-hash, corpus-dedup) | плотные битовые операции | нужен для explore wave3 |

**Оставляем в Python:** SUT-адаптеры и asyncio-петля, DSL инвариантов, liveness-мониторы, политика сети и SSRF-валидация (нужен `ipaddress`/`socket`/DNS), cassette-binding и redaction, CLI, `explain` EN/RU, honesty matrix, HTML-консоль, `doctor`, плагины, MCP. Всё, что трогает пользовательский код или текст — Python.

**Минимальный crate на одну сборку:**

```
Cargo.toml                      # [workspace] members = ["crates/chronoforge-core"]
crates/chronoforge-core/
  Cargo.toml                    # crate-type = ["cdylib","rlib"]
  src/lib.rs                    # #[pymodule] _core
  src/rng.rs  src/hash.rs  src/choice.rs
```
Зависимости: `pyo3` (`abi3-py39`, `extension-module`), `blake3`, `rand_chacha`, `rand_core`. Всё pure-Rust, без C-toolchain. `#![forbid(unsafe_code)]` везде кроме `pyapi`. Никаких `HashMap`-итераций в наблюдаемых путях (`BTreeMap`/`Vec`), никаких `f64` в хешируемых payload, никакого системного времени и потоков.

**API (узкий, только bytes/int/opaque-handle):**

```python
# core/backend.py
PROTOCOL = 1
class Core(Protocol):
    def rng_stream(seed: bytes, label: bytes) -> RngHandle
    def rng_u64(h: RngHandle) -> int
    def rng_below(h: RngHandle, n: int) -> int
    def hasher() -> HashHandle
    def hash_update(h: HashHandle, tag: int, payload: bytes) -> None
    def hash_digest(h: HashHandle) -> bytes            # 32B
    def log_new() -> LogHandle
    def log_append(h, kind: int, value: int) -> None
    def log_encode(h) -> bytes
    def log_decode(b: bytes) -> LogHandle
    def shrink_plan(h, state: bytes) -> bytes | None   # кандидат или None=готово
    def shrink_feed(state: bytes, verdict: int) -> bytes
```

**Сборка без ломки `pip install -e .`:** backend остаётся `setuptools`, расширение — `setuptools-rust` c `optional=True`. Нет toolchain → чистая установка, `backend=py`, `doctor` это показывает. `pip install -e .[fast]` / `make rust` → требует toolchain и падает громко. Release-wheels — `cibuildwheel` + abi3 (одна wheel на платформу). `maturin` — только для отдельного accelerator-wheel, в LATER.

**Fail-closed правило backend:** расширение отсутствует → `py` (разрешено явно). Расширение есть, но `PROTOCOL` не совпал → **жёсткая ошибка**, не тихий fallback. `backend_kind` попадает в fingerprint, **но не влияет на trace-hash**: py- и rust-реализации обязаны давать бит-идентичные хеши. Это проверяется differential-тестом, иначе `ready=false` навсегда.

---

## HYBRID_NET

**Режимы (`--net`):**

- `off` — **дефолт**. Сокеты запрещены на уровне audit-hook + патча `socket`. Любая попытка → `EgressDenied`, код 20.
- `replay` — только cassette. Промах → `CassetteMiss`, код 21. **Никогда не ходит в сеть, даже если запись «просрочена».**
- `record` — единственный режим с egress. Требует **всех** условий: `--net record` + `--egress-opt-in` + валидный `--net-policy` + непустой allowlist. Run помечается `evidence_class=live-observation`, `determinism=none`, `ready=false`; такой прогон **не может** порождать «воспроизводимый» bundle без cassette.

`doctor`, `replay`, `shrink`, `explore`, `console` — **всегда offline**, флаг egress у них отсутствует как класс.

**CLI:**
```
chronoforge run     --net off|replay|record [--cassette F] [--strict-replay]
chronoforge record  --net-policy net.policy.toml --egress-opt-in \
                    --allow-host api.example.com:443 --egress-budget 64 \
                    --egress-timeout 10 --redact headers.authorization,body.api_key \
                    --cassette-out out.cassette
chronoforge replay  bundle.cfb --strict          # сеть запрещена структурно
```

**Политика (`net.policy.toml`, deny-by-default):**
```toml
default = "deny"
[[allow]]
host="api.example.com"; ports=[443]; schemes=["https"]
methods=["POST"]; path_prefix="/v1/"; max_calls=32; max_bytes=2_000_000
[ssrf]
deny_private=true; deny_link_local=true; deny_loopback=true
deny_cgnat=true; deny_ipv6_ula=true; pin_resolved_ip=true
follow_redirects=false          # если true — цель обязана пройти allowlist заново
[record]
redact_headers=["authorization","x-api-key","cookie"]
volatile_headers=["date","x-request-id","set-cookie"]   # пишутся, но исключены из ключа
```

**SSRF-защита:** резолв один раз → проверка **всех** A/AAAA против deny-сетей (127/8, ::1, 10/8, 172.16/12, 192.168/16, 169.254/16 включая metadata, fc00::/7, 100.64/10, 0.0.0.0, multicast, IPv4-mapped IPv6) → коннект **к проверенному IP** (анти-DNS-rebinding), Host/SNI из allowlist. Запрет: не-HTTP схемы, `file://`, unix-socket, credentials в URL, env-прокси без явного allow, ответы > `max_bytes`, декомпрессионные бомбы. Редирект — отдельная проверка. Audit-hook (`socket.connect`, `socket.getaddrinfo`, `subprocess.Popen`, `os.system`) как backstop против библиотек, обходящих патч.

**Cassette binding (v2):**
- `key = blake3(canon(method, scheme, host, port, path, sorted_query, allowlisted_headers, body_sha256))` — volatile-поля исключены.
- Запись: `status, headers(normalized+redacted), body(bytes), body_sha256, recorded_latency_ms(metadata), policy_hash, schema_version`.
- **Replay-латентность берётся не из записи, а из `VirtualClock` + SeedTree-стрима** (распределение объявляется в политике). Реальное время в трейс не попадает.
- Cassette content-addressed; его root-hash входит в fingerprint bundle. Промах → fail-closed. Неиспользованные записи → отчёт `cassette_coverage`, не ошибка.
- Секреты: redaction на записи, `--redact` обязателен при непустом списке чувствительных заголовков; cassette помечается `contains_secrets=false|true`, при `true` bundle не публикуется по умолчанию.

**Honesty wording (жёстко):**
- никогда `PASS`, `verified`, `production ready`, `soak`, `48h`;
- `ready=false` в каждом машинном артефакте, всегда;
- исход без нарушения: `NO_FAILURE_FOUND(seeds=N, invariants_checked=K, exercised=E, vacuous=V)`;
- replay: `determinism=relative_to_cassette` — детерминизм относительно записи, **не** относительно реального мира;
- record: `not_reproducible_without_cassette`;
- liveness: `holds_under_fairness=weak|strong|none` — обязательная приписка.

---

## UX_GAPS

**Новичок:** `chronoforge init` (рабочий пример за 30 с) и `chronoforge demo`; каждая ошибка = код + «что делать дальше» + якорь в docs; чеклист «почему прогон недетерминирован»; «первый инвариант в 3 строки»; `replay <bundle>` одной командой; прогресс с virtual-time и seeds/s; глоссарий RU/EN; таблица exit-кодов; `doctor --suggest` (без авто-мутаций).

**Специалист:** NDJSON + JSON-schema и стабильные exit-коды; `--scheduler random|pct --pct-depth k`; `--shrink-budget`, отчёт о минимальности и о stall; first-divergence diff двух трейсов; coverage-отчёт (edges + state-novelty); vacuity-отчёт и `--fail-on-vacuous`; corpus-dir + обязательный регрессионный replay; `--jobs` с детерминированным порядком результатов (по сиду, не по завершению); pytest-встраивание `@dst_case`; entrypoints для плагинов; perf-счётчики и bench-регрессия; версия схемы в каждом артефакте.

---

## MUST_WAVE2

Одна интенсивная сборка, 6 блоков, порядок = зависимости:

1. **M1 — Determinism + offline guard (fail-closed).** Audit-hook, socket-патч, env-проверки, `unsupported → отказ`. Фундамент, дёшево.
2. **M2 — Unified ChoiceLog + integrated shrink + strict replay.** Единый лог решений (sched/delay/fault/net/bool/int), hierarchical ddmin, replay-by-choices, `--strict` fingerprint.
3. **M3 — Liveness/quiescence + vacuity ledger + honesty-статусы.** Bounded-liveness, deadlock-детектор, fairness-декларация, `INCONCLUSIVE` ≠ нарушение.
4. **M4 — Hybrid net.** `off/replay/record`, policy, SSRF, cassette v2, redaction.
5. **M5 — Rust core v0 (`rng`/`hash`/`choice`) + parity.** Optional build, `pip install -e .` не ломается.
6. **M6 — Honesty console (single-file HTML, offline) + doctor v2 + NDJSON/exit-codes.**

MCP, disk faults, coverage-guided explore, Rust-mailbox — **не в эту волну**.

---

## BUILD_SPEC

**Файлы:**
```
pyproject.toml                       # setuptools backend; [project.optional-dependencies] fast=["setuptools-rust>=1.9"]
setup.py                             # rust_extensions=[RustExtension(..., optional=True, binding=PyO3)]
Cargo.toml
crates/chronoforge-core/{Cargo.toml,src/{lib,pyapi,rng,hash,choice}.rs}
src/chronoforge/core/{backend.py,rng_py.py,hash_py.py,choice_py.py}
src/chronoforge/det/{guard.py,audit.py,env.py,unsupported.py}
src/chronoforge/net/{policy.py,guard.py,ssrf.py,egress.py,cassette_v2.py,key.py,redact.py}
src/chronoforge/sim/{choices.py,shrink.py,replay.py,liveness.py}
src/chronoforge/inv/{vacuity.py,ledger.py}
src/chronoforge/report/{console.py,ndjson.py,exitcodes.py}
docs/{CANON.md,NET_POLICY.md,EXIT_CODES.md,UNSUPPORTED.md,HONESTY.md}
tests/{parity,det,net,shrink,liveness,replay,report}/
```

**Команды:**
```bash
pip install -e .                       # без Rust: backend=py, всё работает
pip install -e .[fast] && make rust    # python setup.py build_rust --inplace --release
CHRONOFORGE_BACKEND=py|rust|auto chronoforge doctor --offline --json
chronoforge run --seeds 5000 --net off --fail-on-vacuous --ndjson out.ndjson
chronoforge record --net-policy net.policy.toml --egress-opt-in --cassette-out c.cassette
chronoforge replay bundle.cfb --strict
chronoforge shrink bundle.cfb --budget 30s --report shrink.json
chronoforge console bundle.cfb -o honesty.html
python -m pytest -q                    # вся сессия под autouse offline-guard
```

**Ключевые тесты (каждый — gate):**
- `parity/`: 10 000 случайных операций, `py` vs `rust` → **бит-идентичные** trace-hash и choice-log encode; расхождение = hard fail.
- `det/`: `time.time`, `random`, `urandom`, `uuid4`, реальный `socket` внутри SUT → `DeterminismViolation`/`EgressDenied`, код 30/20.
- `net/ssrf_matrix`: 169.254.169.254, decimal/octal IP, IPv4-mapped IPv6, DNS-rebinding stub, redirect→private, `file://`, env-proxy → все deny.
- `net/replay_miss`: промах cassette → код 21, ноль системных вызовов connect (проверяется audit-счётчиком).
- `shrink/`: идемпотентность (повторный shrink не меняет результат), 1-минимальность по всем операторам, невалидный кандидат (несовпадение типа choice) → отбрасывается, а не «переиспользуется молча».
- `replay/`: один bundle при `PYTHONHASHSEED∈{0,1,random}`, двух минорных Python, py/rust backend → одинаковый trace-hash; drift версии схемы → код 40.
- `liveness/`: фикстуры deadlock, starvation, livelock, честный idle → корректные `LIVENESS_UNFULFILLED` / `QUIESCENCE_STUCK` / `INCONCLUSIVE` / ok.
- `vacuity/`: инвариант с ложной антецедентой → `vacuous=1`, `--fail-on-vacuous` → код 50.
- `report/`: HTML без единого внешнего URL (grep по `http`), NDJSON валиден по schema, `ready=false` присутствует всегда, слово `PASS` не встречается нигде в выводе.

**Exit-коды:** `0` no-failure-found · `10` safety-violation · `11` liveness/quiescence · `20` egress-denied · `21` cassette-miss · `30` determinism-violation · `40` env/backend/schema mismatch · `50` vacuous · `60` internal.

**Fingerprint v2 включает:** seed-root, schema(trace/cassette/policy), cassette-root, policy-hash, `PROTOCOL`, python-version, platform, deps-freeze-hash. **Не включает:** `backend_kind`, реальное время, hostname.

**Perf:** цели формулируем как цели (`bench/` в CI, сравнение py/rust), не как результаты. Rust не ускоряет SUT — только запись/хеш/редукцию.

---

## LATER

- **MCP server** — после стабилизации ChoiceLog/replay-контракта; иначе заморозим неверный API. Только offline, без egress-инструментов.
- **Disk faults + durability-модель** (torn write, fsync-порядок, stale/torn read, crash-recovery) — отдельная волна, требует своего state-модели и инвариантов crash-consistency.
- **Coverage-guided explore** (edge-bitmap через `sys.monitoring`, state-novelty, corpus distillation) + portfolio планировщиков (PCT-depth, bounded-DFS) — после M2, иначе нечего направлять.
- **Rust mailbox/SimNetwork и бинарный колоночный trace + zstd** — после подтверждения профилем, что там узкое место.
- **Расширенные fault-классы:** corruption/truncation, gray failure, clock skew, коррелированные отказы, backpressure.
- **Seed-corpus как коммит-актив** (VOPR-дисциплина): дедуп, регрессионный банк, обязательный replay в CI.
- **Адаптеры фреймворков + pytest-плагин + entrypoints**, SBOM, reproducible wheels, Windows-матрица.
- **Multi-process/subprocess детерминизм** — пока явный `unsupported → fail-cassette refusal`, не пытаться эмулировать.
- **Отдельный accelerator-wheel через maturin** — если setuptools-rust станет узким местом релиза.
