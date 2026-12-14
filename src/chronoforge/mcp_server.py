"""Minimal MCP stdio server — run / shrink_verify / verify_bundle / doctor / honesty.

JSON-RPC 2.0 over NDJSON stdin/stdout. ready=false always. Never PASS.
Default net=local (no live egress). Reject path traversal.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from typing import Any

from chronoforge import __version__
from chronoforge.accel import backend_info
from chronoforge.bundle import read_bundle, verify_bundle, write_bundle
from chronoforge.cassette import Cassette
from chronoforge.doctor import doctor_inbox
from chronoforge.drift import classify_fingerprint
from chronoforge.exit_codes import COUNTEREXAMPLE, NO_COUNTEREXAMPLE, SHRINK_NOT_REPRODUCIBLE
from chronoforge.fingerprint import build_fingerprint
from chronoforge.guard import doctor_determinism
from chronoforge.harness import check_run, run_inbox_agent, run_scenario_file, shrink_failing_inbox
from chronoforge.honesty import honesty_report
from chronoforge.trace import TraceLog

PROTOCOL = "2024-11-05"
SERVER_NAME = "dup-chronoforge"

_TOOLS: list[dict[str, Any]] = [
    {
        "name": "chronoforge_run",
        "description": (
            "Run ChronoForge inbox agent (or scenario JSON). Writes bundle under out. "
            "Default net=local (no live egress). ready=false always. Not PASS."
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "seed": {"type": "string", "default": "42"},
                "out": {"type": "string", "default": "runs/mcp-demo"},
                "buggy": {"type": "boolean", "default": False},
                "invariant": {"type": "string", "default": "no_double_send"},
                "steps": {"type": "integer", "minimum": 1, "maximum": 200000, "default": 500},
                "scenario": {
                    "type": "string",
                    "description": "Optional scenario.json path (relative; no ..)",
                },
                "net": {
                    "type": "string",
                    "enum": ["local", "replay"],
                    "default": "local",
                    "description": "hybrid/live egress not available via MCP in 0.1.5",
                },
                "session_id": {
                    "type": "string",
                    "description": "Optional honesty ledger session id",
                },
                "dry_run": {
                    "type": "boolean",
                    "default": False,
                    "description": "Return plan_v1 only (no execution)",
                },
            },
        },
    },
    {
        "name": "chronoforge_shrink_verify",
        "description": (
            "Shrink failing double-send mutant and re-exec verify. "
            "verified=true means failure signature matched — not PASS."
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "seed": {"type": "string", "default": "7"},
                "by": {"type": "string", "enum": ["send", "choice"], "default": "send"},
                "invariant": {"type": "string", "default": "no_double_send"},
                "verify": {"type": "boolean", "default": True},
                "out": {"type": "string", "default": "runs/mcp-shrink.min.json"},
            },
        },
    },
    {
        "name": "chronoforge_verify_bundle",
        "description": (
            "Verify bundle.json fingerprint / schema. ok≠PASS. ready=false."
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["path"],
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to bundle.json or run dir containing it",
                },
                "strict": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "chronoforge_doctor",
        "description": (
            "Dual-run determinism doctor (+ optional env envelope). "
            "ok=true means hashes matched — never PASS / soak."
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "seed": {"type": "string", "default": "42"},
                "buggy": {"type": "boolean", "default": False},
                "determinism": {
                    "type": "boolean",
                    "default": False,
                    "description": "If true, return env/envelope snapshot only",
                },
            },
        },
    },
    {
        "name": "chronoforge_honesty",
        "description": (
            "Honesty / capabilities matrix: what ChronoForge models vs does not claim. "
            "ready=false. Not PASS."
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "lang": {"type": "string", "enum": ["en", "ru"], "default": "en"},
            },
        },
    },
    {
        "name": "chronoforge_version",
        "description": "Package / protocol / cassette+bundle schema versions. ready=false.",
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {},
        },
    },
    {
        "name": "chronoforge_repro",
        "description": (
            "Re-run a saved bundle/run dir after a code fix (Cursor agent fix-loop). "
            "same_trace_hash=true usually means the bug still reproduces. ready=false. Not PASS. "
            "dup-blackbox is a sibling MCP — do not expect its tools here."
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "path": {
                    "type": "string",
                    "description": "bundle.json or run directory (no ..); optional if case_id set",
                },
                "invariant": {"type": "string", "default": "no_double_send"},
                "emit_env": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include python/platform/version snapshot",
                },
                "dry_run": {
                    "type": "boolean",
                    "default": False,
                    "description": "Plan only: seed/expected hash, no execution",
                },
                "repeat": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 5,
                    "default": 1,
                    "description": "Consecutive repros; stable=true only if all hashes match",
                },
                "blackbox_ref": {
                    "type": "string",
                    "description": (
                        "Optional opaque ref from dup-blackbox. ChronoForge does NOT call "
                        "BlackBox tools — resolve to a bundle path yourself (see docs/BLACKBOX_BRIDGE.md)."
                    ),
                },
                "case_id": {
                    "type": "string",
                    "description": "Optional registered case_id; resolves path from .chronoforge/cases/",
                },
                "session_id": {
                    "type": "string",
                    "description": "Optional honesty ledger session id to append an observation",
                },
                "emit_script": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include copy-paste repro one-liner in script field",
                },
            },
        },
    },
    {
        "name": "chronoforge_honesty_ledger",
        "description": (
            "Read honesty session JSONL ledger (observation journal). ready=false. Not PASS / not audit."
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["session_id"],
            "properties": {
                "session_id": {"type": "string"},
            },
        },
    },
    {
        "name": "chronoforge_case_check",
        "description": (
            "Re-run all case pins (expect fail|pass). Exit PIN_VIOLATION on mismatch. "
            "ready=false. Anti-regression observation — not PASS."
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {},
        },
    },
]


def _safe_path(raw: str | None, *, field: str) -> Path | None:
    if raw is None or raw == "":
        return None
    if ".." in Path(raw).parts or raw.startswith("~"):
        raise ValueError(f"{field}: path traversal / home expansion rejected (fail-closed)")
    return Path(raw)


def _ok(payload: dict[str, Any], *, exit_code: int | None = None) -> dict[str, Any]:
    from chronoforge.contracts import exit_name
    from chronoforge.exit_codes import NO_COUNTEREXAMPLE

    body = dict(payload)
    body["ready"] = False
    code = int(exit_code if exit_code is not None else body.get("exit_code", NO_COUNTEREXAMPLE))
    body["exit_code"] = code
    body["exit_name"] = exit_name(code)
    body.setdefault("schema", "dup.chronoforge.mcp_result/1")
    body.setdefault("honesty", "MCP observation only — not PASS / not soak.")
    text = json.dumps(body, indent=2, ensure_ascii=False)
    return {"content": [{"type": "text", "text": text}], "isError": False}


def _err(
    message: str,
    *,
    exit_code: int = 2,
    code: str | None = None,
    hint: str | None = None,
) -> dict[str, Any]:
    from chronoforge.contracts import exit_name

    payload = {
        "ok": False,
        "code": code or exit_name(exit_code),
        "message": message,
        "hint": hint or "See docs/EXIT_CODES.md · ready=false always",
        "error": message,
        "ready": False,
    }
    return _ok(payload, exit_code=exit_code) | {"isError": True}


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _save_trace(result: dict[str, Any], out_dir: Path) -> None:
    tr = TraceLog()
    for ev in result["events"]:
        kind = ev.get("kind") or "event"
        fields = {k: v for k, v in ev.items() if k not in ("i", "kind")}
        tr.emit(kind, **fields)
    tr.save(out_dir / "trace.json")


def _handle(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name == "chronoforge_version":
        from chronoforge.bundle import BUNDLE_SCHEMA, BUNDLE_SCHEMA_VERSION
        from chronoforge.cassette import CASSETTE_SCHEMA, CASSETTE_SCHEMA_VERSION

        return _ok(
            {
                "ok": True,
                "tool": name,
                "version": __version__,
                "protocol": PROTOCOL,
                "bundle_schema": BUNDLE_SCHEMA,
                "bundle_schema_version": BUNDLE_SCHEMA_VERSION,
                "cassette_schema": CASSETTE_SCHEMA,
                "cassette_schema_version": CASSETTE_SCHEMA_VERSION,
                "tools": [t["name"] for t in _TOOLS],
                "mcp_tools_include_repro": True,
            }
        )

    if name == "chronoforge_honesty_ledger":
        from chronoforge.ledger import read_ledger

        sid = str(args.get("session_id") or "").strip()
        if not sid:
            return _err("session_id required", exit_code=60, code="USAGE_CONFIG")
        return _ok({"ok": True, "tool": name, **read_ledger(sid)})

    if name == "chronoforge_case_check":
        from chronoforge.exit_codes import PIN_VIOLATION
        from chronoforge.pins import check_all_pins

        report = check_all_pins()
        report["tool"] = name
        code = 0 if report.get("ok") else PIN_VIOLATION
        return _ok(report, exit_code=code)

    if name == "chronoforge_repro":
        from chronoforge.cases import load_case, register_case
        from chronoforge.ledger import append_event
        from chronoforge.repro import repro_bundle

        if args.get("blackbox_ref") and not args.get("path") and not args.get("case_id"):
            return _err(
                "blackbox_ref alone is not executable — resolve to a ChronoForge bundle path",
                exit_code=60,
                code="blackbox_ref_unresolved",
                hint="See docs/BLACKBOX_BRIDGE.md — two MCPs, no merge; pass path= or case_id=",
            )
        raw = args.get("path")
        case_id = str(args.get("case_id") or "").strip() or None
        if case_id and not raw:
            try:
                case = load_case(case_id)
            except (FileNotFoundError, ValueError) as exc:
                return _err(str(exc), exit_code=2, code="case_unknown")
            raw = case.get("out")
            if not raw:
                return _err(f"case {case_id} has no out path", exit_code=2, code="case_incomplete")
        if not raw:
            return _err("path or case_id required", exit_code=60, code="USAGE_CONFIG")
        try:
            path = _safe_path(str(raw), field="path")
        except ValueError as exc:
            return _err(str(exc), exit_code=60, code="path_rejected")
        assert path is not None
        if not path.exists():
            return _err(f"path not found: {path}", exit_code=2, code="path_missing")
        payload, code = repro_bundle(
            path,
            invariant_id=str(args.get("invariant") or "no_double_send"),
            emit_env=bool(args.get("emit_env")),
            dry_run=bool(args.get("dry_run")),
            repeat=int(args.get("repeat") or 1),
            emit_script=bool(args.get("emit_script")),
        )
        payload["tool"] = name
        payload["ok"] = True
        if args.get("blackbox_ref"):
            payload["blackbox_ref"] = str(args.get("blackbox_ref"))
            payload["blackbox_note"] = "ref recorded only — ChronoForge did not call BlackBox"
        if not bool(args.get("dry_run")):
            rec = register_case(
                seed=payload.get("seed"),
                buggy=bool(payload.get("buggy_double_send")),
                trace_hash=payload.get("got") or payload.get("expected"),
                out=str(path),
                blackbox_ref=str(args.get("blackbox_ref")) if args.get("blackbox_ref") else None,
                blackbox_status="ref_only" if args.get("blackbox_ref") else "none",
            )
            payload["case_id"] = rec["case_id"]
        elif case_id:
            payload["case_id"] = case_id
        sid = str(args.get("session_id") or "").strip()
        if sid:
            append_event(
                sid,
                tool=name,
                claim="repro observation",
                evidence_ref=payload.get("case_id") or str(path),
                verdict="observed",
            )
            payload["session_id"] = sid
        return _ok(payload, exit_code=code)

    if name == "chronoforge_honesty":
        from chronoforge.contracts import honesty_payload

        lang = str(args.get("lang") or "en")
        rep = honesty_report()
        contracts = honesty_payload()
        return _ok(
            {
                "ok": True,
                "tool": name,
                "version": __version__,
                "protocol": PROTOCOL,
                "tools": [t["name"] for t in _TOOLS],
                "lang": lang,
                "honesty": rep,
                "gaps": contracts["gaps"],
                "exit_codes": contracts["exit_codes"],
                "accel": backend_info(),
            }
        )

    if name == "chronoforge_doctor":
        if bool(args.get("determinism")):
            report = doctor_determinism()
            report["accel"] = backend_info()
            report["tool"] = name
            report["ok"] = True
            return _ok(report)
        report = doctor_inbox(
            seed=str(args.get("seed") or "42"),
            buggy_double_send=bool(args.get("buggy")),
        )
        report["determinism"] = doctor_determinism()
        report["accel"] = backend_info()
        report["tool"] = name
        return _ok(report)

    if name == "chronoforge_run":
        seed = str(args.get("seed") or "42")
        out_dir = _safe_path(str(args.get("out") or "runs/mcp-demo"), field="out")
        assert out_dir is not None
        scenario_raw = args.get("scenario")
        scenario = _safe_path(str(scenario_raw), field="scenario") if scenario_raw else None
        net = str(args.get("net") or "local")
        if net not in ("local", "replay"):
            return _err("MCP allows only net=local|replay (no hybrid/live)")
        steps = int(args.get("steps") or 500)
        buggy = bool(args.get("buggy"))
        invariant = str(args.get("invariant") or "no_double_send")
        if bool(args.get("dry_run")):
            from chronoforge.exit_codes import PLAN_ONLY
            from chronoforge.plan import build_run_plan

            plan = build_run_plan(
                seed=seed,
                out=str(out_dir),
                buggy=buggy,
                steps=steps,
                invariant=invariant,
            )
            plan["tool"] = name
            plan["ok"] = True
            return _ok(plan, exit_code=PLAN_ONLY)
        cas = Cassette(mode="record")
        if scenario is not None:
            result = run_scenario_file(scenario, seed=seed)
        else:
            result = run_inbox_agent(
                seed=seed,
                cassette=cas,
                buggy_double_send=buggy,
                max_steps=steps,
            )
        out_dir.mkdir(parents=True, exist_ok=True)
        _save_trace(result, out_dir)
        check = check_run(result, invariant)
        fp = build_fingerprint()
        write_bundle(
            out_dir,
            seed=seed,
            result=result,
            check=check,
            fingerprint=fp,
            scenario=str(scenario) if scenario else None,
            chaos={},
            buggy_double_send=buggy,
        )
        _write_json(out_dir / "check.json", check)
        from chronoforge.cases import register_case
        from chronoforge.ledger import append_event

        rec = register_case(
            seed=seed,
            buggy=buggy,
            trace_hash=result.get("trace_hash"),
            out=str(out_dir),
        )
        sid = str(args.get("session_id") or "").strip()
        if sid:
            append_event(
                sid,
                tool=name,
                claim="run observation",
                evidence_ref=rec["case_id"],
                verdict="observed",
            )
        exit_code = NO_COUNTEREXAMPLE if check.get("ok") else COUNTEREXAMPLE
        return _ok(
            {
                "ok": bool(check.get("ok")),
                "tool": name,
                "exit_code": exit_code,
                "seed": seed,
                "net": net,
                "trace_hash": result.get("trace_hash"),
                "check": check,
                "out": str(out_dir),
                "bundle": str(out_dir / "bundle.json"),
                "case_id": rec["case_id"],
                "session_id": sid or None,
                "egress_used": False,
                "egress": {"mode": "none"},
            }
        )

    if name == "chronoforge_shrink_verify":
        seed = str(args.get("seed") or "7")
        by = str(args.get("by") or "send")
        verify = bool(args.get("verify", True))
        invariant = str(args.get("invariant") or "no_double_send")
        out = _safe_path(str(args.get("out") or "runs/mcp-shrink.min.json"), field="out")
        assert out is not None
        payload = shrink_failing_inbox(
            seed=seed,
            invariant_id=invariant,
            by=by,
            verify=verify,
        )
        _write_json(out, payload)
        verified = bool(payload.get("verified")) if verify else False
        if verify and payload.get("shrunk") and not verified:
            exit_code = SHRINK_NOT_REPRODUCIBLE
        elif payload.get("shrunk") and (verified or not verify):
            exit_code = COUNTEREXAMPLE
        else:
            exit_code = NO_COUNTEREXAMPLE
        if payload.get("vacuous"):
            from chronoforge.exit_codes import VACUOUS

            exit_code = VACUOUS
        return _ok(
            {
                "ok": bool(payload.get("shrunk")) and not payload.get("vacuous"),
                "tool": name,
                "exit_code": exit_code,
                "seed": seed,
                "by": by,
                "shrunk": payload.get("shrunk"),
                "verified": payload.get("verified") if verify else False,
                "vacuous": payload.get("vacuous"),
                "vacuity": payload.get("vacuity"),
                "verify": payload.get("verify"),
                "diff": payload.get("diff"),
                "out": str(out),
            },
            exit_code=exit_code,
        )

    if name == "chronoforge_verify_bundle":
        raw = args.get("path")
        if not raw:
            return _err("path required")
        path = _safe_path(str(raw), field="path")
        assert path is not None
        bundle_path = path / "bundle.json" if path.is_dir() else path
        if not bundle_path.exists():
            return _err(f"bundle not found: {bundle_path}")
        bundle = read_bundle(bundle_path)
        actual = build_fingerprint()
        ver = verify_bundle(bundle, actual_fp=actual)
        drift = classify_fingerprint(bundle.get("fingerprint") or {}, actual)
        strict = bool(args.get("strict"))
        ok = bool(ver.get("ok"))
        if strict and not ok:
            return _ok(
                {
                    "ok": False,
                    "tool": name,
                    "verify": ver,
                    "drift": drift,
                    "path": str(bundle_path),
                    "strict": True,
                }
            ) | {"isError": True}
        return _ok(
            {
                "ok": ok,
                "tool": name,
                "verify": ver,
                "drift": drift,
                "path": str(bundle_path),
                "strict": strict,
            }
        )

    return _err(f"unknown tool: {name}")


def _reply(msg_id: Any, result: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": msg_id, "result": result}) + "\n")
    sys.stdout.flush()


def _reply_error(msg_id: Any, code: int, message: str) -> None:
    sys.stdout.write(
        json.dumps(
            {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": message}}
        )
        + "\n"
    )
    sys.stdout.flush()


def handle_message(msg: dict[str, Any]) -> None:
    method = msg.get("method")
    msg_id = msg.get("id")
    if method == "initialize":
        _reply(
            msg_id,
            {
                "protocolVersion": PROTOCOL,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": __version__},
            },
        )
        return
    if method == "notifications/initialized":
        return
    if method == "ping":
        _reply(msg_id, {})
        return
    if method == "tools/list":
        _reply(msg_id, {"tools": _TOOLS})
        return
    if method == "tools/call":
        params = msg.get("params") or {}
        name = str(params.get("name") or "")
        arguments = dict(params.get("arguments") or {})
        try:
            _reply(msg_id, _handle(name, arguments))
        except Exception as exc:  # noqa: BLE001 — surface to client
            _reply_error(msg_id, -32000, str(exc))
        return
    if msg_id is not None:
        _reply_error(msg_id, -32601, f"method not found: {method}")


def run_stdio() -> int:
    # Keep protocol stdout clean; never print banners.
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        handle_message(msg)
    return 0


def selftest() -> int:
    """initialize → tools/list → doctor + honesty without Cursor."""
    import io
    from contextlib import redirect_stdout

    lines = [
        json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": PROTOCOL,
                    "capabilities": {},
                    "clientInfo": {"name": "selftest", "version": "0"},
                },
            }
        ),
        json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
        json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "chronoforge_honesty", "arguments": {"lang": "en"}},
            }
        ),
        json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "chronoforge_doctor",
                    "arguments": {"seed": "42", "determinism": True},
                },
            }
        ),
    ]
    buf = io.StringIO()
    with redirect_stdout(buf):
        for line in lines:
            handle_message(json.loads(line))
    out_lines = [ln for ln in buf.getvalue().splitlines() if ln.strip()]
    if len(out_lines) < 4:
        print("selftest: expected >=4 replies", file=sys.stderr)
        return 1
    tools = json.loads(out_lines[1])["result"]["tools"]
    names = {t["name"] for t in tools}
    expected = {t["name"] for t in _TOOLS}
    if names != expected:
        print(f"selftest: tool mismatch {names}", file=sys.stderr)
        return 1
    honesty = json.loads(out_lines[2])["result"]
    text = honesty["content"][0]["text"]
    payload = json.loads(text)
    if payload.get("ready") is not False:
        print("selftest: ready must be false", file=sys.stderr)
        return 1
    try:
        _safe_path("../x", field="path")
        print("selftest: traversal not rejected", file=sys.stderr)
        return 1
    except ValueError:
        pass
    # Tiny run in temp dir
    with tempfile.TemporaryDirectory() as td:
        out = str(Path(td) / "run")
        res = _handle("chronoforge_run", {"seed": "42", "out": out, "steps": 50})
        body = json.loads(res["content"][0]["text"])
        if body.get("ready") is not False:
            print("selftest: run ready must be false", file=sys.stderr)
            return 1
        bun = body.get("bundle")
        v = _handle("chronoforge_verify_bundle", {"path": bun})
        vbody = json.loads(v["content"][0]["text"])
        if vbody.get("ready") is not False:
            print("selftest: verify ready must be false", file=sys.stderr)
            return 1
    print("chronoforge mcp --selftest OK (ready=false)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        raise SystemExit(selftest())
    raise SystemExit(run_stdio())
