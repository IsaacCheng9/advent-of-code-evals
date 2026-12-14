"""Solve Advent of Code 2026 Day 5, Rhythmic Factory."""

import sys


def _press(value: int, button: str) -> int:
    """Apply one button label without its surrounding brackets."""
    if button == "oct":
        return int(format(value, "o"))
    if button == "bksp":
        return value // 10
    if button.startswith("*"):
        return value * int(button[1:])
    if button.startswith("/"):
        return value // int(button[1:])
    if "->" in button:
        old, new = button.split("->")
        return int(str(value).replace(old, new))
    return int(str(value) + button)


def part_one(text: str) -> int | str:
    """Sum the distinct values reachable in at most three button presses."""
    buttons = [token[1:-1] for token in text.split()]
    values = {0}
    for _ in range(3):
        values |= {_press(value, button) for value in values for button in buttons}
    return sum(values)


def part_two(text: str) -> int | str:
    """Sum all reachable values on the four-digit display."""
    buttons = [token[1:-1] for token in text.split()]
    seen = {0}
    pending = [0]
    while pending:
        value = pending.pop()
        for button in buttons:
            result = _press(value, button)
            if result < 10_000 and result not in seen:
                seen.add(result)
                pending.append(result)
    return sum(seen)


if __name__ == "__main__":
    text = sys.stdin.read()
    print(part_one(text))
    print(part_two(text))
