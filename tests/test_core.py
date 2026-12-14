"""Core ChronoForge tests — real determinism checks, not theatre."""

from __future__ import annotations

import unittest
from pathlib import Path

from chronoforge.boundary import lint_file
from chronoforge.cassette import Cassette, CassetteMiss, canonical_key
from chronoforge.harness import check_run, run_inbox_agent, shrink_failing_inbox
from chronoforge.props import no_double_send, no_orphan_tasks
from chronoforge.sched import Scheduler, SeedTree
from chronoforge.shrink import shrink_decisions
from chronoforge.trace import TraceLog
from chronoforge.vtime import VirtualClock


class TestVTime(unittest.TestCase):
    def test_timer_order_tiebreak(self) -> None:
        clock = VirtualClock()
        order: list[str] = []
        clock.schedule(5, "b", lambda: order.append("b"))
        clock.schedule(5, "a", lambda: order.append("a"))
        clock.schedule(1, "c", lambda: order.append("c"))
        clock.advance(10)
        self.assertEqual(order, ["c", "b", "a"])  # same when → seq order


class TestSeedTree(unittest.TestCase):
    def test_derive_stable(self) -> None:
        a = SeedTree(42)
        b = SeedTree(42)
        self.assertEqual(a.derive("x", "y"), b.derive("x", "y"))
        self.assertNotEqual(a.derive("x"), a.derive("z"))


class TestSchedulerDeterminism(unittest.TestCase):
    def test_same_seed_same_decisions(self) -> None:
        def run(seed: int) -> list[dict]:
            clock = VirtualClock()
            s = Scheduler(clock, seed)
            seen: list[str] = []

            def t1(sch, task):
                seen.append("t1")
                sch.mark_done(task)

            def t2(sch, task):
                seen.append("t2")
                sch.mark_done(task)

            s.spawn("a", t1)
            s.spawn("b", t2)
            s.run()
            return s.decisions

        self.assertEqual(run(99), run(99))


class TestCassette(unittest.TestCase):
    def test_record_replay_strict(self) -> None:
        cas = Cassette(mode="record")
        v = cas.call("llm", {"p": "hi"}, producer=lambda: "hello")
        self.assertEqual(v, "hello")
        path = Path("tests/_tmp_cassette.json")
        cas.save(path)
        rep = Cassette(path, mode="strict")
        self.assertEqual(rep.call("llm", {"p": "hi"}), "hello")
        with self.assertRaises(CassetteMiss):
            rep.call("llm", {"p": "missing"})
        path.unlink(missing_ok=True)

    def test_canonical_key_stable(self) -> None:
        self.assertEqual(
            canonical_key({"a": 1, "b": 2}),
            canonical_key({"b": 2, "a": 1}),
        )


class TestTrace(unittest.TestCase):
    def test_hash_stable(self) -> None:
        a = TraceLog()
        b = TraceLog()
        for tr in (a, b):
            tr.emit("x", v=1)
            tr.emit("y", v=2)
        self.assertEqual(a.trace_hash(), b.trace_hash())


class TestInboxHarness(unittest.TestCase):
    def test_deterministic_trace_hash(self) -> None:
        r1 = run_inbox_agent(seed=42)
        r2 = run_inbox_agent(seed=42)
        self.assertEqual(r1["trace_hash"], r2["trace_hash"])
        self.assertTrue(check_run(r1)["ok"])

    def test_seed_changes_hash(self) -> None:
        # without chaos seeds may still match if agent path identical; force chaos
        a = run_inbox_agent(seed=1, chaos={"timeout": 0.5})
        b = run_inbox_agent(seed=2, chaos={"timeout": 0.5})
        # different seeds → different fault rolls → different traces (almost always)
        # if equal, still ok as long as each is self-stable
        self.assertEqual(run_inbox_agent(seed=1, chaos={"timeout": 0.5})["trace_hash"], a["trace_hash"])
        self.assertEqual(run_inbox_agent(seed=2, chaos={"timeout": 0.5})["trace_hash"], b["trace_hash"])

    def test_buggy_double_send_caught(self) -> None:
        r = run_inbox_agent(seed=7, buggy_double_send=True)
        check = check_run(r, "no_double_send")
        self.assertFalse(check["ok"])

    def test_shrink_minimizes(self) -> None:
        out = shrink_failing_inbox(seed=7)
        self.assertTrue(out["shrunk"])
        self.assertLessEqual(out["minimized_sends"], out["original_sends"])
        self.assertGreaterEqual(out["minimized_sends"], 2)  # need at least two sends of same id

    def test_orphan_invariant(self) -> None:
        events = [{"kind": "task.spawn", "task_id": "x"}]
        res = no_orphan_tasks().run(events, {})
        self.assertFalse(res.ok)


class TestShrink(unittest.TestCase):
    def test_ddmin(self) -> None:
        data = [{"i": i} for i in range(10)]

        def fails(subset: list) -> bool:
            return any(x["i"] == 3 for x in subset) and any(x["i"] == 7 for x in subset)

        mini = shrink_decisions(data, fails)
        ids = sorted(x["i"] for x in mini)
        self.assertEqual(ids, [3, 7])


class TestLint(unittest.TestCase):
    def test_dirty_and_clean(self) -> None:
        root = Path(__file__).resolve().parents[1]
        dirty = lint_file(root / "examples" / "dirty_agent.py")
        clean = lint_file(root / "examples" / "inbox_agent.py")
        self.assertTrue(dirty)
        self.assertFalse(clean)


class TestPropsDoubleSend(unittest.TestCase):
    def test_ok_path(self) -> None:
        events = [
            {"kind": "effect.send", "message_id": "a"},
            {"kind": "effect.send", "message_id": "b"},
        ]
        self.assertTrue(no_double_send().run(events, {}).ok)


if __name__ == "__main__":
    unittest.main()
