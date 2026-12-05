"""Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
import sys
from collections.abc import Callable
from pathlib import Path

type Button = Callable[[int], int]

MAX_DISPLAY = 9999


def parse_button(token: str) -> Button:
    """Convert a button label such as '*7' or '1->9' into a function.

    Args:
        token: The text inside the square brackets.

    Returns:
        A function mapping the displayed value to the new value.

    Raises:
        ValueError: If the button label is not recognised.
    """
    if token == "oct":
        return lambda v: int(format(v, "o"))
    if token == "bksp":
        return lambda v: int(str(v)[:-1] or "0")
    if token.startswith("*"):
        factor = int(token[1:])
        return lambda v: v * factor
    if token.startswith("/"):
        divisor = int(token[1:])
        return lambda v: v // divisor
    if "->" in token:
        old, new = token.split("->")
        # Leading zeros after replacement collapse when parsed as an int.
        return lambda v: int(str(v).replace(old, new))
    if token.isdigit():
        return lambda v: int(token) if v == 0 else int(f"{v}{token}")
    raise ValueError(f"Unknown button: {token}")


def reachable(buttons: list[Button], presses: int) -> set[int]:
    """Return every value reachable from 0 in at most `presses` presses."""
    seen = {0}
    frontier = {0}
    for _ in range(presses):
        frontier = {button(v) for v in frontier for button in buttons}
        seen |= frontier
    return seen


def part_one(text: str) -> int | str:
    """Sum every distinct value reachable in at most three presses."""
    buttons = [parse_button(t) for t in re.findall(r"\[([^\]]+)\]", text)]
    return sum(reachable(buttons, 3))


def part_two(text: str) -> int | str:
    """Sum every distinct value reachable when the screen holds four digits.

    A press whose result would exceed four digits does nothing, so the state
    space is bounded by 0..9999 and a plain flood fill terminates.
    """
    buttons = [parse_button(t) for t in re.findall(r"\[([^\]]+)\]", text)]
    seen = {0}
    stack = [0]
    while stack:
        value = stack.pop()
        for button in buttons:
            nxt = button(value)
            if nxt <= MAX_DISPLAY and nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return sum(seen)


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("input.txt")
    data = path.read_text()
    print(part_one(data))
    print(part_two(data))
