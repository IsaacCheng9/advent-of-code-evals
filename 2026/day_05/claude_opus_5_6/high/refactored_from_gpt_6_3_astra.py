"""Solve Advent of Code 2026 Day 5: Rhythmic Factory."""

import sys

MAX_PRESSES = 3
DISPLAY_LIMIT = 10_000


def _parse_buttons(text: str) -> list[str]:
    """Return the button labels without their surrounding brackets."""
    return [token[1:-1] for token in text.split()]


def _press(values: set[int], button: str) -> list[int]:
    """Press one button on each value, omitting replacements that do nothing.

    Handle values in bulk so that each label is decoded once per batch rather
    than once per value.
    """
    if button == "bksp":
        return [value // 10 for value in values]
    if button == "oct":
        return [int(f"{value:o}") for value in values]
    if button[0] == "*":
        factor = int(button[1:])
        return [value * factor for value in values]
    if button[0] == "/":
        divisor = int(button[1:])
        return [value // divisor for value in values]
    if "->" in button:
        old, new = button.split("->")
        return [
            int(digits.replace(old, new))
            for digits in map(str, values)
            if old in digits
        ]

    # Shift the display left to make room for the appended digits.
    shift, suffix = 10 ** len(button), int(button)
    return [value * shift + suffix for value in values]


def part_one(text: str) -> int:
    """Sum the distinct values reachable in at most three presses."""
    buttons = _parse_buttons(text)
    reached = {0}
    frontier = {0}
    for _ in range(MAX_PRESSES):
        frontier = {
            value
            for button in buttons
            for value in _press(frontier, button)
            if value not in reached
        }
        reached |= frontier
    return sum(reached)


def part_two(text: str) -> int:
    """Sum the distinct values reachable on a four-digit display."""
    buttons = _parse_buttons(text)
    reached = {0}
    frontier = {0}
    while frontier:
        # Discard oversized results, as those presses leave the display as is.
        frontier = {
            value
            for button in buttons
            for value in _press(frontier, button)
            if value < DISPLAY_LIMIT and value not in reached
        }
        reached |= frontier
    return sum(reached)


if __name__ == "__main__":
    puzzle_input = sys.stdin.read()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
