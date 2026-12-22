"""Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
from collections.abc import Callable
from pathlib import Path

type Button = Callable[[int], int]

INITIAL_VALUE = 0
PART_ONE_MAX_PRESSES = 3
PART_TWO_MAX_VALUE = 9999


def parse_button(label: str) -> Button:
    """Convert a button label, without its brackets, to its operation."""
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
    # Converting to int drops the leading zero when the display shows 0.
    return lambda value: int(f"{value}{label}")


def parse_buttons(text: str) -> list[Button]:
    """Parse every bracketed button in the puzzle input."""
    return [parse_button(label) for label in re.findall(r"\[(.+?)\]", text)]


def press_all(values: set[int], buttons: list[Button]) -> set[int]:
    """Return every result of pressing one button on one of the values."""
    return {button(value) for value in values for button in buttons}


def part_one(text: str) -> int:
    """Sum the distinct values reachable in at most three presses."""
    buttons = parse_buttons(text)
    reached = {INITIAL_VALUE}
    for _ in range(PART_ONE_MAX_PRESSES):
        reached |= press_all(reached, buttons)
    return sum(reached)


def part_two(text: str) -> int:
    """Sum the distinct values reachable in any number of presses."""
    buttons = parse_buttons(text)
    reached = {INITIAL_VALUE}
    frontier = reached
    while frontier:
        # Drop oversized results because such a press leaves the display as is.
        displayable = {
            value
            for value in press_all(frontier, buttons)
            if value <= PART_TWO_MAX_VALUE
        }
        frontier = displayable - reached
        reached = reached | frontier
    return sum(reached)


if __name__ == "__main__":
    puzzle = (Path(__file__).parents[2] / "input.txt").read_text()
    print(part_one(puzzle))
    print(part_two(puzzle))
