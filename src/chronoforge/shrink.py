"""Delta-debug style shrinking of decision lists / scenario params."""

from __future__ import annotations

from typing import Any, Callable


def shrink_decisions(
    decisions: list[dict[str, Any]],
    still_fails: Callable[[list[dict[str, Any]]], bool],
    *,
    max_rounds: int = 64,
) -> list[dict[str, Any]]:
    """Minimize ``decisions`` while ``still_fails`` remains true.

    Classic ddmin over the decision list. Returns a locally minimal subsequence.
    """
    if not still_fails(decisions):
        raise ValueError("original decisions do not fail the predicate — nothing to shrink")

    current = list(decisions)
    for _ in range(max_rounds):
        n = len(current)
        if n <= 1:
            break
        progressed = False
        # try removing chunks of size n/2, n/4, ...
        chunk = max(1, n // 2)
        while chunk >= 1 and not progressed:
            i = 0
            while i < len(current):
                candidate = current[:i] + current[i + chunk :]
                if candidate != current and still_fails(candidate):
                    current = candidate
                    progressed = True
                    break
                i += chunk
            chunk //= 2
        if not progressed:
            # try single removals
            for i in range(len(current)):
                candidate = current[:i] + current[i + 1 :]
                if still_fails(candidate):
                    current = candidate
                    progressed = True
                    break
        if not progressed:
            break
    return current


def shrink_seed_space(
    seeds: list[int],
    still_fails: Callable[[int], bool],
) -> int:
    """Return the first failing seed (already minimal search in list order)."""
    for s in seeds:
        if still_fails(s):
            return s
    raise ValueError("no failing seed in list")
