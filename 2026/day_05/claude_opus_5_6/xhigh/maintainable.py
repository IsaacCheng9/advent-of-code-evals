"""Solve Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
from collections.abc import Callable
from math import inf
from pathlib import Path

MAX_PRESSES = 3
MAX_DISPLAY = 9999

# Map the displayed value to the value shown after a press.
type Button = Callable[[int], int]


def parse_buttons(text: str) -> list[Button]:
    """Parse every bracketed button in the puzzle input."""
    return [parse_button(label) for label in re.findall(r"\[(.+?)\]", text)]


def parse_button(label: str) -> Button:
    """Convert a button label into the operation it performs.

    Args:
        label: The text inside the button's brackets.

    Returns:
        A function from the current displayed value to the next one.

    Raises:
        ValueError: If the label is not recognised.
    """
    if label == "oct":
        return lambda value: int(f"{value:o}")
    if label == "bksp":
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
    if label.isdecimal():
        # Converting to an integer drops the leading zero left by appending
        # to a displayed 0, which the puzzle says is replaced instead.
        return lambda value: int(f"{value}{label}")
    raise ValueError(f"Unknown button: [{label}]")


def reachable_values(
    buttons: list[Button],
    *,
    max_presses: float = inf,
    max_value: float = inf,
) -> set[int]:
    """Find every value reachable from 0 with a breadth-first search.

    Set at least one limit, as the search may otherwise never finish.

    Args:
        buttons: The available buttons.
        max_presses: The maximum number of button presses.
        max_value: The largest value the screen can display.

    Returns:
        The distinct reachable values, including the initial 0.
    """
    reached = {0}
    frontier = {0}
    presses = 0
    while frontier and presses < max_presses:
        results = {button(value) for value in frontier for button in buttons}
        # Drop overflowing results, as those presses leave the screen on a
        # value that has already been reached.
        frontier = {value for value in results if value <= max_value} - reached
        reached |= frontier
        presses += 1
    return reached


def part_one(text: str) -> int:
    """Sum the distinct values reachable in at most three presses."""
    return sum(reachable_values(parse_buttons(text), max_presses=MAX_PRESSES))


def part_two(text: str) -> int:
    """Sum the distinct values reachable on a four-digit screen."""
    return sum(reachable_values(parse_buttons(text), max_value=MAX_DISPLAY))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
