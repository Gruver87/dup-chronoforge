"""v0.1.1 strengthen suite — doctor, bundle, peek, network, explore, explain."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from chronoforge.bundle import read_bundle, verify_bundle, write_bundle
from chronoforge.doctor import doctor_inbox, first_divergence
from chronoforge.explain import explain_check, explain_doctor
from chronoforge.explore import explore_seeds
from chronoforge.fingerprint import build_fingerprint, hash_paths
from chronoforge.harness import check_run, run_inbox_agent
from chronoforge.honesty import honesty_report
from chronoforge.network import SimNetwork
from chronoforge.sched import SeedTree
from chronoforge.vtime import VirtualClock


class TestPeekClock(unittest.TestCase):
    def test_advance_to_next_skips_loop(self) -> None:
        clock = VirtualClock()
        hits: list[int] = []
        clock.schedule(1000, "far", lambda: hits.append(clock.now))
        self.assertEqual(clock.peek_next(), 1000)
        fired = clock.advance_to_next()
        self.assertEqual(fired, 1)
        self.assertEqual(hits, [1000])
        self.assertEqual(clock.now, 1000)


class TestDoctor(unittest.TestCase):
    def test_doctor_ok(self) -> None:
        report = doctor_inbox(seed=42)
        self.assertTrue(report["ok"])
        self.assertTrue(report["same_trace_hash"])
        self.assertIsNone(report["first_divergence"])

    def test_first_divergence(self) -> None:
        a = [{"kind": "x", "v": 1}, {"kind": "y", "v": 2}]
        b = [{"kind": "x", "v": 1}, {"kind": "y", "v": 9}]
        div = first_divergence(a, b)
        assert div is not None
        self.assertEqual(div["index"], 1)
        self.assertEqual(div["field"], "v")


class TestBundle(unittest.TestCase):
    def test_roundtrip(self) -> None:
        result = run_inbox_agent(seed=3)
        check = check_run(result)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "trace.json").write_text("{}", encoding="utf-8")
            path = write_bundle(
                root,
                seed=3,
                result=result,
                check=check,
                fingerprint=build_fingerprint(),
            )
            bundle = read_bundle(path)
            self.assertEqual(bundle["seed"], 3)
            self.assertEqual(bundle["trace_hash"], result["trace_hash"])
            ver = verify_bundle(bundle, actual_fp=bundle["fingerprint"])
            self.assertTrue(ver["ok"])


class TestExplore(unittest.TestCase):
    def test_finds_buggy(self) -> None:
        report = explore_seeds(base_seed=1, count=5, buggy_double_send=True, until_fail=True)
        self.assertTrue(report["found_failure"])
        self.assertIsNotNone(report["failing"])


class TestNetwork(unittest.TestCase):
    def test_partition_drops(self) -> None:
        net = SimNetwork(SeedTree(1), clock_now=lambda: 0)
        net.partition("a", "b")
        self.assertIsNone(net.send("a", "b", {"x": 1}))
        net.heal("a", "b")
        mid = net.send("a", "b", {"x": 1})
        self.assertIsNotNone(mid)
        env = net.recv("b")
        assert env is not None
        self.assertEqual(env.payload, {"x": 1})


class TestExplainHonesty(unittest.TestCase):
    def test_explain_ru(self) -> None:
        bad = check_run(run_inbox_agent(seed=7, buggy_double_send=True))
        text = explain_check(bad, lang="ru")
        self.assertIn("дважды", text)
        self.assertGreater(len(text), 20)

    def test_doctor_explain(self) -> None:
        ok = doctor_inbox(seed=1)
        self.assertIn("trace_hash", explain_doctor(ok, lang="en"))

    def test_honesty(self) -> None:
        rep = honesty_report()
        self.assertFalse(rep["ready"])
        self.assertGreaterEqual(len(rep["matrix"]), 5)


class TestFingerprint(unittest.TestCase):
    def test_hash_file(self) -> None:
        p = Path(__file__)
        self.assertEqual(len(hash_paths([p])), 64)


if __name__ == "__main__":
    unittest.main()
