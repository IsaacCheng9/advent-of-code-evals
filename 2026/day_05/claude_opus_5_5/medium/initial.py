"""Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
import sys
from collections.abc import Callable
from pathlib import Path


def parse_buttons(text: str) -> list[Callable[[int], int]]:
    """Parse button labels into functions mapping a value to a new value."""
    buttons: list[Callable[[int], int]] = []
    for label in re.findall(r"\[([^\]]+)\]", text):
        if label == "oct":
            buttons.append(lambda v: int(format(v, "o")))
        elif label == "bksp":
            buttons.append(lambda v: int(str(v)[:-1] or "0"))
        elif label.startswith("*"):
            buttons.append(lambda v, a=int(label[1:]): v * a)
        elif label.startswith("/"):
            buttons.append(lambda v, a=int(label[1:]): v // a)
        elif "->" in label:
            src, dst = label.split("->")
            buttons.append(lambda v, s=src, d=dst: int(str(v).replace(s, d)))
        else:
            buttons.append(lambda v, a=label: int(a) if v == 0 else int(str(v) + a))
    return buttons


def reachable(text: str, presses: int) -> set[int]:
    """Return every value reachable from 0 in at most `presses` presses."""
    buttons = parse_buttons(text)
    seen = {0}
    frontier = {0}
    for _ in range(presses):
        frontier = {press(v) for v in frontier for press in buttons}
        seen |= frontier
    return seen


def part_one(text: str) -> int | str:
    """Sum every distinct value reachable in at most three presses."""
    return sum(reachable(text, 3))


def part_two(text: str) -> int | str:
    """Sum every distinct value reachable with a four-digit display.

    Run a BFS over display values; a press whose result exceeds 9999 is a
    no-op, so the state space is bounded by 10000 values.
    """
    buttons = parse_buttons(text)
    seen = {0}
    stack = [0]
    while stack:
        v = stack.pop()
        for press in buttons:
            w = press(v)
            if w <= 9999 and w not in seen:
                seen.add(w)
                stack.append(w)
    return sum(seen)


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("input.txt")
    data = path.read_text()
    print(part_one(data))
    print(part_two(data))
