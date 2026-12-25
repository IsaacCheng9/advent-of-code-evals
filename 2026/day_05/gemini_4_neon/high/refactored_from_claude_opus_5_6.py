"""Solve Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
import sys
from collections.abc import Callable
from pathlib import Path

type Button = Callable[[int], int]

BUTTON_PATTERN = re.compile(r"\[([^\]]+)\]")
PART_ONE_MAX_PRESSES = 3
MAX_SCREEN_VALUE = 9999


def _compile_button(label: str) -> Button:
    """Compile a single button label into a state transition function.

    Args:
        label: Button label without its surrounding brackets.

    Returns:
        A callable mapping the current screen value to the next value.

    Raises:
        ValueError: If the label does not match any supported button format.
    """
    if label == "oct":
        return lambda value: int(f"{value:o}")

    if label == "bksp":
        return lambda value: value // 10

    if label.startswith("*") and label[1:].isdigit():
        factor = int(label[1:])
        return lambda value: value * factor

    if label.startswith("/") and label[1:].isdigit():
        divisor = int(label[1:])
        if divisor == 0:
            raise ValueError(f"Division by zero in button: [{label}]")
        return lambda value: value // divisor

    if "->" in label:
        old, new = label.split("->", maxsplit=1)
        if old.isdigit() and new.isdigit():

            def replace_digits(value: int) -> int:
                digits = str(value)
                return int(digits.replace(old, new)) if old in digits else value

            return replace_digits

    if label.isdigit():
        # Appending digits to 0 replaces 0, which matches 0 * scale + suffix.
        scale = 10 ** len(label)
        suffix = int(label)
        return lambda value: value * scale + suffix

    raise ValueError(f"Unsupported button label: [{label}]")


def parse_buttons(text: str) -> list[Button]:
    """Parse and compile distinct button definitions from puzzle input.

    Args:
        text: Puzzle input containing bracketed button labels.

    Returns:
        Compiled transition functions for each distinct button label.

    Raises:
        ValueError: If any bracketed label is not a valid button.
    """
    labels = dict.fromkeys(BUTTON_PATTERN.findall(text))
    return [_compile_button(label) for label in labels]


def reachable_within_presses(
    buttons: list[Button],
    max_presses: int,
) -> set[int]:
    """Return every value reachable from 0 in at most `max_presses` presses.

    Args:
        buttons: Compiled button transition functions.
        max_presses: Maximum number of button presses allowed.

    Returns:
        Set of all distinct values reachable within `max_presses` presses.
    """
    seen = {0}
    frontier = {0}
    for _ in range(max_presses):
        frontier = {button(value) for value in frontier for button in buttons} - seen
        if not frontier:
            break
        seen |= frontier
    return seen


def sum_reachable_bounded(buttons: list[Button], max_value: int) -> int:
    """Return the sum of distinct values reachable from 0 up to `max_value`.

    Uses a dense bytearray for visited tracking since the state space is
    bounded to ``0..max_value``.

    Args:
        buttons: Compiled button transition functions.
        max_value: Inclusive upper bound on displayable screen values.

    Returns:
        Sum of all distinct reachable values in ``0..max_value``.
    """
    seen = bytearray(max_value + 1)
    seen[0] = 1
    stack = [0]
    total = 0
    while stack:
        value = stack.pop()
        for button in buttons:
            result = button(value)
            # A press that exceeds the screen limit does nothing.
            if result <= max_value and not seen[result]:
                seen[result] = 1
                total += result
                stack.append(result)
    return total


def part_one(text: str) -> int:
    """Return the sum of distinct values reachable in at most 3 presses.

    Args:
        text: Raw puzzle input defining the available buttons.

    Returns:
        Sum of every distinct number reachable in at most three presses.
    """
    buttons = parse_buttons(text)
    return sum(reachable_within_presses(buttons, PART_ONE_MAX_PRESSES))


def part_two(text: str) -> int:
    """Return the sum of distinct values reachable on a four-digit screen.

    Args:
        text: Raw puzzle input defining the available buttons.

    Returns:
        Sum of every distinct number reachable without exceeding 9999.
    """
    buttons = parse_buttons(text)
    return sum_reachable_bounded(buttons, MAX_SCREEN_VALUE)


if __name__ == "__main__":
    input_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).with_name("input.txt")
    )
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
