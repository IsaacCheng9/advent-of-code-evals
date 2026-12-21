"""Solve Advent of Code 2026 Day 5: Rhythmic Factory."""

from collections.abc import Callable
from math import inf
from pathlib import Path

type Button = Callable[[int], int]


def parse_button(label: str) -> Button:
    """Return the function that a button applies to the displayed value.

    Args:
        label: The button label without its surrounding brackets.

    Returns:
        A function mapping the displayed value to the value after a press.
    """
    if label == "oct":
        return lambda value: int(f"{value:o}")
    if label == "bksp":
        return lambda value: value // 10
    if "->" in label:
        old, new = label.split("->")
        return lambda value: int(str(value).replace(old, new))
    if label.startswith("*"):
        factor = int(label[1:])
        return lambda value: value * factor
    if label.startswith("/"):
        divisor = int(label[1:])
        return lambda value: value // divisor

    # Shift the value left to make room for the appended digits. This also
    # replaces a displayed 0, as shifting it leaves only the new digits.
    shift = 10 ** len(label)
    suffix = int(label)
    return lambda value: value * shift + suffix


def parse_buttons(text: str) -> list[Button]:
    """Return the function for each bracketed button in the puzzle input."""
    return [parse_button(token.strip("[]")) for token in text.split()]


def find_reachable(
    buttons: list[Button],
    *,
    max_presses: float = inf,
    max_value: float = inf,
) -> set[int]:
    """Return every value reachable from 0 using a breadth-first search.

    At least one limit must be finite to guarantee that the search ends.

    Args:
        buttons: The functions applied by the available buttons.
        max_presses: The maximum number of button presses.
        max_value: The largest value that fits on the screen. A press that
            would exceed it does nothing.

    Returns:
        The distinct reachable values, including the initial 0.
    """
    reachable = {0}
    frontier = {0}
    presses = 0
    while frontier and presses < max_presses:
        # Keep only new values so that each one is expanded exactly once.
        frontier = {
            result
            for press in buttons
            for value in frontier
            if (result := press(value)) <= max_value
        } - reachable
        reachable |= frontier
        presses += 1
    return reachable


def part_one(text: str) -> int:
    """Return the sum of distinct values reachable in at most 3 presses."""
    return sum(find_reachable(parse_buttons(text), max_presses=3))


def part_two(text: str) -> int:
    """Return the sum of distinct values reachable on a four-digit screen."""
    return sum(find_reachable(parse_buttons(text), max_value=9999))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
