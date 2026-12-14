"""Solve Advent of Code 2026 Day 5, Rhythmic Factory."""

import sys
from collections.abc import Callable

DISPLAY_LIMIT = 10_000


def _parse_button(token: str) -> Callable[[int], int]:
    """Turn a bracketed button label into a reusable display operation."""
    label = token[1:-1]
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

    scale = 10 ** len(label)
    suffix = int(label)
    return lambda value: value * scale + suffix


def part_one(text: str) -> int:
    """Sum the distinct values reachable in at most three button presses."""
    buttons = [_parse_button(token) for token in text.split()]
    seen = {0}
    frontier = {0}
    for _ in range(3):
        frontier = {press(value) for value in frontier for press in buttons} - seen
        seen.update(frontier)
    return sum(seen)


def part_two(text: str) -> int:
    """Sum all reachable values on the four-digit display."""
    buttons = [_parse_button(token) for token in text.split()]
    seen = [False] * DISPLAY_LIMIT
    seen[0] = True
    pending = [0]
    total = 0
    while pending:
        value = pending.pop()
        total += value
        for press in buttons:
            result = press(value)
            if result < DISPLAY_LIMIT and not seen[result]:
                seen[result] = True
                pending.append(result)
    return total


if __name__ == "__main__":
    text = sys.stdin.read()
    print(part_one(text))
    print(part_two(text))
