"""Solve Advent of Code 2026 Day 5: Rhythmic Factory."""

from collections.abc import Callable
from pathlib import Path

MAX_PRESSES = 3
MAX_DISPLAY = 9999

type Button = Callable[[int], int]


def parse_button(label: str) -> Button:
    """Convert a button label into a function that updates the display.

    Args:
        label: The button label without its brackets.

    Returns:
        A function mapping the displayed value to the value after a press.

    Raises:
        ValueError: If the button label is not recognised.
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
    # Shift the displayed digits left to make room for the appended number. A
    # displayed 0 shifts to 0, so the number replaces it as required.
    shift = 10 ** len(label)
    number = int(label)
    return lambda value: value * shift + number


def parse_buttons(text: str) -> list[Button]:
    """Parse the space-separated, bracketed buttons."""
    return [parse_button(label.strip("[]")) for label in text.split()]


def press_each(buttons: list[Button], values: set[int]) -> set[int]:
    """Return every result of pressing one button on one of the values."""
    return {button(value) for button in buttons for value in values}


def part_one(text: str) -> int:
    """Sum the distinct values reachable in at most three presses."""
    buttons = parse_buttons(text)
    reachable = {0}
    for _ in range(MAX_PRESSES):
        reachable |= press_each(buttons, reachable)
    return sum(reachable)


def part_two(text: str) -> int:
    """Sum the distinct values reachable on a four-digit screen."""
    buttons = parse_buttons(text)
    reachable = {0}
    frontier = {0}
    while frontier:
        # Drop overflowing results, as those presses leave the display
        # unchanged, then press buttons only on values not seen before.
        results = press_each(buttons, frontier)
        frontier = {value for value in results if value <= MAX_DISPLAY}
        frontier -= reachable
        reachable |= frontier
    return sum(reachable)


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
