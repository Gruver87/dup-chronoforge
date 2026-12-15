# CI — как вставить ChronoForge repro

Цель: на каждый push/PR повторить уже сохранённый падающий прогон и проверить bundle.

## Минимальный workflow

Положи артефакт прогона в репозиторий (например `runs/fail/` с `bundle.json`) или скачай его в job.

```yaml
name: ChronoForge Repro
on: [push, pull_request]
jobs:
  repro:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install dup-chronoforge
      - run: |
          export PYTHONHASHSEED=0
          chronoforge repro runs/fail
          chronoforge verify-bundle runs/fail/bundle.json
```

## Советы

- Зафиксируй `PYTHONHASHSEED=0` в job.
- `repro` повторяет сохранённый bundle/run; для нового поиска бага используй `run` / `explore` локально, потом коммить witness.
- `shrink --verify` перед коммитом кейса уменьшает сценарий.
- Не путай зелёный CI с «агент готов к бою» — см. [`LIMITS.md`](LIMITS.md).
