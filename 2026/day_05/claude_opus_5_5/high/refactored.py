"""Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
import sys
from collections.abc import Callable
from pathlib import Path

type Button = Callable[[int], int]

MAX_DISPLAY = 9999
BUTTON_PATTERN = re.compile(r"\[([^\]]+)\]")


def make_button(label: str) -> Button:
    """Convert a button label such as '*7' or '1->9' into a function.

    Args:
        label: The text inside the square brackets.

    Returns:
        A function mapping the displayed value to the new value.

    Raises:
        ValueError: If the button label is not recognised.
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
            old, new = label.split("->")
            # Parsing back to int collapses any leading zeros introduced.
            return lambda v: int(str(v).replace(old, new))
        case _ if label.isdigit():
            # Appending to 0 replaces it, which v * 10**k + digits matches.
            shift, digits = 10 ** len(label), int(label)
            return lambda v: v * shift + digits
    raise ValueError(f"Unknown button: {label}")


def parse(text: str) -> list[Button]:
    """Parse every bracketed button label in the puzzle input."""
    return [make_button(label) for label in BUTTON_PATTERN.findall(text)]


def part_one(text: str) -> int:
    """Sum every distinct value reachable in at most three presses."""
    buttons = parse(text)
    seen = {0}
    frontier = {0}
    for _ in range(3):
        frontier = {press(v) for v in frontier for press in buttons}
        seen |= frontier
    return sum(seen)


def part_two(text: str) -> int:
    """Sum every distinct value reachable with a four-digit display.

    A press that would exceed four digits does nothing, so the state space is
    bounded by 0..9999 and a depth-first flood fill terminates.
    """
    buttons = parse(text)
    seen = {0}
    stack = [0]
    while stack:
        value = stack.pop()
        for press in buttons:
            nxt = press(value)
            if nxt <= MAX_DISPLAY and nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return sum(seen)


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("input.txt")
    data = path.read_text()
    print(part_one(data))
    print(part_two(data))
