"""Solve Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
from collections.abc import Callable
from pathlib import Path

type Button = Callable[[int], int]

INITIAL_VALUE = 0
PART_ONE_MAX_PRESSES = 3
PART_TWO_MAX_VALUE = 9999


def parse_button(label: str) -> Button:
    """Return the operation that a button applies to the displayed value.

    Args:
        label: The button label without its surrounding brackets.

    Returns:
        A function mapping the displayed value to the value after a press.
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
    """Return the operation for each bracketed button in the puzzle input."""
    return [parse_button(label) for label in re.findall(r"\[(.+?)\]", text)]


def find_reachable_values(
    buttons: list[Button],
    *,
    max_presses: int | None = None,
    max_value: int | None = None,
) -> set[int]:
    """Return every value reachable from the initial value.

    Search breadth-first, so that each round adds the values that need exactly
    one more press than those in the previous round. At least one limit is
    normally needed for the search to terminate.

    Args:
        buttons: The operations of the available buttons.
        max_presses: The most presses allowed, or None for no limit.
        max_value: The largest value the screen can show, or None for no limit.

    Returns:
        The distinct reachable values, including the initial value.
    """
    reachable = {INITIAL_VALUE}
    frontier = {INITIAL_VALUE}
    presses = 0
    while frontier and (max_presses is None or presses < max_presses):
        results = {press(value) for value in frontier for press in buttons}
        if max_value is not None:
            # A press that overflows the screen does nothing, so it never
            # leads to a new value.
            results = {value for value in results if value <= max_value}
        frontier = results - reachable
        reachable |= frontier
        presses += 1
    return reachable


def part_one(text: str) -> int:
    """Return the sum of distinct values reachable in at most three presses."""
    buttons = parse_buttons(text)
    return sum(find_reachable_values(buttons, max_presses=PART_ONE_MAX_PRESSES))


def part_two(text: str) -> int:
    """Return the sum of distinct values reachable on a four-digit screen."""
    buttons = parse_buttons(text)
    return sum(find_reachable_values(buttons, max_value=PART_TWO_MAX_VALUE))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
