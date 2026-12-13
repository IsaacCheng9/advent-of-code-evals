"""Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
import sys
from collections.abc import Callable
from pathlib import Path

type Button = Callable[[int], int]

MAX_DISPLAY = 9999


def make_button(label: str) -> Button:
    """Build the function that a single button label applies to the display.

    Args:
        label: The text between the square brackets, e.g. '*7' or '1->9'.

    Returns:
        A function mapping the displayed value to the value after a press.
    """
    match label:
        case "oct":
            return lambda v: int(f"{v:o}")
        case "bksp":
            return lambda v: v // 10
        case _ if label.startswith("*"):
            factor = int(label[1:])
            return lambda v: v * factor
        case _ if label.startswith("/"):
            divisor = int(label[1:])
            return lambda v: v // divisor
        case _ if "->" in label:
            src, dst = label.split("->")
            return lambda v: int(str(v).replace(src, dst))
        case _:
            # Appending to 0 replaces it, which int() handles via the
            # leading zero.
            return lambda v: int(f"{v}{label}")


def parse_buttons(text: str) -> list[Button]:
    """Parse every bracketed button label in the puzzle input."""
    return [make_button(label) for label in re.findall(r"\[([^\]]+)\]", text)]


def part_one(text: str) -> int:
    """Sum every distinct value reachable in at most three presses."""
    buttons = parse_buttons(text)
    seen = frontier = {0}
    for _ in range(3):
        frontier = {press(v) for v in frontier for press in buttons}
        seen = seen | frontier
    return sum(seen)


def part_two(text: str) -> int:
    """Sum every distinct value reachable on a four-digit display.

    A press that would exceed four digits is a no-op, so the state space is
    the 10,000 values 0-9999 and a flood fill over them terminates quickly.
    """
    buttons = parse_buttons(text)
    seen = {0}
    stack = [0]
    while stack:
        v = stack.pop()
        for press in buttons:
            w = press(v)
            if w <= MAX_DISPLAY and w not in seen:
                seen.add(w)
                stack.append(w)
    return sum(seen)


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("input.txt")
    data = path.read_text()
    print(part_one(data))
    print(part_two(data))
