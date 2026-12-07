"""Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
import sys
from collections.abc import Callable
from pathlib import Path

type Button = Callable[[int], int]


def make_button(label: str) -> Button:
    """Build the display transformation for one button label.

    Args:
        label: The text inside the square brackets, such as '*9' or '1->9'.

    Returns:
        A function mapping the displayed value to the value after a press.

    Raises:
        ValueError: If the label is not a recognised button.
    """
    if label == "oct":
        return lambda v: int(format(v, "o"))
    if label == "bksp":
        return lambda v: int(str(v)[:-1] or "0")
    if label.startswith("*"):
        factor = int(label[1:])
        return lambda v: v * factor
    if label.startswith("/"):
        divisor = int(label[1:])
        return lambda v: v // divisor
    if "->" in label:
        old, new = label.split("->")
        return lambda v: int(str(v).replace(old, new))
    if label.isdigit():
        # Appending to a displayed 0 replaces it rather than prefixing it.
        return lambda v: int(label) if v == 0 else int(f"{v}{label}")
    raise ValueError(f"Unknown button: [{label}]")


def parse(text: str) -> list[Button]:
    """Parse every bracketed button label in the puzzle input."""
    return [make_button(label) for label in re.findall(r"\[([^\]]*)\]", text)]


def reachable(
    buttons: list[Button],
    presses: int | None = None,
    limit: int | None = None,
) -> set[int]:
    """Return every value reachable from 0 by breadth-first search.

    Args:
        buttons: The available button transformations.
        presses: The maximum number of presses, or None for no budget.
        limit: The largest value the screen can show, or None for no cap.
            A press producing a larger value does nothing, so it adds no
            new state and is simply dropped.

    Returns:
        The set of distinct reachable values, including the starting 0.
    """
    seen = {0}
    frontier = {0}
    steps = 0
    while frontier and (presses is None or steps < presses):
        frontier = {press(v) for v in frontier for press in buttons}
        if limit is not None:
            frontier = {v for v in frontier if v <= limit}
        frontier -= seen
        seen |= frontier
        steps += 1
    return seen


def part_one(text: str) -> int | str:
    """Sum the distinct values reachable in at most three presses."""
    return sum(reachable(parse(text), 3))


def part_two(text: str) -> int | str:
    """Sum the distinct values reachable on a four-digit screen."""
    return sum(reachable(parse(text), limit=9999))


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    data = path.read_text()
    print(f"Part 1: {part_one(data)}")
    print(f"Part 2: {part_two(data)}")
