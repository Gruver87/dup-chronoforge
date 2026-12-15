# Advanced CLI

Эти команды не нужны для базового использования. Они для узких задач.

## `chronoforge glossary`

Показать глоссарий / легенду статусов.

```bash
chronoforge glossary
chronoforge glossary g0
```

## `chronoforge explain-exit`

Объяснить код выхода.

```bash
chronoforge explain-exit 49
```

## `chronoforge history-check`

Проверить историю (list-append / rw-register / cas-register / dsg-g0).

```bash
chronoforge history-check path/to/history.json --model dsg-g0
chronoforge history-coverage
```

## `chronoforge disk-sim`

Симуляция записи на диск (flush / crash / torn).

```bash
chronoforge disk-sim --writes 0:demo --flush
chronoforge disk-sim --writes 0:demo --no-flush --crash-mode torn
```

## `chronoforge failpoint-order`

Проверка порядка failpoint'ов (before / after / once / nth).

```bash
chronoforge failpoint-order "before:a>b" --parse-only
```

## `chronoforge egress-pin`

IP-at-connect pin (сравнение resolved IP).

```bash
chronoforge egress-pin example.com --out pin.json
```

## `chronoforge evidence-pack` / `evidence-verify`

Собрать / проверить deterministic tar прогона.

```bash
chronoforge evidence-pack runs/fail --out runs/fail/evidence.tar
chronoforge evidence-verify runs/fail/evidence.tar
```

## `chronoforge controls`

Проверка, что детекторы (G0) реально стреляют.

```bash
chronoforge controls
```

## `chronoforge honesty`

Матрица возможностей / gap_table (для операторов).

```bash
chronoforge honesty --json
```

## Прочее

`case pin|check`, `fork`, `explore`, `import-blackbox`, `cassette-validate` — см. `chronoforge --help` и [`TROUBLESHOOTING.md`](TROUBLESHOOTING.md).
