"""Advent of Code 2026 Day 5: Rhythmic Factory."""

import sys
from collections.abc import Callable, Sequence
from pathlib import Path

type Button = Callable[[int], int]

MAX_DISPLAY_VALUE = 9999


def _parse_button(token: str) -> Button:
    """Parse a single bracketed button label into a transition function.

    Args:
        token: Button token wrapped in square brackets, such as '[9]' or
            '[1->9]'.

    Returns:
        A callable mapping a displayed non-negative integer to the next value.

    Raises:
        ValueError: If the token does not match any supported button syntax.
    """
    if not (token.startswith("[") and token.endswith("]")):
        raise ValueError(f"Invalid button token: {token!r}")

    label = token[1:-1]
    if label == "oct":
        return lambda value: int(format(value, "o"))
    if label == "bksp":
        return lambda value: value // 10
    if label.startswith("*"):
        factor = int(label[1:])
        return lambda value: value * factor
    if label.startswith("/"):
        divisor = int(label[1:])
        if divisor <= 0:
            raise ValueError(f"Divisor must be positive: {token!r}")
        return lambda value: value // divisor
    if "->" in label:
        src, dst = label.split("->", maxsplit=1)
        if not (src.isdigit() and dst.isdigit()):
            raise ValueError(f"Invalid replacement button: {token!r}")
        return lambda value: int(str(value).replace(src, dst))
    if label.isdigit():
        multiplier = 10 ** len(label)
        addend = int(label)
        return lambda value: value * multiplier + addend

    raise ValueError(f"Unsupported button token: {token!r}")


def parse_buttons(text: str) -> list[Button]:
    """Parse all microwave buttons from the puzzle input text.

    Args:
        text: Raw puzzle input containing whitespace-separated button tokens.

    Returns:
        A list of transition functions in input order.
    """
    return [_parse_button(token) for token in text.split()]


def reachable_values(
    buttons: Sequence[Button],
    max_presses: int | None = None,
    max_value: int | None = None,
) -> set[int]:
    """Compute all display values reachable within press and display bounds.

    Uses level-by-level breadth-first search starting from 0. Because every
    button transition depends only on the current display value, revisiting an
    earlier value at a greater depth cannot unlock any new values. Transitions
    that exceed max_value leave the display unchanged and are skipped.

    Args:
        buttons: Available button transition functions.
        max_presses: Maximum number of button presses allowed, or None for no
            press limit.
        max_value: Maximum value the display can show, or None for no display
            limit.

    Returns:
        The set of distinct values reachable under the given constraints.

    Raises:
        ValueError: If both max_presses and max_value are None.
    """
    if max_presses is None and max_value is None:
        raise ValueError("At least one of max_presses or max_value must be set.")

    visited: set[int] = {0}
    frontier: set[int] = {0}
    presses = 0
    while frontier and (max_presses is None or presses < max_presses):
        next_frontier: set[int] = set()
        for value in frontier:
            for button in buttons:
                nxt = button(value)
                if max_value is not None and nxt > max_value:
                    continue
                if nxt not in visited:
                    visited.add(nxt)
                    next_frontier.add(nxt)
        frontier = next_frontier
        presses += 1
    return visited


def part_one(text: str) -> int | str:
    """Return the sum of distinct values reachable in at most three presses.

    Args:
        text: Raw puzzle input listing the microwave buttons.

    Returns:
        The sum of all distinct reachable values starting from 0.
    """
    buttons = parse_buttons(text)
    return sum(reachable_values(buttons, max_presses=3))


def part_two(text: str) -> int | str:
    """Return the sum of distinct values reachable on a four-digit display.

    Args:
        text: Raw puzzle input listing the microwave buttons.

    Returns:
        The sum of all distinct reachable values up to 9999 starting from 0.
    """
    buttons = parse_buttons(text)
    return sum(reachable_values(buttons, max_value=MAX_DISPLAY_VALUE))


def main() -> None:
    """Run the Day 5 solution on the specified or default puzzle input."""
    input_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    p2 = part_two(text)
    if p2 is not None:
        print(f"Part 2: {p2}")


if __name__ == "__main__":
    main()
