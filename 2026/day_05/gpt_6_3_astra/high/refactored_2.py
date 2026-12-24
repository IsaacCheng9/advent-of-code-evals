"""Solve Advent of Code 2026 Day 5: Rhythmic Factory."""

import sys
from collections.abc import Callable


def _parse_button(token: str) -> Callable[[int], int]:
    """Parse a bracketed button once and return its display operation."""
    label = token[1:-1]
    if label == "bksp":
        return lambda value: value // 10
    if label == "oct":
        return lambda value: int(f"{value:o}")
    if label.startswith("*"):
        factor = int(label[1:])
        return lambda value: value * factor
    if label.startswith("/"):
        divisor = int(label[1:])
        return lambda value: value // divisor
    if "->" in label:
        old, new = label.split("->")
        return lambda value: int(str(value).replace(old, new))

    # Preserve the width of the appended digits, including leading zeroes.
    scale = 10 ** len(label)
    suffix = int(label)
    return lambda value: value * scale + suffix


def part_one(text: str) -> int:
    """Sum distinct displays reachable in at most three presses."""
    buttons = [_parse_button(token) for token in text.split()]
    reached = {0}
    frontier = {0}
    for _ in range(3):
        # Expand each display only at its shortest distance from zero.
        frontier = {press(value) for value in frontier for press in buttons} - reached
        reached.update(frontier)
    return sum(reached)


def part_two(text: str) -> int:
    """Sum all reachable displays that fit on the four-digit screen."""
    buttons = [_parse_button(token) for token in text.split()]
    reached = {0}
    pending = [0]
    while pending:
        value = pending.pop()
        for press in buttons:
            result = press(value)
            if result < 10_000 and result not in reached:
                reached.add(result)
                pending.append(result)
    return sum(reached)


if __name__ == "__main__":
    text = sys.stdin.read()
    print(part_one(text))
    print(part_two(text))
