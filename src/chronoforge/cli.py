"""ChronoForge CLI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from chronoforge import __version__
from chronoforge.accel import backend_info
from chronoforge.boundary import lint_file
from chronoforge.bundle import read_bundle, verify_bundle, write_bundle
from chronoforge.cassette import Cassette
from chronoforge.doctor import doctor_inbox
from chronoforge.drift import classify_fingerprint, classify_trace
from chronoforge.egress import EgressPolicy, NetMode, OfflineGuard, parse_net_mode
import chronoforge.exit_codes as XC
from chronoforge.explain import explain_bundle, explain_check, explain_doctor
from chronoforge.explore import explore_seeds
from chronoforge.fingerprint import build_fingerprint
from chronoforge.guard import doctor_determinism
from chronoforge.harness import check_run, run_inbox_agent, run_scenario_file, shrink_failing_inbox
from chronoforge.honesty import honesty_report, honesty_text
from chronoforge.init_project import init_dir
from chronoforge.ndjson import print_ndjson
from chronoforge.report_html import write_honesty_html
from chronoforge.trace import TraceLog


def _configure_stdio() -> None:
    """Windows consoles / PyInstaller often default to cp125x — avoid UnicodeEncodeError on ≠."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except Exception:
            pass


def _safe_print(text: str) -> None:
    try:
        print(text)
    except UnicodeEncodeError:
        enc = getattr(sys.stdout, "encoding", None) or "utf-8"
        sys.stdout.buffer.write((text + "\n").encode(enc, errors="replace"))


def _emit(args: argparse.Namespace, payload: dict[str, Any], *, exit_code: int | None = None) -> None:
    body = dict(payload)
    if exit_code is not None and "next_steps" not in body:
        from chronoforge.nextstep import next_steps

        body["next_steps"] = next_steps(
            exit_code,
            context={
                "out": body.get("out") or body.get("path"),
                "case_id": body.get("case_id"),
                "code": body.get("code"),
            },
        )
    if getattr(args, "format", "json") == "ndjson":
        print_ndjson(body)
    else:
        _safe_print(json.dumps(body, indent=2, ensure_ascii=False))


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


def _save_trace(result: dict[str, Any], out_dir: Path) -> TraceLog:
    tr = TraceLog()
    for ev in result["events"]:
        kind = ev.get("kind") or "event"
        fields = {k: v for k, v in ev.items() if k not in ("i", "kind")}
        tr.emit(kind, **fields)
    tr.save(out_dir / "trace.json")
    return tr


def _policy_from_args(args: argparse.Namespace) -> EgressPolicy:
    mode = parse_net_mode(getattr(args, "net", None))
    allow = [x.strip() for x in (getattr(args, "egress_allow", "") or "").split(",") if x.strip()]
    deny = [x.strip() for x in (getattr(args, "egress_deny", "") or "").split(",") if x.strip()]
    cassette = getattr(args, "egress_cassette", "") or ""
    if mode == NetMode.HYBRID and not allow:
        raise SystemExit("hybrid net requires --egress-allow=host1,host2 (fail-closed)")
    if mode == NetMode.HYBRID and not cassette:
        raise SystemExit("hybrid net requires --egress-cassette=PATH (fail-closed)")
    return EgressPolicy(
        mode=mode,
        allowlist=allow,
        denylist=deny,
        cassette_path=Path(cassette) if cassette else None,
    )


def cmd_run(args: argparse.Namespace) -> int:
    policy = _policy_from_args(args)
    chaos = _parse_chaos(args.chaos)
    cas = Cassette(mode="record")
    if args.cassette and Path(args.cassette).exists() and args.replay_cassette:
        cas = Cassette(args.cassette, mode="strict")
    scenario = args.scenario or None
    guard = OfflineGuard()
    if policy.mode in (NetMode.LOCAL, NetMode.REPLAY):
        guard.enable()
    try:
        if scenario:
            result = run_scenario_file(scenario, seed=args.seed)
        else:
            result = run_inbox_agent(
                seed=args.seed,
                cassette=cas,
                chaos=chaos,
                buggy_double_send=bool(args.buggy),
                max_steps=args.steps,
            )
    finally:
        guard.disable()
    if args.cassette and cas.mode == "record":
        cas.save(args.cassette)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    _save_trace(result, out_dir)
    check = check_run(result, args.invariant)
    fp = build_fingerprint(
        agent_paths=[Path("examples/inbox_agent.py")] if Path("examples/inbox_agent.py").exists() else [],
        scenario_path=scenario,
    )
    if result.get("choices"):
        _write_json(out_dir / "choices.json", {"schema": "dup.chronoforge.choice_log/1", "choices": result["choices"]})
    _write_json(
        out_dir / "run.json",
        {k: v for k, v in result.items() if k != "events"}
        | {
            "seed": args.seed,
            "fingerprint": fp,
            "net": policy.mode.value,
            "policy_hash": policy.policy_hash(),
            "offline_blocks": guard.blocks,
        },
    )
    _write_json(out_dir / "check.json", check)
    write_bundle(
        out_dir,
        seed=args.seed,
        result=result,
        check=check,
        fingerprint=fp,
        scenario=scenario,
        chaos=chaos,
        buggy_double_send=bool(args.buggy),
    )
    from chronoforge.cases import register_case

    rec = register_case(
        seed=args.seed,
        buggy=bool(args.buggy),
        trace_hash=result.get("trace_hash"),
        out=str(out_dir),
    )
    payload = {
        "trace_hash": result["trace_hash"],
        "check": check,
        "out": str(out_dir),
        "net": policy.mode.value,
        "case_id": rec["case_id"],
        "egress": {"mode": policy.mode.value},
        "ready": False,
    }
    if args.explain:
        payload["explain"] = explain_check(check, lang=args.lang)
    if getattr(args, "strict", False) and (check.get("vacuity") or {}).get("any_vacuous"):
        _emit(args, payload | {"strict_vacuous": True})
        return XC.VACUOUS
    _emit(args, payload)
    if not check["ok"]:
        return XC.COUNTEREXAMPLE if check.get("witness") else XC.GENERIC_FAIL
    return XC.NO_COUNTEREXAMPLE


def cmd_replay(args: argparse.Namespace) -> int:
    run_path = Path(args.run)
    bundle_path = run_path / "bundle.json" if run_path.is_dir() else run_path
    bundle = None
    if bundle_path.exists() and bundle_path.name.endswith(".json"):
        try:
            bundle = read_bundle(bundle_path if bundle_path.name == "bundle.json" or run_path.suffix == ".json" else run_path)
        except Exception:
            bundle = None
    if run_path.is_dir() and (run_path / "bundle.json").exists():
        bundle = read_bundle(run_path)

    seed: Any = args.seed
    buggy = bool(args.buggy)
    chaos: dict[str, float] = _parse_chaos(args.chaos)
    if bundle:
        seed = seed if seed is not None else bundle.get("seed", 42)
        buggy = buggy or bool(bundle.get("buggy_double_send"))
        chaos = chaos or dict(bundle.get("chaos") or {})
        fp_issues = verify_bundle(bundle, actual_fp=build_fingerprint())
        if args.ci and not fp_issues["ok"] and any("chronoforge_version" in i for i in fp_issues["issues"]):
            print(json.dumps({"ok": False, "fingerprint": fp_issues}, indent=2))
            return 2

    if seed is None:
        meta_path = (run_path if run_path.is_dir() else run_path.parent) / "run.json"
        if meta_path.exists():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            seed = meta.get("seed") or (meta.get("summary") or {}).get("seed", 42)
        else:
            seed = 42

    cas = Cassette(args.cassette, mode="strict") if args.cassette and Path(args.cassette).exists() else Cassette(mode="record")
    result = run_inbox_agent(seed=seed, cassette=cas, chaos=chaos, buggy_double_send=buggy)
    check = check_run(result, args.invariant)
    expected_hash = None
    if bundle:
        expected_hash = bundle.get("trace_hash")
    elif run_path.is_dir() and (run_path / "trace.json").exists():
        expected_hash = TraceLog.load(run_path / "trace.json").trace_hash()

    same = expected_hash is None or result["trace_hash"] == expected_hash
    drift = classify_trace(expected_hash, result["trace_hash"])
    fp_drift = None
    if bundle:
        fp_drift = classify_fingerprint(bundle.get("fingerprint") or {}, build_fingerprint())
    payload = {
        "same_trace_hash": same,
        "expected": expected_hash,
        "got": result["trace_hash"],
        "check": check,
        "drift": drift,
        "fingerprint_drift": fp_drift,
        "ready": False,
    }
    _emit(args, payload)
    if not same:
        return XC.REPLAY_DRIFT
    return XC.NO_COUNTEREXAMPLE


def cmd_shrink(args: argparse.Namespace) -> int:
    payload = shrink_failing_inbox(
        seed=args.seed,
        invariant_id=args.invariant,
        chaos=_parse_chaos(args.chaos),
        by=getattr(args, "by", "send") or "send",
        verify=bool(getattr(args, "verify", False)),
    )
    out = Path(args.out)
    _write_json(out, payload)
    summary = {
        "out": str(out),
        "by": payload.get("by"),
        "shrunk": payload.get("shrunk"),
        "verified": payload.get("verified"),
        "vacuous": payload.get("vacuous"),
        "vacuity": payload.get("vacuity"),
        "diff": payload.get("diff"),
        "minimized_sends": payload.get("minimized_sends"),
        "minimized": payload.get("minimized"),
        "failure_id": payload.get("failure_id"),
        "shrink_hash": payload.get("shrink_hash"),
        "ready": False,
    }
    _emit(args, summary)
    if getattr(args, "verify", False) and payload.get("vacuous"):
        return XC.VACUOUS
    if getattr(args, "verify", False) and payload.get("shrunk") and not payload.get("verified"):
        return XC.SHRINK_NOT_REPRODUCIBLE
    if payload.get("shrunk") and payload.get("verified"):
        return XC.COUNTEREXAMPLE
    return XC.NO_COUNTEREXAMPLE if payload.get("shrunk") else XC.GENERIC_FAIL


def cmd_lint(args: argparse.Namespace) -> int:
    findings = lint_file(args.path)
    print(json.dumps({"path": args.path, "findings": findings, "ok": len(findings) == 0, "ready": False}, indent=2))
    return 0 if not findings else 2


def cmd_doctor(args: argparse.Namespace) -> int:
    if getattr(args, "determinism", False):
        report = doctor_determinism()
        report["accel"] = backend_info()
        _emit(args, report)
        if getattr(args, "strict", False) and report.get("guard", {}).get("env_warnings"):
            return XC.ENVELOPE_VIOLATION
        return XC.NO_COUNTEREXAMPLE
    report = doctor_inbox(
        seed=args.seed,
        chaos=_parse_chaos(args.chaos),
        buggy_double_send=bool(args.buggy),
    )
    report["explain"] = explain_doctor(report, lang=args.lang)
    report["accel"] = backend_info()
    report["determinism"] = doctor_determinism()
    _emit(args, report)
    return XC.NO_COUNTEREXAMPLE if report.get("ok") else XC.GENERIC_FAIL


def cmd_console(args: argparse.Namespace) -> int:
    lang = str(getattr(args, "lang", "en") or "en")
    path = write_honesty_html(args.out, lang=lang)
    _emit(args, {"html": str(path), "lang": lang, "ready": False})
    return XC.NO_COUNTEREXAMPLE


def cmd_init(args: argparse.Namespace) -> int:
    info = init_dir(
        args.dir,
        force=bool(getattr(args, "force", False)),
        backup=not bool(getattr(args, "no_backup", False)),
    )
    _emit(args, info | {"ready": False})
    return XC.NO_COUNTEREXAMPLE


def cmd_verify_bundle(args: argparse.Namespace) -> int:
    try:
        bundle = read_bundle(args.path)
    except ValueError as exc:
        msg = str(exc)
        _emit(args, {"ok": False, "error": msg, "ready": False})
        if "schema" in msg:
            return XC.BUNDLE_SCHEMA_UNSUPPORTED
        return XC.BUNDLE_TAMPERED
    actual = build_fingerprint()
    ver = verify_bundle(bundle, actual_fp=actual)
    drift = classify_fingerprint(bundle.get("fingerprint") or {}, actual)
    payload = {"verify": ver, "drift": drift, "ready": False}
    _emit(args, payload)
    if any("schema_version" in i for i in (ver.get("issues") or [])):
        return XC.BUNDLE_SCHEMA_UNSUPPORTED
    if not ver.get("ok") or (drift.get("code") and getattr(args, "strict", False)):
        return XC.BUNDLE_TAMPERED
    return XC.NO_COUNTEREXAMPLE


def cmd_import_blackbox(args: argparse.Namespace) -> int:
    from chronoforge.blackbox_import import import_blackbox

    payload = import_blackbox(
        artifact=args.artifact,
        ref=args.ref,
        out=args.out,
        commit=bool(args.commit),
    )
    _emit(args, payload)
    return 0 if payload.get("ok") else XC.GENERIC_FAIL


def cmd_repro(args: argparse.Namespace) -> int:
    """One-command replay from a bundle / run dir (ProofPack-class UX)."""
    from chronoforge.cases import load_case, register_case
    from chronoforge.repro import repro_bundle

    path = args.path
    case_id = getattr(args, "case_id", None)
    if case_id and not path:
        case = load_case(str(case_id))
        path = case.get("out")
        if not path:
            raise SystemExit(f"case {case_id} has no out path")
    if not path:
        raise SystemExit("repro requires path or --case-id")
    payload, code = repro_bundle(
        path,
        invariant_id=args.invariant,
        emit_env=bool(getattr(args, "emit_env", False)),
        dry_run=bool(getattr(args, "dry_run", False)),
        repeat=int(getattr(args, "repeat", 1) or 1),
        emit_script=bool(getattr(args, "emit_script", False)),
    )
    if not bool(getattr(args, "dry_run", False)):
        rec = register_case(
            seed=payload.get("seed"),
            buggy=bool(payload.get("buggy_double_send")),
            trace_hash=payload.get("got") or payload.get("expected"),
            out=str(path),
        )
        payload["case_id"] = rec["case_id"]
    elif case_id:
        payload["case_id"] = case_id
    _emit(args, payload, exit_code=int(code))
    return int(code)


def cmd_case_pin(args: argparse.Namespace) -> int:
    from chronoforge.pins import pin_case

    rec = pin_case(args.case_id, expect=args.expect)
    _emit(args, rec, exit_code=XC.NO_COUNTEREXAMPLE)
    return XC.NO_COUNTEREXAMPLE


def cmd_case_check(args: argparse.Namespace) -> int:
    from chronoforge.pins import check_all_pins

    report = check_all_pins()
    code = XC.NO_COUNTEREXAMPLE if report.get("ok") else XC.PIN_VIOLATION
    _emit(args, report, exit_code=code)
    return code


def cmd_history_check(args: argparse.Namespace) -> int:
    from chronoforge.history_check import check_history

    report = check_history(args.path, model=getattr(args, "model", None))
    if report.get("code") == "unsupported_model":
        code = XC.USAGE_CONFIG
    elif report.get("verdict") == "unknown":
        code = XC.HISTORY_UNKNOWN
    elif report.get("verdict") == "anomaly" or (
        report.get("anomalies") and not report.get("ok")
    ):
        code = XC.HISTORY_ANOMALY
    elif report.get("vacuous") and not report.get("anomalies"):
        code = XC.VACUOUS
    elif report.get("ok"):
        code = XC.NO_COUNTEREXAMPLE
    else:
        code = XC.HISTORY_ANOMALY
    _emit(args, report, exit_code=code)
    return code


def cmd_controls(args: argparse.Namespace) -> int:
    from chronoforge.controls import run_controls

    report = run_controls()
    code = XC.NO_COUNTEREXAMPLE if report.get("ok") else XC.CONTROL_FAIL
    _emit(args, report, exit_code=code)
    return code


def cmd_glossary(args: argparse.Namespace) -> int:
    from chronoforge.glossary import lookup

    report = lookup(getattr(args, "term", None) or "")
    code = XC.NO_COUNTEREXAMPLE if report.get("ok") else XC.USAGE_CONFIG
    _emit(args, report, exit_code=code)
    return code


def cmd_explain_code(args: argparse.Namespace) -> int:
    from chronoforge.glossary import explain_exit

    report = explain_exit(str(args.code))
    code = XC.NO_COUNTEREXAMPLE if report.get("ok") else XC.USAGE_CONFIG
    _emit(args, report, exit_code=code)
    return code


def cmd_failpoint_order(args: argparse.Namespace) -> int:
    from chronoforge.failpoint_dsl import check_order, parse_order_program

    prog_text = Path(args.program).read_text(encoding="utf-8") if Path(args.program).is_file() else args.program
    if getattr(args, "parse_only", False):
        report = parse_order_program(prog_text)
        code = XC.NO_COUNTEREXAMPLE if report.get("ok") else XC.USAGE_CONFIG
    else:
        events = json.loads(Path(args.events).read_text(encoding="utf-8"))
        if isinstance(events, dict):
            events = events.get("events") or events.get("log") or []
        report = check_order(prog_text, list(events))
        if report.get("code") == "dsl_parse":
            code = XC.USAGE_CONFIG
        else:
            code = XC.NO_COUNTEREXAMPLE if report.get("ok") else XC.GENERIC_FAIL
    _emit(args, report, exit_code=code)
    return code


def cmd_fork(args: argparse.Namespace) -> int:
    from chronoforge.fork import fork_from_run

    plan = fork_from_run(
        args.run,
        at=int(args.at),
        choose=args.choose,
        max_depth=int(getattr(args, "max_depth", 64)),
        max_branches=int(getattr(args, "max_branches", 8)),
        branch_index=int(getattr(args, "branch_index", 0)),
    )
    if plan.get("ok"):
        code = XC.NO_COUNTEREXAMPLE
    elif str(plan.get("code") or "").startswith("fork_cap"):
        code = XC.CAP_EXCEEDED
    else:
        code = XC.FORK_INVALID
    _emit(args, plan, exit_code=code)
    return code


def cmd_quickstart(args: argparse.Namespace) -> int:
    """Five-minute offline demo for newcomers (post-PyPI path)."""
    from chronoforge.bundle import write_bundle
    from chronoforge.contracts import gap_status_rows
    from chronoforge.envelope import capture_envelope
    from chronoforge.harness import run_inbox_agent
    from chronoforge.history_check import history_coverage

    out = Path(getattr(args, "out", "") or (Path.cwd() / "cf_quickstart"))
    out.mkdir(parents=True, exist_ok=True)
    env = capture_envelope(cwd=str(out))
    result = run_inbox_agent(seed=7, buggy_double_send=True)
    check = {"ok": False, "invariant": "no_double_send", "demo": True}
    write_bundle(out, seed=7, result=result, check=check, buggy_double_send=True)
    report = {
        "schema": "dup.chronoforge.quickstart/1",
        "ok": True,
        "out": str(out),
        "seed": 7,
        "trace_hash": result.get("trace_hash"),
        "envelope_hash": env.get("envelope_hash"),
        "demo_verdict_scope": "inbox buggy_double_send seed=7, worlds=1",
        "history_coverage": history_coverage(),
        "open_or_lite_gaps": [r["id"] for r in gap_status_rows() if r["status"] in ("open", "lite")],
        "next_steps": [
            "chronoforge doctor --determinism",
            f"chronoforge verify-bundle {out}",
            "chronoforge honesty --json",
            "chronoforge shrink --seed 7 --by send --verify",
        ],
        "ready": False,
        "honesty": (
            "Quickstart demo is a witness under envelope_v1 lite — not PASS / not soak. "
            "ready stays false."
        ),
    }
    _emit(args, report, exit_code=XC.NO_COUNTEREXAMPLE)
    return XC.NO_COUNTEREXAMPLE


def cmd_history_coverage(args: argparse.Namespace) -> int:
    from chronoforge.history_check import history_coverage

    report = history_coverage()
    _emit(args, report, exit_code=XC.NO_COUNTEREXAMPLE)
    return XC.NO_COUNTEREXAMPLE


def cmd_disk_sim(args: argparse.Namespace) -> int:
    from chronoforge.disk_sim import run_crash_reopen_scenario

    writes_raw = getattr(args, "writes", "") or "0:durable-demo"
    writes: list[tuple[int, bytes]] = []
    for part in writes_raw.split(","):
        part = part.strip()
        if not part:
            continue
        if ":" not in part:
            raise SystemExit(f"bad --writes fragment (need sector:bytes): {part}")
        sec_s, data_s = part.split(":", 1)
        writes.append((int(sec_s), data_s.encode("utf-8")))
    if not writes:
        writes = [(0, b"durable-demo")]
    report = run_crash_reopen_scenario(
        writes=writes,
        flush_before_crash=bool(getattr(args, "flush", True)),
        mode=str(getattr(args, "crash_mode", "drop_pending") or "drop_pending"),
        torn_keep_prefix=getattr(args, "torn_prefix", None),
    )
    code = XC.NO_COUNTEREXAMPLE if report.get("ok") else XC.COUNTEREXAMPLE
    _emit(args, report, exit_code=code)
    return code


def cmd_evidence_pack(args: argparse.Namespace) -> int:
    from chronoforge.evidence_tar import pack_evidence_tar

    report = pack_evidence_tar(args.run_dir, out=getattr(args, "out", None) or None)
    if report.get("ok"):
        code = XC.NO_COUNTEREXAMPLE
    elif report.get("code") == "secret_hit":
        code = XC.SECRET_HIT
    else:
        code = XC.GENERIC_FAIL
    _emit(args, report, exit_code=code)
    return code


def cmd_evidence_verify(args: argparse.Namespace) -> int:
    from chronoforge.evidence_tar import verify_evidence_tar

    report = verify_evidence_tar(args.path)
    if report.get("ok"):
        code = XC.NO_COUNTEREXAMPLE
    elif report.get("code") == "missing":
        code = XC.USAGE_CONFIG
    else:
        code = XC.BUNDLE_TAMPERED
    _emit(args, report, exit_code=code)
    return code


def cmd_egress_pin(args: argparse.Namespace) -> int:
    from chronoforge.egress import compare_pin_maps, pin_host

    pinned_path = getattr(args, "pinned", "") or ""
    pinned: dict[str, list[str]] = {}
    if pinned_path:
        raw = json.loads(Path(pinned_path).read_text(encoding="utf-8"))
        if isinstance(raw, dict) and "pin_map" in raw:
            pinned = {str(k): list(v) for k, v in (raw.get("pin_map") or {}).items()}
        elif isinstance(raw, dict):
            pinned = {str(k): list(v) for k, v in raw.items() if isinstance(v, list)}
    host = str(args.host)
    if getattr(args, "compare_only", False) and pinned_path:
        # offline: compare file vs --actual JSON
        actual_path = getattr(args, "actual", "") or ""
        if not actual_path:
            raise SystemExit("--compare-only requires --actual=pin_map.json")
        actual_raw = json.loads(Path(actual_path).read_text(encoding="utf-8"))
        actual = actual_raw.get("pin_map") if "pin_map" in actual_raw else actual_raw
        report = compare_pin_maps(pinned, {str(k): list(v) for k, v in actual.items()})
    else:
        report = pin_host(host, pinned=pinned or None, resolve=not bool(getattr(args, "no_resolve", False)))
        if report.get("pin_map") and getattr(args, "out", ""):
            out = Path(args.out)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(
                json.dumps(
                    {"schema": "dup.chronoforge.egress_pin/1", "pin_map": report["pin_map"], "ready": False},
                    indent=2,
                    ensure_ascii=False,
                )
                + "\n",
                encoding="utf-8",
            )
            report["out"] = str(out)
    code = XC.NO_COUNTEREXAMPLE if report.get("ok") else XC.POLICY_EGRESS
    _emit(args, report, exit_code=code)
    return code


def cmd_cassette_validate(args: argparse.Namespace) -> int:
    from chronoforge.cassette import validate_cassette_file

    report = validate_cassette_file(
        args.path, strict_schema=bool(getattr(args, "strict_schema", False))
    )
    _emit(args, report)
    if report.get("warnings") and not report.get("ok"):
        pass
    if not report.get("ok"):
        if any("schema" in i for i in (report.get("issues") or [])):
            return XC.SCHEMA_MISMATCH
        return XC.CASSETTE_INVALID
    return XC.NO_COUNTEREXAMPLE


def cmd_bundle(args: argparse.Namespace) -> int:
    run_dir = Path(args.run_dir)
    run_meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8")) if (run_dir / "run.json").exists() else {}
    check = json.loads((run_dir / "check.json").read_text(encoding="utf-8")) if (run_dir / "check.json").exists() else {"ok": None}
    result = {
        "trace_hash": run_meta.get("trace_hash")
        or (TraceLog.load(run_dir / "trace.json").trace_hash() if (run_dir / "trace.json").exists() else None),
        "summary": run_meta.get("summary"),
        "faults": run_meta.get("faults"),
        "cassette_stats": run_meta.get("cassette_stats"),
    }
    path = write_bundle(
        run_dir,
        seed=run_meta.get("seed", args.seed),
        result=result,
        check=check,
        fingerprint=run_meta.get("fingerprint") or build_fingerprint(),
        buggy_double_send=bool(run_meta.get("buggy_double_send")),
        chaos=run_meta.get("chaos") or {},
    )
    print(json.dumps({"bundle": str(path), "ready": False}, indent=2))
    return 0


def cmd_explain(args: argparse.Namespace) -> int:
    target = Path(args.target)
    if target.is_dir() or target.name == "bundle.json" or (target.suffix == ".json" and "bundle" in target.name):
        bundle = read_bundle(target)
        text = explain_bundle(bundle, lang=args.lang)
    elif target.name == "check.json" or target.suffix == ".json":
        data = json.loads(target.read_text(encoding="utf-8"))
        if "first_divergence" in data or "trace_hash_a" in data:
            text = explain_doctor(data, lang=args.lang)
        else:
            text = explain_check(data, lang=args.lang)
    else:
        text = f"unknown target: {target}"
    print(text)
    return 0


def cmd_explore(args: argparse.Namespace) -> int:
    if getattr(args, "plan", False):
        from chronoforge.plan import build_explore_plan

        plan = build_explore_plan(
            seed_start=int(args.seed) if str(args.seed).isdigit() else 0,
            budget_steps=int(getattr(args, "budget_steps", None) or 1000),
            invariant=args.invariant,
            buggy=bool(args.buggy),
        )
        _emit(args, plan, exit_code=XC.PLAN_ONLY)
        return XC.PLAN_ONLY
    budget = getattr(args, "budget_steps", None)
    report = explore_seeds(
        base_seed=args.seed,
        count=args.count,
        budget_steps=int(budget) if budget is not None else None,
        until_fail=not args.all,
        chaos=_parse_chaos(args.chaos),
        buggy_double_send=bool(args.buggy),
        invariant_id=args.invariant,
    )
    if report.get("failing") and args.out:
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        failing = report["failing"]
        _write_json(out / "explore_hit.json", {k: v for k, v in failing.items() if k != "events"})
        if failing.get("events"):
            tr = TraceLog()
            for ev in failing["events"]:
                tr.emit(ev.get("kind") or "event", **{k: v for k, v in ev.items() if k not in ("i", "kind")})
            tr.save(out / "trace.json")
            write_bundle(
                out,
                seed=failing.get("seed"),
                result={"trace_hash": failing.get("trace_hash"), "summary": (failing.get("result") or {}).get("summary")},
                check=failing.get("check") or {},
                fingerprint=build_fingerprint(),
                chaos=_parse_chaos(args.chaos),
                buggy_double_send=bool(args.buggy),
            )
    out_report = {k: v for k, v in report.items() if k != "failing"}
    if report.get("failing"):
        out_report["failing"] = {k: v for k, v in report["failing"].items() if k != "events"}
    else:
        out_report["failing"] = None
    print(json.dumps(out_report, indent=2, ensure_ascii=False))
    if report.get("found_failure"):
        return XC.COUNTEREXAMPLE if args.ci else XC.NO_COUNTEREXAMPLE
    if report.get("budget_exhausted"):
        return XC.BUDGET_EXHAUSTED
    if args.ci and args.buggy:
        return XC.GENERIC_FAIL
    return XC.NO_COUNTEREXAMPLE


def cmd_honesty(args: argparse.Namespace) -> int:
    if args.json:
        print(json.dumps(honesty_report(), indent=2, ensure_ascii=False))
    else:
        print(honesty_text(lang=args.lang))
    return 0


def cmd_version(_: argparse.Namespace) -> int:
    print(__version__)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="chronoforge",
        description=(
            "DUP ChronoForge — deterministic agent-stack simulator "
            "(not PASS / not soak). Rust accel = experimental skeleton, not default. "
            "Install: pip/uvx · ./install.sh (Linux/mac) · install.bat / exe+zip (Windows) — docs/INSTALL.md."
        ),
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
    run.add_argument("--explain", action="store_true")
    run.add_argument("--lang", default="en", choices=["en", "ru"])
    run.add_argument("--net", default="local", help="local|hybrid|replay (default local)")
    run.add_argument("--egress-allow", default="", help="comma hosts for hybrid")
    run.add_argument("--egress-deny", default="", help="comma deny hosts")
    run.add_argument("--egress-cassette", default="", help="egress cassette path (hybrid)")
    run.add_argument("--format", default="json", choices=["json", "ndjson"])
    run.add_argument("--strict", action="store_true")
    run.set_defaults(func=cmd_run)

    rep = sub.add_parser("replay", help="replay from run dir / bundle.json")
    rep.add_argument("run", help="run dir or bundle.json")
    rep.add_argument("--seed", default=None)
    rep.add_argument("--cassette", default="")
    rep.add_argument("--chaos", default="")
    rep.add_argument("--buggy", action="store_true")
    rep.add_argument("--invariant", default="no_double_send")
    rep.add_argument("--assert-same-signature", action="store_true")
    rep.add_argument("--ci", action="store_true")
    rep.add_argument("--format", default="json", choices=["json", "ndjson"])
    rep.add_argument("--strict", action="store_true")
    rep.set_defaults(func=cmd_replay)

    sh = sub.add_parser("shrink", help="shrink a failing mutant (send or choice)")
    sh.add_argument("--seed", default="42")
    sh.add_argument("--invariant", default="no_double_send")
    sh.add_argument("--chaos", default="")
    sh.add_argument("--by", default="send", choices=["send", "choice"])
    sh.add_argument("--verify", action="store_true", help="re-exec and require same failure signature")
    sh.add_argument("--out", default="runs/demo.min.json")
    sh.add_argument("--format", default="json", choices=["json", "ndjson"])
    sh.set_defaults(func=cmd_shrink)

    li = sub.add_parser("lint", help="determinism lint on an agent source file")
    li.add_argument("path")
    li.set_defaults(func=cmd_lint)

    doc = sub.add_parser("doctor", help="dual-run determinism check")
    doc.add_argument("--seed", default="42")
    doc.add_argument("--chaos", default="")
    doc.add_argument("--buggy", action="store_true")
    doc.add_argument("--ci", action="store_true")
    doc.add_argument("--determinism", action="store_true", help="env / envelope snapshot")
    doc.add_argument("--strict", action="store_true")
    doc.add_argument("--format", default="json", choices=["json", "ndjson"])
    doc.add_argument("--lang", default="en", choices=["en", "ru"])
    doc.set_defaults(func=cmd_doctor)

    bun = sub.add_parser("bundle", help="(re)write bundle.json for a run dir")
    bun.add_argument("run_dir")
    bun.add_argument("--seed", default="42")
    bun.set_defaults(func=cmd_bundle)

    ex = sub.add_parser("explain", help="plain-language explanation of check/doctor/bundle")
    ex.add_argument("target")
    ex.add_argument("--lang", default="en", choices=["en", "ru"])
    ex.set_defaults(func=cmd_explain)

    exp = sub.add_parser("explore", help="search seed space until first failure")
    exp.add_argument("--seed", default="1", help="base seed (recorded in report)")
    exp.add_argument("--count", type=int, default=50, help="alias of --budget-steps")
    exp.add_argument("--budget-steps", type=int, default=None, help="max derived seeds to try")
    exp.add_argument("--all", action="store_true", help="do not stop at first failure")
    exp.add_argument("--chaos", default="")
    exp.add_argument("--buggy", action="store_true")
    exp.add_argument("--invariant", default="no_double_send")
    exp.add_argument("--out", default="")
    exp.add_argument("--ci", action="store_true")
    exp.add_argument("--plan", action="store_true", help="print plan_v1 JSON only (exit 45)")
    exp.add_argument("--format", default="json", choices=["json", "ndjson"])
    exp.set_defaults(func=cmd_explore)

    case = sub.add_parser("case", help="regression pins for case_id")
    case_sub = case.add_subparsers(dest="case_cmd")
    cpin = case_sub.add_parser("pin", help="pin expect fail|pass for a case_id")
    cpin.add_argument("case_id")
    cpin.add_argument("--expect", required=True, choices=["fail", "pass"])
    cpin.add_argument("--format", default="json", choices=["json", "ndjson"])
    cpin.set_defaults(func=cmd_case_pin)
    cchk = case_sub.add_parser("check", help="re-run all pins (exit 44 on violation)")
    cchk.add_argument("--format", default="json", choices=["json", "ndjson"])
    cchk.set_defaults(func=cmd_case_check)

    hc = sub.add_parser("history-check", help="Elle-lite history anomalies (not PASS)")
    hc.add_argument("path", help="JSON history file (ops list or {model,ops})")
    hc.add_argument(
        "--model",
        default=None,
        choices=["list-append", "rw-register", "cas-register", "dsg-g0", "g0"],
        help="override model (default from file or list-append)",
    )
    hc.add_argument("--format", default="json", choices=["json", "ndjson"])
    hc.set_defaults(func=cmd_history_check)

    fk = sub.add_parser("fork", help="fork-lite plan from choices prefix (not executed)")
    fk.add_argument("run", help="run directory with choices.json / bundle.json")
    fk.add_argument("--at", type=int, required=True, help="prefix length / fork index")
    fk.add_argument("--choose", required=True, help="branch choice value")
    fk.add_argument("--max-depth", type=int, default=64, help="caps lite: max fork depth")
    fk.add_argument("--max-branches", type=int, default=8, help="caps lite: max branch index")
    fk.add_argument("--branch-index", type=int, default=0, help="current branch slot (0-based)")
    fk.add_argument("--format", default="json", choices=["json", "ndjson"])
    fk.set_defaults(func=cmd_fork)

    qs = sub.add_parser("quickstart", help="5-minute offline demo (newcomers after pip install)")
    qs.add_argument("--out", default="./cf_quickstart", help="demo run directory")
    qs.add_argument("--format", default="json", choices=["json", "ndjson"])
    qs.set_defaults(func=cmd_quickstart)

    hc_cov = sub.add_parser(
        "history-coverage",
        help="print history model coverage table (implemented_lite vs absent)",
    )
    hc_cov.add_argument("--format", default="json", choices=["json", "ndjson"])
    hc_cov.set_defaults(func=cmd_history_coverage)

    dsk = sub.add_parser(
        "disk-sim",
        help="disk durability sim lite (write/flush/crash/reopen — not real fsync)",
    )
    dsk.add_argument(
        "--writes",
        default="0:durable-demo",
        help="comma sector:utf8payload (default 0:durable-demo)",
    )
    dsk.add_argument(
        "--flush",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="flush before crash (default true; --no-flush drops pending)",
    )
    dsk.add_argument(
        "--crash-mode",
        default="drop_pending",
        choices=["drop_pending", "torn"],
        help="drop_pending or torn (sector prefix; forbidden after --flush)",
    )
    dsk.add_argument(
        "--torn-prefix",
        type=int,
        default=None,
        help="bytes kept from new write on torn (default sector/2)",
    )
    dsk.add_argument("--format", default="json", choices=["json", "ndjson"])
    dsk.set_defaults(func=cmd_disk_sim)

    evp = sub.add_parser(
        "evidence-pack",
        help="deterministic evidence tar of a run dir (not binary ship / not PASS)",
    )
    evp.add_argument("run_dir", help="directory to pack")
    evp.add_argument("--out", default="", help="output .tar path (default <run_dir>/evidence.tar)")
    evp.add_argument("--format", default="json", choices=["json", "ndjson"])
    evp.set_defaults(func=cmd_evidence_pack)

    evv = sub.add_parser("evidence-verify", help="verify evidence tar hashes / fixed mtime")
    evv.add_argument("path", help="evidence.tar path")
    evv.add_argument("--format", default="json", choices=["json", "ndjson"])
    evv.set_defaults(func=cmd_evidence_verify)

    epin = sub.add_parser(
        "egress-pin",
        help="IP-at-connect pin lite (resolve/compare — not TLS pin / not sandbox)",
    )
    epin.add_argument("host", help="hostname to resolve or compare")
    epin.add_argument("--pinned", default="", help="existing pin_map JSON path")
    epin.add_argument("--out", default="", help="write new pin_map JSON")
    epin.add_argument(
        "--compare-only",
        action="store_true",
        help="offline compare --pinned vs --actual (no DNS)",
    )
    epin.add_argument("--actual", default="", help="actual pin_map JSON for --compare-only")
    epin.add_argument(
        "--no-resolve",
        action="store_true",
        help="skip DNS (record empty ips — tests only)",
    )
    epin.add_argument("--format", default="json", choices=["json", "ndjson"])
    epin.set_defaults(func=cmd_egress_pin)

    ctrl = sub.add_parser(
        "controls",
        help="run G0 positive/negative/unknown controls (detector must fire)",
    )
    ctrl.add_argument("--format", default="json", choices=["json", "ndjson"])
    ctrl.set_defaults(func=cmd_controls)

    gloss = sub.add_parser("glossary", help="lookup a ChronoForge term (newbie + specialist)")
    gloss.add_argument("term", nargs="?", default="", help="term or empty for status legend")
    gloss.add_argument("--format", default="json", choices=["json", "ndjson"])
    gloss.set_defaults(func=cmd_glossary)

    expc = sub.add_parser("explain-exit", help="explain an exit code (unknown≠ok)")
    expc.add_argument("code", help="integer exit code")
    expc.add_argument("--format", default="json", choices=["json", "ndjson"])
    expc.set_defaults(func=cmd_explain_code)

    fpo = sub.add_parser(
        "failpoint-order",
        help="parse/check failpoint order DSL lite (before/after/once/nth)",
    )
    fpo.add_argument("program", help="DSL text or path to program file")
    fpo.add_argument("--events", default="", help="JSON event log path (required unless --parse-only)")
    fpo.add_argument("--parse-only", action="store_true")
    fpo.add_argument("--format", default="json", choices=["json", "ndjson"])
    fpo.set_defaults(func=cmd_failpoint_order)

    hon = sub.add_parser("honesty", help="print honesty matrix")
    hon.add_argument("--json", action="store_true")
    hon.add_argument("--lang", default="en", choices=["en", "ru"])
    hon.set_defaults(func=cmd_honesty)

    con = sub.add_parser("console", help="write offline honesty.html")
    con.add_argument("--out", default="docs/honesty.html")
    con.add_argument("--lang", default="en", choices=["en", "ru"])
    con.add_argument("--format", default="json", choices=["json", "ndjson"])
    con.set_defaults(func=cmd_console)

    ini = sub.add_parser("init", help="scaffold scenario + chronoforge.toml for newcomers")
    ini.add_argument("--dir", default="./chronoforge-starter")
    ini.add_argument("--force", action="store_true", help="overwrite existing scaffold files")
    ini.add_argument("--no-backup", action="store_true", help="with --force, do not write .bak copies")
    ini.add_argument("--format", default="json", choices=["json", "ndjson"])
    ini.set_defaults(func=cmd_init)

    vb = sub.add_parser("verify-bundle", help="recheck bundle fingerprint")
    vb.add_argument("path")
    vb.add_argument("--strict", action="store_true")
    vb.add_argument("--format", default="json", choices=["json", "ndjson"])
    vb.set_defaults(func=cmd_verify_bundle)

    repro = sub.add_parser("repro", help="one-command replay from bundle.json / run dir")
    repro.add_argument("path", nargs="?", default=None, help="bundle.json or run directory")
    repro.add_argument("--case-id", default=None, help="resolve path from .chronoforge/cases/<id>.json")
    repro.add_argument("--invariant", default="no_double_send")
    repro.add_argument("--emit-env", action="store_true", help="include python/platform/version snapshot")
    repro.add_argument("--emit-script", action="store_true", help="include copy-paste repro one-liner")
    repro.add_argument("--dry-run", action="store_true", help="plan only (no execution)")
    repro.add_argument("--repeat", type=int, default=1, help="consecutive repros (1..5)")
    repro.add_argument("--format", default="json", choices=["json", "ndjson"])
    repro.set_defaults(func=cmd_repro)

    ibb = sub.add_parser(
        "import-blackbox",
        help="offline BlackBox artifact → ChronoForge provenance (sibling; no MCP merge)",
    )
    ibb.add_argument("--artifact", default=None, help="local JSON/JSONL path")
    ibb.add_argument("--ref", default=None, help="opaque blackbox_ref")
    ibb.add_argument("--out", default=None, help="output directory under runs/")
    ibb.add_argument(
        "--commit",
        action="store_true",
        help="write files (default is dry-run)",
    )
    ibb.add_argument("--format", default="json", choices=["json", "ndjson"])
    ibb.set_defaults(func=cmd_import_blackbox)

    cv = sub.add_parser("cassette-validate", help="structural cassette check (not PASS)")
    cv.add_argument("path")
    cv.add_argument(
        "--strict-schema",
        action="store_true",
        help="fail on schema / schema_version mismatch",
    )
    cv.add_argument("--format", default="json", choices=["json", "ndjson"])
    cv.set_defaults(func=cmd_cassette_validate)

    mcp = sub.add_parser("mcp", help="MCP stdio server (Cursor / Glama)")
    mcp.add_argument(
        "--selftest",
        action="store_true",
        help="initialize→tools/list→tools/call smoke (no Cursor)",
    )
    mcp.set_defaults(func=cmd_mcp)

    ver = sub.add_parser("version", help="print version")
    ver.set_defaults(func=cmd_version)
    return p


def cmd_mcp(args: argparse.Namespace) -> int:
    from chronoforge.mcp_server import run_stdio, selftest

    if getattr(args, "selftest", False):
        return int(selftest())
    return int(run_stdio())


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "version", False) and not getattr(args, "cmd", None):
        _safe_print(__version__)
        return 0
    if not getattr(args, "cmd", None):
        parser.print_help()
        return 2
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
