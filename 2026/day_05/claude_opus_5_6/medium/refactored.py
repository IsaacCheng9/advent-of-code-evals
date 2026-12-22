"""Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
from collections.abc import Callable
from pathlib import Path

type Button = Callable[[int], int]

MAX_PRESSES = 3
MAX_DISPLAY = 9999


def parse_button(label: str) -> Button:
    """Compile a button label into a function on the displayed value."""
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

    # Append digits by shifting the value left to make room for them.
    shift = 10 ** len(label)
    digits = int(label)
    return lambda value: value * shift + digits


def parse_buttons(text: str) -> list[Button]:
    """Compile every bracketed button in the puzzle input."""
    return [parse_button(label) for label in re.findall(r"\[(.+?)\]", text)]


def press_all(buttons: list[Button], values: set[int]) -> set[int]:
    """Return every result of pressing any one button on any value."""
    return {press(value) for press in buttons for value in values}


def part_one(text: str) -> int:
    """Sum the distinct values reachable in at most three presses."""
    buttons = parse_buttons(text)
    seen = frontier = {0}
    for _ in range(MAX_PRESSES):
        frontier = press_all(buttons, frontier) - seen
        seen = seen | frontier
    return sum(seen)


def part_two(text: str) -> int:
    """Sum the distinct values reachable within the four-digit display."""
    buttons = parse_buttons(text)
    # Mark every displayable value as unseen. Oversized results are never in
    # this set, so the intersection below drops them along with repeats.
    unseen = set(range(1, MAX_DISPLAY + 1))
    frontier = {0}
    total = 0
    while frontier:
        frontier = press_all(buttons, frontier) & unseen
        unseen -= frontier
        total += sum(frontier)
    return total


if __name__ == "__main__":
    puzzle = (Path(__file__).parents[2] / "input.txt").read_text()
    print(part_one(puzzle))
    print(part_two(puzzle))
