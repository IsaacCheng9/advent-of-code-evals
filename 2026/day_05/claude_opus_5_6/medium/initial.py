"""Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
from pathlib import Path

MAX_PRESSES = 3
MAX_VALUE = 9999


def press(button: str, value: int) -> int:
    """Return the displayed value after pressing a button."""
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
    # Converting to int drops the leading zero when the display shows 0.
    return int(f"{value}{button}")


def part_one(text: str) -> int | str:
    """Sum the distinct values reachable in at most three presses."""
    buttons = re.findall(r"\[(.+?)\]", text)
    seen = {0}
    frontier = {0}
    for _ in range(MAX_PRESSES):
        frontier = {press(b, v) for v in frontier for b in buttons} - seen
        seen |= frontier
    return sum(seen)


def part_two(text: str) -> int | str | None:
    """Sum the distinct values reachable in any number of presses."""
    buttons = re.findall(r"\[(.+?)\]", text)
    seen = {0}
    stack = [0]
    while stack:
        value = stack.pop()
        for button in buttons:
            result = press(button, value)
            # Skip oversized results because the button then does nothing.
            if result <= MAX_VALUE and result not in seen:
                seen.add(result)
                stack.append(result)
    return sum(seen)


if __name__ == "__main__":
    puzzle = (Path(__file__).parents[2] / "input.txt").read_text()
    print(part_one(puzzle))
    print(part_two(puzzle))
