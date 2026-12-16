"""Advent of Code 2026 Day 5: Rhythmic Factory.

Model each microwave button as a function from the displayed value to the
new value, then search the space of values reachable from the initial `0`.
"""

import re
import sys
from collections.abc import Callable
from pathlib import Path

type Button = Callable[[int], int]

BUTTON_LABEL = re.compile(r"\[([^\]]+)\]")
PART_ONE_PRESSES = 3
MAX_DISPLAY_DIGITS = 4
MAX_DISPLAY_VALUE = 10**MAX_DISPLAY_DIGITS - 1


def append_digits(value: int, digits: str) -> int:
    """Append `digits` to the display, replacing a lone `0`."""
    return int(digits) if value == 0 else int(f"{value}{digits}")


def replace_digits(value: int, old: str, new: str) -> int:
    """Replace every `old` substring of the display with `new`.

    Parsing back to an int collapses any leading zeros the replacement
    creates, matching how the screen shows numbers.
    """
    return int(str(value).replace(old, new))


def to_octal_digits(value: int) -> int:
    """Read the octal representation of `value` as a decimal number."""
    return int(format(value, "o"))


def backspace(value: int) -> int:
    """Drop the rightmost digit, leaving `0` once no digits remain."""
    return value // 10


def parse_button(label: str) -> Button:
    """Convert a button label such as '*7' or '1->9' into a function.

    Args:
        label: The text inside the square brackets.

    Returns:
        A function mapping the displayed value to the new value.

    Raises:
        ValueError: If the label is not a recognised button.
    """
    match label:
        case "oct":
            return to_octal_digits
        case "bksp":
            return backspace
        case _ if label.startswith("*"):
            factor = int(label[1:])
            return lambda value: value * factor
        case _ if label.startswith("/"):
            divisor = int(label[1:])
            return lambda value: value // divisor
        case _ if "->" in label:
            old, new = label.split("->")
            return lambda value: replace_digits(value, old, new)
        case _ if label.isdigit():
            return lambda value: append_digits(value, label)
    raise ValueError(f"Unknown button: [{label}]")


def parse_buttons(text: str) -> list[Button]:
    """Parse every bracketed button label in the puzzle input."""
    return [parse_button(label) for label in BUTTON_LABEL.findall(text)]


def reachable_values(
    buttons: list[Button],
    max_presses: int | None = None,
    max_value: int | None = None,
) -> set[int]:
    """Return every value reachable from `0` by pressing `buttons`.

    Search breadth-first, one press per layer. A value already seen is never
    expanded again: it was first reached in no more presses, so everything
    it leads to is already within reach of the earlier visit.

    Args:
        buttons: The available buttons.
        max_presses: The press budget, or `None` for unlimited presses.
        max_value: The largest value the screen can show, or `None` for no
            limit. A press that would exceed it leaves the display unchanged,
            so the result is simply discarded.

    Returns:
        The set of distinct reachable values, including the initial `0`.
    """
    seen = {0}
    frontier = {0}
    presses = 0
    while frontier and (max_presses is None or presses < max_presses):
        next_frontier = set()
        for value in frontier:
            for button in buttons:
                result = button(value)
                if max_value is not None and result > max_value:
                    continue
                if result not in seen:
                    seen.add(result)
                    next_frontier.add(result)
        frontier = next_frontier
        presses += 1
    return seen


def part_one(text: str) -> int:
    """Sum every distinct value reachable in at most three presses."""
    return sum(reachable_values(parse_buttons(text), max_presses=PART_ONE_PRESSES))


def part_two(text: str) -> int:
    """Sum every distinct value reachable on a four-digit display.

    The display cap bounds the state space to `0..9999`, so an unlimited
    search terminates.
    """
    return sum(reachable_values(parse_buttons(text), max_value=MAX_DISPLAY_VALUE))


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("input.txt")
    data = path.read_text()
    print(part_one(data))
    print(part_two(data))
