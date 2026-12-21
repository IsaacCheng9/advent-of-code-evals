"""Solve Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
from pathlib import Path

MAX_PRESSES = 3
MAX_DISPLAY = 9999


def parse_buttons(text: str) -> list[str]:
    """Extract the label of each bracketed button."""
    return re.findall(r"\[([^\]]+)\]", text)


def press(value: int, button: str) -> int:
    """Return the displayed value after pressing a button.

    Args:
        value: The currently displayed value.
        button: The button label without its brackets.

    Returns:
        The new displayed value.

    Raises:
        ValueError: If the button label is not recognised.
    """
    if button == "oct":
        return int(f"{value:o}")
    if button == "bksp":
        return value // 10
    if button.startswith("*"):
        return value * int(button[1:])
    if button.startswith("/"):
        return value // int(button[1:])
    if "->" in button:
        old, new = button.split("->")
        return int(str(value).replace(old, new))
    if button.isdecimal():
        # Converting back to an integer drops the leading zero when the
        # display showed 0, which matches the replacement rule.
        return int(f"{value}{button}")
    raise ValueError(f"Unknown button: [{button}]")


def reachable_values(
    buttons: list[str],
    max_presses: int | None = None,
    max_value: int | None = None,
) -> set[int]:
    """Find every value reachable from 0.

    Args:
        buttons: The available button labels.
        max_presses: The maximum number of presses, or None for no limit.
        max_value: The largest value the screen can display, or None for no
            limit. At least one limit is needed to guarantee termination.

    Returns:
        The distinct reachable values, including the initial 0.
    """
    seen = {0}
    frontier = {0}
    presses = 0
    while frontier and (max_presses is None or presses < max_presses):
        # Only expand values first reached on the previous press, as earlier
        # values have already had every button applied to them.
        frontier = {
            press(value, button) for value in frontier for button in buttons
        } - seen
        if max_value is not None:
            # A press that overflows the screen does nothing, so it leads back
            # to a value that has already been seen and can be dropped.
            frontier = {value for value in frontier if value <= max_value}
        seen |= frontier
        presses += 1
    return seen


def part_one(text: str) -> int | str:
    """Sum the distinct values reachable in at most three presses."""
    return sum(reachable_values(parse_buttons(text), max_presses=MAX_PRESSES))


def part_two(text: str) -> int | str:
    """Sum the distinct values reachable on a four-digit screen."""
    return sum(reachable_values(parse_buttons(text), max_value=MAX_DISPLAY))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
