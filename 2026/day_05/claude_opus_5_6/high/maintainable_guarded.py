"""Solve Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
from collections.abc import Callable
from math import inf
from pathlib import Path

type Button = Callable[[int], int]


def parse_button(label: str) -> Button:
    """Return the function that a button applies to the displayed value.

    Args:
        label: The button label without its surrounding brackets.

    Returns:
        A function from the current displayed value to the new one.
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
    # Converting back to an integer drops the leading zero when appending to 0.
    return lambda value: int(f"{value}{label}")


def parse_buttons(text: str) -> list[Button]:
    """Return the function for each bracketed button in the input."""
    return [parse_button(label) for label in re.findall(r"\[(.+?)\]", text)]


def reachable_values(
    buttons: list[Button], max_presses: float = inf, max_value: float = inf
) -> set[int]:
    """Return every value reachable from 0 within the given limits.

    Args:
        buttons: The available buttons.
        max_presses: The most presses allowed.
        max_value: The largest value the screen can display. A press that would
            exceed it does nothing.

    Returns:
        The distinct reachable values, including the initial 0.
    """
    seen = {0}
    frontier = {0}
    presses = 0
    # Each pass finds the values that need exactly one more press.
    while frontier and presses < max_presses:
        frontier = {
            result
            for value in frontier
            for press in buttons
            if (result := press(value)) <= max_value
        } - seen
        seen |= frontier
        presses += 1
    return seen


def part_one(text: str) -> int:
    """Return the sum of distinct values reachable in at most 3 presses."""
    return sum(reachable_values(parse_buttons(text), max_presses=3))


def part_two(text: str) -> int:
    """Return the sum of distinct values reachable on a four-digit screen."""
    return sum(reachable_values(parse_buttons(text), max_value=9999))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
