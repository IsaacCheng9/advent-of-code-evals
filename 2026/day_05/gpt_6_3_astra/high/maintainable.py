"""Solve Advent of Code 2026 Day 5: Rhythmic Factory."""

import sys
from collections.abc import Callable


def _parse_button(token: str) -> Callable[[int], int]:
    """Turn a bracketed button label into a display operation."""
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
    return lambda value: int(f"{value}{label}")


def _reachable_sum(
    text: str, *, max_presses: int | None = None, max_display: int | None = None
) -> int:
    """Explore one press at a time and sum all distinct displays.

    Expand each display only on its first visit, when it has the most
    presses remaining. Ignore overflow because it leaves the display unchanged.

    Args:
        text: Whitespace-separated button labels.
        max_presses: Stop after this many presses, or explore until exhausted.
        max_display: Ignore results above this value, or allow any display.
    """
    buttons = [_parse_button(token) for token in text.split()]
    reached = {0}
    frontier = {0}
    presses = 0

    while frontier and (max_presses is None or presses < max_presses):
        next_frontier = set()
        for value in frontier:
            for press in buttons:
                result = press(value)
                if max_display is not None and result > max_display:
                    continue
                if result not in reached:
                    next_frontier.add(result)

        reached.update(next_frontier)
        frontier = next_frontier
        presses += 1

    return sum(reached)


def part_one(text: str) -> int:
    """Sum the distinct displays reachable in at most three presses."""
    return _reachable_sum(text, max_presses=3)


def part_two(text: str) -> int:
    """Sum the distinct displays reachable on a four-digit screen."""
    return _reachable_sum(text, max_display=9_999)


if __name__ == "__main__":
    text = sys.stdin.read()
    print(part_one(text))
    print(part_two(text))
