"""Wave2: egress policy, offline guard, choice shrink, liveness, accel, html."""

from __future__ import annotations

import socket
import tempfile
import unittest
from pathlib import Path

from chronoforge.accel import backend_info, seed_mix
from chronoforge.choices import choices_from_decisions
from chronoforge.egress import EgressDenied, EgressPolicy, NetMode, OfflineGuard
from chronoforge.harness import run_inbox_agent, shrink_failing_inbox
from chronoforge.props import no_starvation, progress_or_quiescent
from chronoforge.report_html import render_honesty_html, write_honesty_html


class TestEgressPolicy(unittest.TestCase):
    def test_local_denies(self) -> None:
        p = EgressPolicy(mode=NetMode.LOCAL)
        with self.assertRaises(EgressDenied):
            p.check_url("https://example.com/x")

    def test_hybrid_requires_allow_and_cassette(self) -> None:
        p = EgressPolicy(mode=NetMode.HYBRID, allowlist=[], cassette_path=Path("c.json"))
        with self.assertRaises(EgressDenied) as ctx:
            p.check_url("https://example.com/x")
        self.assertEqual(ctx.exception.reason, "hybrid requires non-empty allowlist")

    def test_ssrf_loopback(self) -> None:
        p = EgressPolicy(
            mode=NetMode.HYBRID,
            allowlist=["127.0.0.1"],
            cassette_path=Path("c.json"),
        )
        with self.assertRaises(EgressDenied) as ctx:
            p.check_url("https://127.0.0.1/x")
        self.assertEqual(ctx.exception.reason, "ssrf")

    def test_allow_https_host(self) -> None:
        p = EgressPolicy(
            mode=NetMode.HYBRID,
            allowlist=["example.com"],
            cassette_path=Path("c.json"),
        )
        self.assertEqual(p.check_url("https://example.com/a"), "example.com")

    def test_http_denied(self) -> None:
        p = EgressPolicy(
            mode=NetMode.HYBRID,
            allowlist=["example.com"],
            cassette_path=Path("c.json"),
        )
        with self.assertRaises(EgressDenied):
            p.check_url("http://example.com/a")


class TestOfflineGuard(unittest.TestCase):
    def test_blocks_connect(self) -> None:
        sock = socket.socket()
        try:
            with OfflineGuard() as g:
                with self.assertRaises(EgressDenied):
                    sock.connect(("203.0.113.10", 443))
                self.assertGreaterEqual(g.blocks, 1)
        finally:
            sock.close()


class TestChoiceShrink(unittest.TestCase):
    def test_from_decisions_and_shrink(self) -> None:
        result = run_inbox_agent(seed=7, buggy_double_send=True)
        log = choices_from_decisions(result["decisions"])
        self.assertTrue(log.choices)
        out = shrink_failing_inbox(seed=7, by="choice")
        self.assertTrue(out.get("shrunk"))
        self.assertEqual(out.get("by"), "choice")
        self.assertLessEqual(out.get("minimized", 0), out.get("original", 0) or out.get("minimized", 0))


class TestLiveness(unittest.TestCase):
    def test_starvation_detects(self) -> None:
        events = [{"kind": "task.spawn", "task_id": "lonely"}]
        self.assertFalse(no_starvation(2).run(events, {}).ok)

    def test_progress_ok_on_clean_run(self) -> None:
        r = run_inbox_agent(seed=1)
        self.assertTrue(progress_or_quiescent().run(r["events"], r["world"]).ok)


class TestAccelHtml(unittest.TestCase):
    def test_backend_python(self) -> None:
        info = backend_info()
        self.assertIn(info["backend"], ("python", "rust"))
        self.assertFalse(info["ready"])

    def test_seed_mix_stable(self) -> None:
        self.assertEqual(seed_mix(1, "a"), seed_mix(1, "a"))

    def test_html_offline(self) -> None:
        html = render_honesty_html()
        self.assertIn("ready=false", html)
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)
        html_ru = render_honesty_html(lang="ru")
        self.assertIn("ready=false", html_ru)
        self.assertIn("матрица честности", html_ru)
        self.assertNotIn("http://", html_ru)
        with tempfile.TemporaryDirectory() as td:
            path = write_honesty_html(Path(td) / "honesty.html")
            self.assertTrue(path.exists())
            path_ru = write_honesty_html(Path(td) / "honesty-ru.html", lang="ru")
            self.assertTrue(path_ru.exists())


if __name__ == "__main__":
    unittest.main()
