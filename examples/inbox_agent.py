"""Example agent marked clean for chronoforge lint (uses VirtualClock, not wall time)."""

from chronoforge.vtime import VirtualClock


def handle(messages: list[str]) -> list[str]:
    clock = VirtualClock()
    out: list[str] = []
    for i, msg in enumerate(messages):
        clock.advance(1)
        out.append(f"{clock.now}:{msg}")
    return out


if __name__ == "__main__":
    print(handle(["a", "b"]))
