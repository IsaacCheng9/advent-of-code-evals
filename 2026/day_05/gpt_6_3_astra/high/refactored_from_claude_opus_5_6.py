"""Solve Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
from collections.abc import Callable
from pathlib import Path

type Button = Callable[[int], int]

SCREEN_SIZE = 10_000


def _parse_button(label: str) -> Button:
    """Bind the operands once so each press only transforms the display."""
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

    # Shift by the label width to preserve leading zeros in appended digits.
    scale = 10 ** len(label)
    suffix = int(label)
    return lambda value: value * scale + suffix


def _buttons(text: str) -> list[Button]:
    return [_parse_button(label) for label in re.findall(r"\[([^]]+)\]", text)]


def part_one(text: str) -> int:
    """Sum distinct values reachable in at most three presses."""
    buttons = _buttons(text)
    seen = {0}
    frontier = {0}
    for _ in range(3):
        # Only expand values first reached at the previous depth.
        frontier = {press(value) for value in frontier for press in buttons} - seen
        seen.update(frontier)
    return sum(seen)


def part_two(text: str) -> int:
    """Sum distinct values reachable on a four-digit display."""
    buttons = _buttons(text)
    seen = bytearray(SCREEN_SIZE)
    seen[0] = 1
    pending = [0]
    total = 0
    while pending:
        value = pending.pop()
        for press in buttons:
            result = press(value)
            # Ignore overflow since it leaves the display unchanged.
            if result < SCREEN_SIZE and not seen[result]:
                seen[result] = 1
                pending.append(result)
                total += result
    return total


if __name__ == "__main__":
    puzzle_input = Path(__file__).with_name("input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
