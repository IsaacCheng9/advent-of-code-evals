"""Solve Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
from collections.abc import Callable
from math import inf
from pathlib import Path

type Button = Callable[[int], int]

MAX_PRESSES = 3
MAX_SCREEN_VALUE = 9999


def parse_button(label: str) -> Button:
    """Return the function that a button applies to the displayed value.

    Args:
        label: The button label without its surrounding brackets.

    Returns:
        A function mapping the current value to the value after one press.
    """
    if label == "oct":
        return lambda value: int(f"{value:o}")
    if label == "bksp":
        return lambda value: value // 10
    if "->" in label:
        old, new = label.split("->")
        return lambda value: int(str(value).replace(old, new))

    if label[0] in "*/":
        operand = int(label[1:])
        if label[0] == "*":
            return lambda value: value * operand
        return lambda value: value // operand

    # Append digits by shifting the value left, which also replaces a 0.
    digits, shift = int(label), 10 ** len(label)
    return lambda value: value * shift + digits


def parse_buttons(text: str) -> list[Button]:
    """Return the function for each bracketed button in the input."""
    return [parse_button(label) for label in re.findall(r"\[(.+?)\]", text)]


def sum_reachable(
    buttons: list[Button],
    *,
    max_presses: float = inf,
    max_value: float = inf,
) -> int:
    """Return the sum of distinct values reachable from 0.

    Run a breadth-first search where each round is one more button press. At
    least one limit must be finite for the search to be sure to finish.

    Args:
        buttons: The functions applied by the available buttons.
        max_presses: The maximum number of button presses.
        max_value: The largest value that the screen can display.

    Returns:
        The sum of all reachable values, counting each value once.
    """
    seen = {0}
    frontier = {0}
    presses = 0
    while frontier and presses < max_presses:
        # Drop overflowing results, as those presses leave the value unchanged.
        frontier = {
            result
            for press in buttons
            for value in frontier
            if (result := press(value)) <= max_value
        } - seen
        seen |= frontier
        presses += 1
    return sum(seen)


def part_one(text: str) -> int:
    """Return the sum of distinct values reachable in at most 3 presses."""
    return sum_reachable(parse_buttons(text), max_presses=MAX_PRESSES)


def part_two(text: str) -> int:
    """Return the sum of distinct values reachable on a four-digit screen."""
    return sum_reachable(parse_buttons(text), max_value=MAX_SCREEN_VALUE)


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
