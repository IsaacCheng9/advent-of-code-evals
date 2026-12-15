"""Advent of Code 2026 Day 5: Rhythmic Factory."""

import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import assert_never

INITIAL_DISPLAY_VALUE = 0
PART_ONE_MAX_PRESSES = 3
PART_TWO_MAX_DISPLAY_VALUE = 9999


@dataclass(frozen=True, slots=True)
class AppendButton:
    """Append a fixed digit sequence to the display."""

    digits: str


@dataclass(frozen=True, slots=True)
class MultiplyButton:
    """Multiply the display value by a non-negative integer."""

    factor: int


@dataclass(frozen=True, slots=True)
class DivideButton:
    """Divide the display value by a positive integer, rounding down."""

    divisor: int


@dataclass(frozen=True, slots=True)
class ReplaceButton:
    """Replace all occurrences of one digit sequence with another."""

    source: str
    target: str


@dataclass(frozen=True, slots=True)
class OctalButton:
    """Replace the display value with the digits of its octal form."""


@dataclass(frozen=True, slots=True)
class BackspaceButton:
    """Remove the rightmost digit from the display value."""


type Button = (
    AppendButton
    | MultiplyButton
    | DivideButton
    | ReplaceButton
    | OctalButton
    | BackspaceButton
)

_STATIC_BUTTONS: dict[str, Button] = {
    "oct": OctalButton(),
    "bksp": BackspaceButton(),
}


def _is_ascii_digits(text: str) -> bool:
    """Return whether text is a non-empty string of ASCII decimal digits."""
    return bool(text) and text.isascii() and text.isdigit()


def parse_button(token: str) -> Button:
    """Parse a single bracketed button label into a structured button.

    Args:
        token: Button token wrapped in square brackets, such as '[9]' or
            '[1->9]'.

    Returns:
        The parsed button representation.

    Raises:
        ValueError: If the token does not match any supported button syntax or
            specifies a non-positive divisor.
    """
    if not (token.startswith("[") and token.endswith("]")):
        raise ValueError(f"Invalid button token: {token!r}")

    label = token[1:-1]
    if label in _STATIC_BUTTONS:
        return _STATIC_BUTTONS[label]
    if label.startswith("*") and _is_ascii_digits(label[1:]):
        return MultiplyButton(factor=int(label[1:]))
    if label.startswith("/") and _is_ascii_digits(label[1:]):
        divisor = int(label[1:])
        if divisor == 0:
            raise ValueError(f"Divisor must be positive: {token!r}")
        return DivideButton(divisor=divisor)
    if "->" in label:
        source, target = label.split("->", maxsplit=1)
        if _is_ascii_digits(source) and _is_ascii_digits(target):
            return ReplaceButton(source=source, target=target)
    if _is_ascii_digits(label):
        return AppendButton(digits=label)

    raise ValueError(f"Unsupported button token: {token!r}")


def parse_buttons(text: str) -> tuple[Button, ...]:
    """Parse all microwave buttons from the puzzle input text.

    Args:
        text: Raw puzzle input containing whitespace-separated button tokens.

    Returns:
        A tuple of parsed buttons in input order.
    """
    return tuple(parse_button(token) for token in text.split())


def press_button(button: Button, value: int) -> int:
    """Apply a single microwave button to the currently displayed value.

    Args:
        button: Parsed microwave button to press.
        value: Non-negative integer currently shown on the display.

    Returns:
        The resulting non-negative integer before any display-size limit is
        enforced.
    """
    match button:
        case AppendButton(digits):
            # Strip leading zeros via int(), so 0 becomes int(digits).
            return int(f"{value}{digits}")
        case MultiplyButton(factor):
            return value * factor
        case DivideButton(divisor):
            return value // divisor
        case ReplaceButton(source, target):
            return int(str(value).replace(source, target))
        case OctalButton():
            return int(format(value, "o"))
        case BackspaceButton():
            return value // 10
        case _:
            assert_never(button)


def reachable_values(
    buttons: Sequence[Button],
    *,
    max_presses: int | None = None,
    max_value: int | None = None,
    start: int = INITIAL_DISPLAY_VALUE,
) -> set[int]:
    """Compute all display values reachable within press and display bounds.

    Uses level-by-level breadth-first search starting from ``start``. Because
    every button transition depends only on the current display value,
    revisiting a value at a greater press count cannot unlock new states.
    Transitions exceeding ``max_value`` leave the display unchanged and are
    skipped.

    Args:
        buttons: Available microwave buttons.
        max_presses: Maximum number of button presses allowed, or None for no
            press limit.
        max_value: Maximum value the display can show, or None for no display
            limit.
        start: Initial non-negative integer shown on the display.

    Returns:
        The set of distinct values reachable under the given constraints.

    Raises:
        ValueError: If both bounds are None, if ``start`` or ``max_presses`` is
            negative, or if ``max_value`` is smaller than ``start``.
    """
    if max_presses is None and max_value is None:
        raise ValueError("At least one of max_presses or max_value must be set.")
    if start < 0:
        raise ValueError(f"start must be non-negative: {start}")
    if max_presses is not None and max_presses < 0:
        raise ValueError(f"max_presses must be non-negative: {max_presses}")
    if max_value is not None and max_value < start:
        raise ValueError(f"max_value ({max_value}) must be at least start ({start}).")

    reachable: set[int] = {start}
    frontier: set[int] = {start}
    presses = 0

    while frontier and (max_presses is None or presses < max_presses):
        next_frontier: set[int] = set()
        for value in frontier:
            for button in buttons:
                next_value = press_button(button, value)
                if max_value is not None and next_value > max_value:
                    # Skip overflows because the display stays unchanged.
                    continue
                if next_value not in reachable:
                    reachable.add(next_value)
                    next_frontier.add(next_value)
        frontier = next_frontier
        presses += 1

    return reachable


def part_one(text: str) -> int:
    """Return the sum of distinct values reachable in at most three presses.

    Args:
        text: Raw puzzle input listing the microwave buttons.

    Returns:
        The sum of all distinct reachable values starting from 0.
    """
    buttons = parse_buttons(text)
    return sum(reachable_values(buttons, max_presses=PART_ONE_MAX_PRESSES))


def part_two(text: str) -> int:
    """Return the sum of distinct values reachable on a four-digit display.

    Args:
        text: Raw puzzle input listing the microwave buttons.

    Returns:
        The sum of all distinct reachable values up to 9999 starting from 0.
    """
    buttons = parse_buttons(text)
    return sum(reachable_values(buttons, max_value=PART_TWO_MAX_DISPLAY_VALUE))


def main(argv: Sequence[str] | None = None) -> None:
    """Run the Day 5 solution on the specified or default puzzle input.

    Args:
        argv: Optional command-line arguments where the first item is a path to
            an input file. Defaults to ``sys.argv[1:]``.
    """
    args = sys.argv[1:] if argv is None else argv
    if len(args) > 1:
        raise SystemExit(f"Usage: {Path(__file__).name} [input_path]")
    input_path = (
        Path(args[0]) if args else Path(__file__).resolve().parents[2] / "input.txt"
    )
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
