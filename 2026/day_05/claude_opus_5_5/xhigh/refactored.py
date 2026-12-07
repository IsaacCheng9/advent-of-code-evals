"""Advent of Code 2026 Day 5: Rhythmic Factory."""

import math
import re
import sys
from collections.abc import Callable
from pathlib import Path

type Button = Callable[[int], int]

MAX_PRESSES = 3
SCREEN_LIMIT = 9999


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
        return lambda value: int(f"{value:o}")
    if label == "bksp":
        # Dropping the only digit of a one-digit value leaves 0.
        return lambda value: value // 10
    if label.startswith("*"):
        factor = int(label[1:])
        return lambda value: value * factor
    if label.startswith("/"):
        divisor = int(label[1:])
        return lambda value: value // divisor
    if "->" in label:
        old, new = label.split("->")
        return lambda value: int(str(value).replace(old, new))
    if label.isdigit():
        # Appending shifts the value left by the label's width. A displayed
        # 0 shifts to 0, so it is replaced as the puzzle requires.
        shift, suffix = 10 ** len(label), int(label)
        return lambda value: value * shift + suffix
    raise ValueError(f"Unknown button: [{label}]")


def parse(text: str) -> list[Button]:
    """Parse every bracketed button label in the puzzle input."""
    return [make_button(label) for label in re.findall(r"\[([^\]]+)\]", text)]


def reachable(
    buttons: list[Button],
    presses: float = math.inf,
    limit: float = math.inf,
) -> set[int]:
    """Return every value reachable from 0 by breadth-first search.

    Each level of the search is one more press, so a value is first seen at
    its minimum press count and is never expanded twice.

    Args:
        buttons: The available button transformations.
        presses: The maximum number of presses.
        limit: The largest value the screen can show. A press producing a
            larger value does nothing, so it yields no new state.

    Returns:
        The set of distinct reachable values, including the starting 0.
    """
    seen = {0}
    frontier = [0]
    steps = 0
    while frontier and steps < presses:
        next_frontier = []
        for value in frontier:
            for press in buttons:
                result = press(value)
                if result <= limit and result not in seen:
                    seen.add(result)
                    next_frontier.append(result)
        frontier = next_frontier
        steps += 1
    return seen


def part_one(text: str) -> int:
    """Sum the distinct values reachable in at most three presses."""
    return sum(reachable(parse(text), presses=MAX_PRESSES))


def part_two(text: str) -> int:
    """Sum the distinct values reachable on a four-digit screen."""
    return sum(reachable(parse(text), limit=SCREEN_LIMIT))


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    data = path.read_text()
    print(f"Part 1: {part_one(data)}")
    print(f"Part 2: {part_two(data)}")
