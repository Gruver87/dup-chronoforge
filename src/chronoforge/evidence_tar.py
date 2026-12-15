"""Portable evidence tar lite — deterministic ustar of a run directory.

Not a binary distribution ship. Not attestation. ready=false.
"""

from __future__ import annotations

import hashlib
import io
import json
import tarfile
from pathlib import Path
from typing import Any

EVIDENCE_SCHEMA = "dup.chronoforge.evidence_tar/1"


def pack_evidence_tar(
    run_dir: Path | str,
    *,
    out: Path | str | None = None,
) -> dict[str, Any]:
    root = Path(run_dir)
    if not root.is_dir():
        return {
            "ok": False,
            "code": "not_a_directory",
            "message": f"not a directory: {root}",
            "ready": False,
        }
    from chronoforge.secret_scan import scan_path

    scan = scan_path(root)
    if not scan.get("ok"):
        return {
            "schema": EVIDENCE_SCHEMA,
            "ok": False,
            "code": "secret_hit",
            "secret_scan": scan,
            "ready": False,
            "honesty": "Pack blocked by secret scan — not PASS.",
        }

    out_path = Path(out) if out else root / "evidence.tar"
    skip_names = {out_path.resolve()} if out_path.exists() else set()
    files = sorted(
        p
        for p in root.rglob("*")
        if p.is_file()
        and ".." not in p.relative_to(root).parts
        and p.resolve() not in skip_names
        and p.suffix.lower() not in {".tar", ".tgz", ".gz"}
        and p.name != "evidence.tar"
    )
    manifest_entries: list[dict[str, Any]] = []
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for path in files:
            rel = path.relative_to(root).as_posix()
            if rel.startswith("/") or ".." in rel.split("/"):
                continue
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            info = tarfile.TarInfo(name=rel)
            info.size = len(data)
            info.mtime = 0
            info.uid = 0
            info.gid = 0
            info.uname = ""
            info.gname = ""
            info.mode = 0o644
            tar.addfile(info, io.BytesIO(data))
            manifest_entries.append({"path": rel, "size": len(data), "sha256": digest})
        man_blob = (
            json.dumps(
                {
                    "schema": EVIDENCE_SCHEMA,
                    "files": manifest_entries,
                    "ready": False,
                },
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode("utf-8")
            + b"\n"
        )
        minfo = tarfile.TarInfo(name="manifest.json")
        minfo.size = len(man_blob)
        minfo.mtime = 0
        minfo.uid = 0
        minfo.gid = 0
        minfo.uname = ""
        minfo.gname = ""
        minfo.mode = 0o644
        tar.addfile(minfo, io.BytesIO(man_blob))

    raw = buf.getvalue()
    tar_sha = hashlib.sha256(raw).hexdigest()
    out_path.write_bytes(raw)
    return {
        "schema": EVIDENCE_SCHEMA,
        "ok": True,
        "path": str(out_path),
        "tar_sha256": tar_sha,
        "file_count": len(manifest_entries),
        "ready": False,
        "honesty": (
            "Deterministic evidence tar (mtime/uid/gid fixed) — not binary ship, "
            "not attestation, not PASS."
        ),
        "not_claimed": ["binary_portable_ship", "attestation", "trusted_timestamp"],
    }


def verify_evidence_tar(path: Path | str) -> dict[str, Any]:
    p = Path(path)
    if not p.is_file():
        return {"ok": False, "code": "missing", "message": str(p), "ready": False}
    issues: list[str] = []
    with tarfile.open(p, mode="r:") as tar:
        names = tar.getnames()
        content_names = [n for n in names if n != "manifest.json"]
        if sorted(content_names) != content_names:
            issues.append("member_order_not_sorted")
        if "manifest.json" not in names:
            issues.append("manifest_missing")
        elif names[-1] != "manifest.json":
            issues.append("manifest_not_last")
        for m in tar.getmembers():
            if m.mtime != 0:
                issues.append(f"mtime_nonzero:{m.name}")
            if m.uid != 0 or m.gid != 0:
                issues.append(f"uid_gid_nonzero:{m.name}")
            if m.issym() or m.islnk():
                issues.append(f"link_refused:{m.name}")
            if m.name.startswith("/") or ".." in Path(m.name).parts:
                issues.append(f"unsafe_path:{m.name}")
        man = tar.extractfile("manifest.json")
        if man is None:
            issues.append("manifest_missing")
            manifest = None
        else:
            manifest = json.loads(man.read().decode("utf-8"))
            for entry in manifest.get("files") or []:
                member = tar.extractfile(entry["path"])
                if member is None:
                    issues.append(f"missing_file:{entry['path']}")
                    continue
                got = hashlib.sha256(member.read()).hexdigest()
                if got != entry.get("sha256"):
                    issues.append(f"hash_mismatch:{entry['path']}")
    return {
        "schema": EVIDENCE_SCHEMA,
        "ok": len(issues) == 0,
        "issues": issues,
        "tar_sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
        "ready": False,
        "honesty": "Verify is integrity of this tar — not PASS / not authorship.",
    }
