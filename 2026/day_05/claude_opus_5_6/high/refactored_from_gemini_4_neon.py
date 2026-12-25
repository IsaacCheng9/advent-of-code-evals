"""Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
from collections.abc import Callable, Iterable
from math import inf
from pathlib import Path

# Press one button on a whole batch of displayed values.
type Button = Callable[[Iterable[int]], list[int]]

_MAX_DISPLAY_VALUE = 9999


def _make_button(label: str) -> Button:
    """Build the batch transition for a button label.

    Batching keeps each operation inline in a comprehension, which avoids a
    Python function call for every value.

    Args:
        label: Button text without its square brackets.

    Returns:
        Function mapping displayed values to their values after the press,
        which may omit values that the press leaves unchanged.

    Raises:
        ValueError: If the label does not match a known operation.
    """
    if label == "oct":
        return lambda values: [int(f"{value:o}") for value in values]
    if label == "bksp":
        return lambda values: [value // 10 for value in values]
    if label.isdecimal():
        # Shift the display left to make room for the appended digits.
        shift, suffix = 10 ** len(label), int(label)
        return lambda values: [value * shift + suffix for value in values]
    if label.startswith("*"):
        factor = int(label[1:])
        return lambda values: [value * factor for value in values]
    if label.startswith("/"):
        divisor = int(label[1:])
        return lambda values: [value // divisor for value in values]
    if "->" in label:
        old, new = label.split("->")
        # Skip values without a match, since the press would not change them.
        return lambda values: [
            int(digits.replace(old, new))
            for digits in map(str, values)
            if old in digits
        ]
    raise ValueError(f"Unknown button label: [{label}]")


def _parse_buttons(text: str) -> list[Button]:
    """Parse every bracketed button label in the puzzle input."""
    return [_make_button(label) for label in re.findall(r"\[(.+?)\]", text)]


def _sum_reachable(
    buttons: list[Button], *, max_presses: float = inf, max_value: float = inf
) -> int:
    """Sum the distinct values reachable from 0.

    Run a breadth-first search one press at a time, expanding only the values
    first seen on the previous press. Drop results above max_value, since such
    a press leaves the display unchanged.

    Args:
        buttons: Available buttons.
        max_presses: Maximum number of button presses.
        max_value: Largest value the display can show.

    Returns:
        Sum of all distinct reachable values, including the initial 0.
    """
    reachable = {0}
    frontier = {0}
    presses = 0
    while frontier and presses < max_presses:
        frontier = {
            value
            for press in buttons
            for value in press(frontier)
            if value <= max_value
        }
        frontier -= reachable
        reachable |= frontier
        presses += 1
    return sum(reachable)


def part_one(text: str) -> int:
    """Sum the values reachable in at most three button presses."""
    return _sum_reachable(_parse_buttons(text), max_presses=3)


def part_two(text: str) -> int:
    """Sum the values reachable in any number of presses on four digits."""
    return _sum_reachable(_parse_buttons(text), max_value=_MAX_DISPLAY_VALUE)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
