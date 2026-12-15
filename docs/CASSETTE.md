# Cassette — запись и replay границ LLM/tool

Cassette хранит ответы на внешних границах (LLM / tools), чтобы прогон шёл **офлайн** и повторялся с тем же сидом.

## Запись

```bash
chronoforge run --seed 1 --cassette runs/record/cassette.json --out runs/record
```

Если файл cassette ещё нет — создаётся режим записи. После прогона файл сохраняется.

## Replay (строгий)

```bash
chronoforge run --seed 1 --cassette runs/record/cassette.json --replay-cassette --out runs/replay
chronoforge verify-bundle runs/replay/bundle.json
```

`--replay-cassette` требует существующий файл и режим strict: промах ключа → ошибка, не тихий успех.

## Проверка структуры

```bash
chronoforge cassette-validate runs/record/cassette.json
chronoforge cassette-validate runs/record/cassette.json --strict-schema
```

## Заметки

- Секрет-подобные ключи при save редактируются (redaction).
- Cassette ≠ live network proof. MCP по умолчанию без live egress.
- Сценарий с нуля: `chronoforge init --dir ./my-sim`.
