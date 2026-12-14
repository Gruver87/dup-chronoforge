# START HERE — ChronoForge

```bash
cd dup-chronoforge
pip install -e .
python -m unittest discover -s tests -q
chronoforge run --seed 42 --out runs/demo
chronoforge run --seed 7 --buggy --out runs/fail
chronoforge shrink --seed 7 --out runs/fail.min.json
```

Matching `trace_hash` across runs with the same seed = observed determinism.
That is **not** PASS / soak / external audit.
