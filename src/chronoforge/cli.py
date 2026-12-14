"""ChronoForge CLI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from chronoforge import __version__
from chronoforge.boundary import lint_file
from chronoforge.cassette import Cassette
from chronoforge.harness import check_run, run_inbox_agent, run_scenario_file, shrink_failing_inbox
from chronoforge.trace import TraceLog


def _parse_chaos(raw: str | None) -> dict[str, float]:
    if not raw:
        return {}
    out: dict[str, float] = {}
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        if "=" not in part:
            raise SystemExit(f"bad chaos fragment: {part}")
        k, v = part.split("=", 1)
        out[k.strip()] = float(v)
    return out


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def cmd_run(args: argparse.Namespace) -> int:
    chaos = _parse_chaos(args.chaos)
    cas = Cassette(mode="record")
    if args.cassette and Path(args.cassette).exists() and args.replay_cassette:
        cas = Cassette(args.cassette, mode="strict")
    if args.scenario:
        result = run_scenario_file(args.scenario, seed=args.seed)
    else:
        result = run_inbox_agent(
            seed=args.seed,
            cassette=cas,
            chaos=chaos,
            buggy_double_send=bool(args.buggy),
            max_steps=args.steps,
        )
    if args.cassette and cas.mode == "record":
        cas.save(args.cassette)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    TraceLog()
    # persist events via TraceLog reconstruct
    tr = TraceLog()
    for ev in result["events"]:
        kind = ev.get("kind") or "event"
        fields = {k: v for k, v in ev.items() if k not in ("i", "kind")}
        tr.emit(kind, **fields)
    tr.save(out_dir / "trace.json")
    _write_json(out_dir / "run.json", {k: v for k, v in result.items() if k != "events"})
    check = check_run(result, args.invariant)
    _write_json(out_dir / "check.json", check)
    print(json.dumps({"trace_hash": result["trace_hash"], "check": check, "out": str(out_dir)}, indent=2))
    return 0 if check["ok"] else 2


def cmd_replay(args: argparse.Namespace) -> int:
    run_path = Path(args.run)
    if run_path.is_dir():
        trace_path = run_path / "trace.json"
        check_path = run_path / "check.json"
    else:
        trace_path = run_path
        check_path = run_path.with_name("check.json")
    tr = TraceLog.load(trace_path)
    expected = json.loads(check_path.read_text(encoding="utf-8")) if check_path.exists() else {}
    # Re-run with same seed from sibling run.json if present
    meta = {}
    meta_path = trace_path.parent / "run.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    seed = args.seed if args.seed is not None else (meta.get("summary") or {}).get("seed", 42)
    result = run_inbox_agent(
        seed=seed,
        cassette=Cassette(args.cassette, mode="strict") if args.cassette else Cassette(mode="record"),
        buggy_double_send=bool(args.buggy),
    )
    same = result["trace_hash"] == tr.trace_hash()
    payload = {
        "same_trace_hash": same,
        "expected": tr.trace_hash(),
        "got": result["trace_hash"],
        "expected_check": expected,
        "got_check": check_run(result, args.invariant),
    }
    print(json.dumps(payload, indent=2))
    if args.assert_same_signature and not same:
        return 2
    return 0 if same else 2


def cmd_shrink(args: argparse.Namespace) -> int:
    payload = shrink_failing_inbox(seed=args.seed, invariant_id=args.invariant, chaos=_parse_chaos(args.chaos))
    out = Path(args.out)
    _write_json(out, payload)
    print(json.dumps({"out": str(out), "shrunk": payload.get("shrunk"), "minimized_sends": payload.get("minimized_sends")}, indent=2))
    return 0 if payload.get("shrunk") else 2


def cmd_lint(args: argparse.Namespace) -> int:
    findings = lint_file(args.path)
    print(json.dumps({"path": args.path, "findings": findings, "ok": len(findings) == 0}, indent=2))
    return 0 if not findings else 2


def cmd_version(_: argparse.Namespace) -> int:
    print(__version__)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="chronoforge",
        description="DUP ChronoForge — deterministic agent-stack simulator (not PASS / not soak).",
    )
    p.add_argument("--version", action="store_true", help="print version")
    sub = p.add_subparsers(dest="cmd")

    run = sub.add_parser("run", help="run built-in inbox agent or scenario JSON")
    run.add_argument("--seed", default="42")
    run.add_argument("--out", default="runs/demo")
    run.add_argument("--cassette", default="")
    run.add_argument("--replay-cassette", action="store_true")
    run.add_argument("--chaos", default="")
    run.add_argument("--steps", type=int, default=500)
    run.add_argument("--buggy", action="store_true", help="enable double-send mutant")
    run.add_argument("--invariant", default="no_double_send")
    run.add_argument("--scenario", default="")
    run.set_defaults(func=cmd_run)

    rep = sub.add_parser("replay", help="replay a saved run and compare trace_hash")
    rep.add_argument("run", help="run dir or trace.json")
    rep.add_argument("--seed", default=None)
    rep.add_argument("--cassette", default="")
    rep.add_argument("--buggy", action="store_true")
    rep.add_argument("--invariant", default="no_double_send")
    rep.add_argument("--assert-same-signature", action="store_true")
    rep.set_defaults(func=cmd_replay)

    sh = sub.add_parser("shrink", help="shrink a failing mutant to minimal sends")
    sh.add_argument("--seed", default="42")
    sh.add_argument("--invariant", default="no_double_send")
    sh.add_argument("--chaos", default="")
    sh.add_argument("--out", default="runs/demo.min.json")
    sh.set_defaults(func=cmd_shrink)

    li = sub.add_parser("lint", help="determinism lint on an agent source file")
    li.add_argument("path")
    li.set_defaults(func=cmd_lint)

    ver = sub.add_parser("version", help="print version")
    ver.set_defaults(func=cmd_version)
    return p


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "version", False) and not getattr(args, "cmd", None):
        print(__version__)
        return 0
    if not getattr(args, "cmd", None):
        parser.print_help()
        return 2
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
