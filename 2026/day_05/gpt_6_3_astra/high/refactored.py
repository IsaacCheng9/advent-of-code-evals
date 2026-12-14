"""Solve Advent of Code 2026 Day 5: Rhythmic Factory."""

import sys
from collections.abc import Callable

DISPLAY_LIMIT = 10_000


def _parse_button(label: str) -> Callable[[int], int]:
    """Turn a button label into an operation on the displayed number."""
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

    scale = 10 ** len(label)
    suffix = int(label)
    return lambda value: value * scale + suffix


def _buttons(text: str) -> list[Callable[[int], int]]:
    return [_parse_button(token[1:-1]) for token in text.split()]


def part_one(text: str) -> int:
    """Sum distinct displays reachable in at most three presses."""
    buttons = _buttons(text)
    reached = {0}
    frontier = {0}
    for _ in range(3):
        frontier = {press(value) for value in frontier for press in buttons} - reached
        reached.update(frontier)
    return sum(reached)


def part_two(text: str) -> int:
    """Sum all distinct displays reachable on a four-digit screen."""
    buttons = _buttons(text)
    seen = bytearray(DISPLAY_LIMIT)
    seen[0] = 1
    reached = [0]

    # Use the growing list as a queue to visit each display exactly once.
    for value in reached:
        for press in buttons:
            result = press(value)
            if result < DISPLAY_LIMIT and not seen[result]:
                seen[result] = 1
                reached.append(result)
    return sum(reached)


if __name__ == "__main__":
    text = sys.stdin.read()
    print(part_one(text))
    print(part_two(text))
