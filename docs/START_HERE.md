# START HERE — ChronoForge

Novice: [`BEGINNER.md`](BEGINNER.md) · [`BEGINNER.ru.md`](BEGINNER.ru.md)

```powershell
cd D:\DUP_Projects\dup-chronoforge
pip install -e .
python -m unittest discover -s tests -q
chronoforge honesty --lang ru
chronoforge doctor --seed 42 --ci
chronoforge run --seed 7 --buggy --out runs\fail --explain --lang ru
chronoforge explain runs\fail\bundle.json --lang ru
```

Matching `trace_hash` = observed determinism. Not PASS / not soak.
