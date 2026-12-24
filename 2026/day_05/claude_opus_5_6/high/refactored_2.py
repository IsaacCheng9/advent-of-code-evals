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
        A function mapping the displayed value to the value after a press.
    """
    if label == "oct":
        return lambda value: int(f"{value:o}")
    if label == "bksp":
        return lambda value: value // 10
    if "->" in label:
        old, new = label.split("->")
        return lambda value: int(str(value).replace(old, new))
    if label[0] == "*":
        factor = int(label[1:])
        return lambda value: value * factor
    if label[0] == "/":
        divisor = int(label[1:])
        return lambda value: value // divisor

    # Shift the value left to make room for the appended digits.
    shift, digits = 10 ** len(label), int(label)
    return lambda value: value * shift + digits


def sum_reachable(
    text: str, *, max_presses: float = inf, max_value: float = inf
) -> int:
    """Return the sum of distinct values reachable from 0.

    At least one limit must be finite to guarantee that the search ends.

    Args:
        text: The puzzle input listing the available buttons.
        max_presses: The maximum number of button presses.
        max_value: The largest value the screen can display. Presses that
            would exceed it do nothing.

    Returns:
        The sum of every distinct reachable value, including 0.
    """
    buttons = [parse_button(label) for label in re.findall(r"\[(.+?)\]", text)]
    seen = {0}
    frontier = {0}
    presses = 0
    # Search breadth-first, expanding only the values new to each round.
    while frontier and presses < max_presses:
        frontier = {
            result
            for button in buttons
            for value in frontier
            if (result := button(value)) <= max_value
        } - seen
        seen |= frontier
        presses += 1
    return sum(seen)


def part_one(text: str) -> int:
    """Return the sum of values reachable in at most three presses."""
    return sum_reachable(text, max_presses=MAX_PRESSES)


def part_two(text: str) -> int:
    """Return the sum of values reachable on a four-digit screen."""
    return sum_reachable(text, max_value=MAX_SCREEN_VALUE)


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
