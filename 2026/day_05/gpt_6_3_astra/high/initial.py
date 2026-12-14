"""Solve Advent of Code 2026 Day 5: Rhythmic Factory."""

import sys


def _buttons(text: str) -> list[str]:
    return [token[1:-1] for token in text.split()]


def _press(value: int, button: str) -> int:
    """Apply a button with its surrounding brackets removed."""
    if button == "bksp":
        return value // 10
    if button == "oct":
        return int(f"{value:o}")
    if button.startswith("*"):
        return value * int(button[1:])
    if button.startswith("/"):
        return value // int(button[1:])
    if "->" in button:
        old, new = button.split("->")
        return int(str(value).replace(old, new))
    return int(f"{value}{button}")


def part_one(text: str) -> int:
    """Sum the distinct displays reachable in up to three presses."""
    buttons = _buttons(text)
    reached = {0}
    for _ in range(3):
        reached |= {_press(value, button) for value in reached for button in buttons}
    return sum(reached)


def part_two(text: str) -> int:
    """Sum all distinct displays reachable with a four-digit screen."""
    buttons = _buttons(text)
    reached = {0}
    pending = [0]
    while pending:
        value = pending.pop()
        for button in buttons:
            result = _press(value, button)
            if result < 10_000 and result not in reached:
                reached.add(result)
                pending.append(result)
    return sum(reached)


if __name__ == "__main__":
    text = sys.stdin.read()
    print(part_one(text))
    print(part_two(text))
