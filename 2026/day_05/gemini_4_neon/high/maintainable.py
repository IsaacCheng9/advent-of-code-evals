"""Advent of Code 2026 Day 5: Rhythmic Factory."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import assert_never

INITIAL_VALUE = 0
PART_ONE_MAX_PRESSES = 3
MAX_DISPLAY_DIGITS = 4
MAX_DISPLAY_VALUE = 10**MAX_DISPLAY_DIGITS - 1


@dataclass(frozen=True, slots=True)
class Append:
    """Append a fixed digit string to the displayed value."""

    digits: str


@dataclass(frozen=True, slots=True)
class Multiply:
    """Multiply the displayed value by a non-negative integer factor."""

    factor: int


@dataclass(frozen=True, slots=True)
class Divide:
    """Floor-divide the displayed value by a positive integer divisor."""

    divisor: int


@dataclass(frozen=True, slots=True)
class Replace:
    """Replace all occurrences of source digits with target digits."""

    source: str
    target: str


@dataclass(frozen=True, slots=True)
class ToOctal:
    """Convert the displayed value to the decimal digits of its octal form."""


@dataclass(frozen=True, slots=True)
class Backspace:
    """Remove the rightmost digit, yielding 0 for single-digit values."""


type Button = Append | Multiply | Divide | Replace | ToOctal | Backspace


def _is_ascii_digits(text: str) -> bool:
    """Return whether text is a non-empty string of ASCII digits."""
    return bool(text) and text.isascii() and text.isdigit()


def _parse_button_label(label: str) -> Button:
    """Parse the text inside a single bracketed button label.

    Args:
        label: Button text stripped of its enclosing square brackets.

    Returns:
        Parsed button instruction.

    Raises:
        ValueError: If the label does not match a valid microwave button.
    """
    if label == "oct":
        return ToOctal()
    if label == "bksp":
        return Backspace()
    if label.startswith("*") and _is_ascii_digits(label[1:]):
        return Multiply(int(label[1:]))
    if label.startswith("/") and _is_ascii_digits(label[1:]):
        divisor = int(label[1:])
        if divisor == 0:
            raise ValueError("Division button cannot divide by zero.")
        return Divide(divisor)
    if "->" in label:
        source, target = label.split("->", maxsplit=1)
        if _is_ascii_digits(source) and _is_ascii_digits(target):
            return Replace(source, target)
    if _is_ascii_digits(label):
        return Append(label)
    raise ValueError(f"Unknown button label: [{label}]")


def parse_buttons(text: str) -> tuple[Button, ...]:
    """Parse whitespace-separated bracketed button definitions from text.

    Args:
        text: Raw puzzle input containing bracketed button labels.

    Returns:
        Tuple of parsed buttons in input order.

    Raises:
        ValueError: If any token is not a valid bracketed button label.
    """
    buttons: list[Button] = []
    for token in text.split():
        if not (token.startswith("[") and token.endswith("]")):
            raise ValueError(f"Expected bracketed button token, got {token!r}.")
        buttons.append(_parse_button_label(token[1:-1]))
    return tuple(buttons)


def apply_button(
    value: int,
    button: Button,
    max_value: int | None = None,
) -> int:
    """Apply a single microwave button to the currently displayed value.

    If max_value is set and the resulting value exceeds it, the microwave
    safety feature leaves the display unchanged.

    Args:
        value: Non-negative integer currently shown on the display.
        button: Button to press.
        max_value: Optional inclusive upper bound for the display.

    Returns:
        Next integer shown on the display.
    """
    match button:
        case Append(digits):
            # Drop leading zeros via int() so 0 followed by A becomes A.
            next_value = int(f"{value}{digits}")
        case Multiply(factor):
            next_value = value * factor
        case Divide(divisor):
            next_value = value // divisor
        case Replace(source, target):
            next_value = int(str(value).replace(source, target))
        case ToOctal():
            next_value = int(f"{value:o}")
        case Backspace():
            next_value = value // 10
        case _:
            assert_never(button)

    if max_value is not None and next_value > max_value:
        return value
    return next_value


def reachable_values(
    buttons: Sequence[Button],
    *,
    max_presses: int | None = None,
    max_value: int | None = None,
) -> set[int]:
    """Find all values reachable from 0 within press and display bounds.

    Uses level-by-level breadth-first search so every distinct state is
    expanded at most once, at its minimum button-press count.

    Args:
        buttons: Available microwave buttons.
        max_presses: Optional maximum number of button presses allowed.
        max_value: Optional inclusive upper bound for displayed values.

    Returns:
        Set of all distinct integers reachable from 0.

    Raises:
        ValueError: If max_presses is negative or max_value is below 0.
    """
    if max_presses is not None and max_presses < 0:
        raise ValueError(f"max_presses must be non-negative, got {max_presses}.")
    if max_value is not None and max_value < INITIAL_VALUE:
        raise ValueError(
            f"max_value must be at least {INITIAL_VALUE}, got {max_value}."
        )

    reachable: set[int] = {INITIAL_VALUE}
    frontier: set[int] = {INITIAL_VALUE}
    presses = 0

    while frontier and (max_presses is None or presses < max_presses):
        next_frontier: set[int] = set()
        for value in frontier:
            for button in buttons:
                next_value = apply_button(value, button, max_value=max_value)
                if next_value not in reachable:
                    reachable.add(next_value)
                    next_frontier.add(next_value)
        frontier = next_frontier
        presses += 1

    return reachable


def part_one(text: str) -> int:
    """Return the sum of distinct values reachable in at most three presses.

    Args:
        text: Puzzle input listing the microwave buttons.

    Returns:
        Sum of all distinct integers reachable from 0 in up to 3 presses.
    """
    buttons = parse_buttons(text)
    return sum(reachable_values(buttons, max_presses=PART_ONE_MAX_PRESSES))


def part_two(text: str) -> int:
    """Return the sum of distinct values reachable on a four-digit display.

    Args:
        text: Puzzle input listing the microwave buttons.

    Returns:
        Sum of all distinct integers in 0..9999 reachable in any number of
        presses.
    """
    buttons = parse_buttons(text)
    return sum(reachable_values(buttons, max_value=MAX_DISPLAY_VALUE))


def main() -> None:
    """Read the day's puzzle input and print both part answers."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
