"""Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
from collections.abc import Callable
from pathlib import Path

type Button = Callable[[int], int]

_BUTTON_RE = re.compile(r"\[([^\]]+)\]")
_MAX_DISPLAY_VALUE = 9999


def _make_button(label: str) -> Button:
    """Build a state transition function for a single microwave button label.

    Args:
        label: Button text inside square brackets.

    Returns:
        Function mapping the current displayed integer to the next value.

    Raises:
        ValueError: If the button label does not match a known operation.
    """
    if label == "oct":
        return lambda value: int(f"{value:o}")
    if label == "bksp":
        return lambda value: value // 10
    if label.startswith("*"):
        factor = int(label[1:])
        return lambda value: value * factor
    if label.startswith("/"):
        divisor = int(label[1:])
        return lambda value: value // divisor
    if "->" in label:
        source, target = label.split("->", maxsplit=1)
        return lambda value: int(str(value).replace(source, target))
    if label.isdigit():
        return lambda value: int(f"{value}{label}")
    raise ValueError(f"Unknown button label: [{label}]")


def parse_buttons(text: str) -> list[Button]:
    """Parse all bracketed button definitions from puzzle input text.

    Args:
        text: Raw puzzle input containing bracketed button labels.

    Returns:
        List of button transition functions in input order.
    """
    return [_make_button(match.group(1)) for match in _BUTTON_RE.finditer(text)]


def reachable_values(
    buttons: list[Button],
    max_presses: int | None = None,
    max_value: int | None = None,
) -> set[int]:
    """Find every value reachable from 0 within press and display bounds.

    Uses breadth-first expansion so each distinct integer is expanded at most
    once, at its shortest press distance. Transitions exceeding max_value are
    ignored because the microwave leaves the display unchanged.

    Args:
        buttons: Available microwave button operations.
        max_presses: Maximum number of button presses allowed, or None for
            unlimited presses.
        max_value: Maximum displayable integer value, or None for unbounded.

    Returns:
        Set of all reachable integers from 0 under the given constraints.
    """
    reachable: set[int] = {0}
    frontier: set[int] = {0}
    presses = 0
    while frontier and (max_presses is None or presses < max_presses):
        next_frontier: set[int] = set()
        for value in frontier:
            for press in buttons:
                nxt = press(value)
                if max_value is not None and nxt > max_value:
                    continue
                if nxt not in reachable:
                    reachable.add(nxt)
                    next_frontier.add(nxt)
        frontier = next_frontier
        presses += 1
    return reachable


def part_one(text: str) -> int | str:
    """Compute the sum of distinct values reachable in at most three presses.

    Args:
        text: Puzzle input containing the microwave buttons.

    Returns:
        Sum of all distinct integers reachable from 0 in up to 3 presses.
    """
    buttons = parse_buttons(text)
    return sum(reachable_values(buttons, max_presses=3))


def part_two(text: str) -> int | str:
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
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
