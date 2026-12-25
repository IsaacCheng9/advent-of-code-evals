"""Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
from collections.abc import Callable, Sequence
from pathlib import Path

type Button = Callable[[int], int]

_BUTTON_PATTERN = re.compile(r"\[([^\]]+)\]")
_INITIAL_VALUE = 0
_PART_ONE_MAX_PRESSES = 3
_MAX_DISPLAY_VALUE = 9999


def _to_octal_digits(value: int) -> int:
    """Interpret the octal digits of value as a base-10 integer."""
    return int(f"{value:o}")


def _backspace(value: int) -> int:
    """Drop the rightmost decimal digit, returning 0 for single digits."""
    return value // 10


def _make_multiply(factor: int) -> Button:
    def multiply(value: int) -> int:
        return value * factor

    return multiply


def _make_divide(divisor: int) -> Button:
    if divisor == 0:
        raise ValueError("Division button cannot divide by zero.")

    def divide(value: int) -> int:
        return value // divisor

    return divide


def _make_replace(source: str, target: str) -> Button:
    def replace_digits(value: int) -> int:
        return int(str(value).replace(source, target))

    return replace_digits


def _make_append(digits: str) -> Button:
    # Shift by 10**len(digits) so appending to 0 also replaces it with digits.
    place_shift = 10 ** len(digits)
    suffix = int(digits)

    def append_digits(value: int) -> int:
        return value * place_shift + suffix

    return append_digits


def parse_button(label: str) -> Button:
    """Parse one unbracketed button label into a transition function.

    Args:
        label: Text inside square brackets, such as 'oct', '*7', or '1->9'.

    Returns:
        Function mapping the current displayed integer to the next value.

    Raises:
        ValueError: If the button label is not a valid microwave operation.
    """
    if label == "oct":
        return _to_octal_digits
    if label == "bksp":
        return _backspace
    if label.startswith("*") and label[1:].isdecimal():
        return _make_multiply(int(label[1:]))
    if label.startswith("/") and label[1:].isdecimal():
        return _make_divide(int(label[1:]))
    if "->" in label:
        source, target = label.split("->", maxsplit=1)
        if source.isdecimal() and target.isdecimal():
            return _make_replace(source, target)
    if label.isdecimal():
        return _make_append(label)
    raise ValueError(f"Unknown button label: [{label}]")


def parse_buttons(text: str) -> list[Button]:
    """Parse all bracketed button definitions from puzzle input text.

    Args:
        text: Raw puzzle input containing bracketed button labels.

    Returns:
        List of button transition functions in input order.

    Raises:
        ValueError: If any bracketed label is not a valid microwave operation.
    """
    return [parse_button(label) for label in _BUTTON_PATTERN.findall(text)]


def reachable_values(
    buttons: Sequence[Button],
    *,
    max_presses: int | None = None,
    max_value: int | None = None,
) -> set[int]:
    """Find every value reachable from 0 within press and display bounds.

    Expands states breadth-first so each distinct integer is processed once,
    at its minimum button-press count. Transitions exceeding max_value are
    ignored because the microwave leaves the display unchanged.

    Args:
        buttons: Available microwave button operations.
        max_presses: Maximum number of button presses allowed, or None for
            unlimited presses.
        max_value: Inclusive upper bound for displayed values, or None for
            unbounded values.

    Returns:
        Set of all reachable integers from 0 under the given constraints.
    """
    reachable: set[int] = {_INITIAL_VALUE}
    frontier: list[int] = [_INITIAL_VALUE]
    presses = 0

    while frontier and (max_presses is None or presses < max_presses):
        next_frontier: list[int] = []
        for value in frontier:
            for button in buttons:
                next_value = button(value)
                if max_value is not None and next_value > max_value:
                    continue
                if next_value not in reachable:
                    reachable.add(next_value)
                    next_frontier.append(next_value)
        frontier = next_frontier
        presses += 1

    return reachable


def part_one(text: str) -> int:
    """Compute the sum of distinct values reachable in at most three presses.

    Args:
        text: Puzzle input containing the microwave buttons.

    Returns:
        Sum of all distinct integers reachable from 0 in up to 3 presses.
    """
    buttons = parse_buttons(text)
    return sum(reachable_values(buttons, max_presses=_PART_ONE_MAX_PRESSES))


def part_two(text: str) -> int:
    """Compute the sum of distinct values reachable on a four-digit display.

    Args:
        text: Puzzle input containing the microwave buttons.

    Returns:
        Sum of all distinct integers in 0..9999 reachable from 0 in any number
        of presses.
    """
    buttons = parse_buttons(text)
    return sum(reachable_values(buttons, max_value=_MAX_DISPLAY_VALUE))


if __name__ == "__main__":
    input_path = Path(__file__).with_name("input.txt")
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
