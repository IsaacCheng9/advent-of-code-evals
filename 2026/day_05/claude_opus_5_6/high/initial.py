"""Solve Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
from pathlib import Path


def press(button: str, value: int) -> int:
    """Return the displayed value after pressing a button.

    Args:
        button: The button label without its surrounding brackets.
        value: The value currently on the screen.

    Returns:
        The new value on the screen.
    """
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
    # Converting back to an integer drops the leading zero when appending to 0.
    return int(f"{value}{button}")


def parse_buttons(text: str) -> list[str]:
    """Return the button labels without their surrounding brackets."""
    return re.findall(r"\[(.+?)\]", text)


def reachable_in_presses(buttons: list[str], max_presses: int) -> set[int]:
    """Return every value reachable from 0 in at most `max_presses` presses."""
    seen = {0}
    frontier = {0}
    for _ in range(max_presses):
        frontier = {
            press(button, value) for value in frontier for button in buttons
        } - seen
        seen |= frontier
    return seen


def reachable_on_screen(buttons: list[str], max_value: int) -> set[int]:
    """Return every value reachable from 0 without exceeding `max_value`."""
    seen = {0}
    stack = [0]
    while stack:
        value = stack.pop()
        for button in buttons:
            result = press(button, value)
            # A press that overflows the screen does nothing, so skip it.
            if result <= max_value and result not in seen:
                seen.add(result)
                stack.append(result)
    return seen


def part_one(text: str) -> int | str:
    """Return the sum of distinct values reachable in at most 3 presses."""
    return sum(reachable_in_presses(parse_buttons(text), 3))


def part_two(text: str) -> int | str | None:
    """Return the sum of distinct values reachable on a four-digit screen."""
    return sum(reachable_on_screen(parse_buttons(text), 9999))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
