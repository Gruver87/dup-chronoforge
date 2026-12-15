"""DUP ChronoForge — deterministic simulator for agent stacks.

Virtual time + seeded scheduler + LLM cassettes + schedule shrinking.
Green means observed determinism of a run — never PASS / soak / audited.
"""

from __future__ import annotations

__version__ = "0.1.17"
__all__ = [
    "__version__",
    "VirtualClock",
    "SeedTree",
    "Scheduler",
    "Cassette",
    "TraceLog",
    "FaultInjector",
    "shrink_decisions",
    "Invariant",
    "SimNetwork",
]

from chronoforge.cassette import Cassette
from chronoforge.faults import FaultInjector
from chronoforge.network import SimNetwork
from chronoforge.props import Invariant
from chronoforge.sched import Scheduler, SeedTree
from chronoforge.shrink import shrink_decisions
from chronoforge.trace import TraceLog
from chronoforge.vtime import VirtualClock
