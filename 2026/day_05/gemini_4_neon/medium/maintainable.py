"""Advent of Code 2026 Day 5: Rhythmic Factory."""

from collections.abc import Callable, Sequence
from pathlib import Path

type ButtonOp = Callable[[int], int]

PART_ONE_MAX_PRESSES = 3
PART_TWO_MAX_VALUE = 9999


def _parse_uint(raw: str, token: str) -> int:
    """Parse an ASCII non-negative integer operand from a button token."""
    if not (raw.isascii() and raw.isdigit()):
        raise ValueError(f"Invalid numeric operand in button: {token!r}")
    return int(raw)


def parse_button(token: str) -> ButtonOp:
    """Parse a microwave button token into a state transition function.

    Args:
        token: Raw button token enclosed in square brackets, such as '[9]',
            '[*9]', '[/2]', '[1->9]', '[oct]', or '[bksp]'.

    Returns:
        Callable mapping the current displayed integer to the next integer.

    Raises:
        ValueError: If the token is malformed, has an unknown label, or
            specifies an invalid operand (such as division by zero).
    """
    if not (token.startswith("[") and token.endswith("]")):
        raise ValueError(f"Invalid button token: {token!r}")

    label = token[1:-1]
    if label == "oct":
        return lambda value: int(f"{value:o}")
    if label == "bksp":
        return lambda value: value // 10
    if label.startswith("*"):
        factor = _parse_uint(label[1:], token)
        return lambda value: value * factor
    if label.startswith("/"):
        divisor = _parse_uint(label[1:], token)
        if divisor == 0:
            raise ValueError(f"Division by zero in button: {token!r}")
        return lambda value: value // divisor
    if "->" in label:
        source, target = label.split("->", maxsplit=1)
        _parse_uint(source, token)
        _parse_uint(target, token)
        return lambda value: int(str(value).replace(source, target))
    if label.isascii() and label.isdigit():
        append_value = int(label)
        return lambda value: append_value if value == 0 else int(f"{value}{label}")

    raise ValueError(f"Unknown button label: {label!r}")


def parse_buttons(text: str) -> list[ButtonOp]:
    """Parse all whitespace-separated button tokens from puzzle input.

    Args:
        text: Puzzle input containing whitespace-separated button tokens.

    Returns:
        List of button transition callables in input order.
    """
    return [parse_button(token) for token in text.split()]


def reachable_values(
    buttons: Sequence[ButtonOp],
    *,
    max_presses: int | None = None,
    max_value: int | None = None,
) -> set[int]:
    """Find all values reachable from 0 under optional press and display caps.

    Runs a level-by-level breadth-first search starting from 0. Transitions
    that exceed max_value leave the display unchanged and are skipped.

    Args:
        buttons: Available button transition callables.
        max_presses: Maximum number of button presses allowed, or None for
            unlimited presses.
        max_value: Maximum value the screen can display, or None for no upper
            bound.

    Returns:
        Set of all distinct reachable integer values.
    """
    reached = {0}
    frontier = {0}
    presses = 0
    while frontier and (max_presses is None or presses < max_presses):
        next_frontier: set[int] = set()
        for value in frontier:
            for button in buttons:
                next_value = button(value)
                if max_value is not None and next_value > max_value:
                    continue
                if next_value not in reached:
                    reached.add(next_value)
                    next_frontier.add(next_value)
        frontier = next_frontier
        presses += 1
    return reached


def part_one(text: str) -> int:
    """Return the sum of all distinct numbers reachable in at most 3 presses.

    Args:
        text: Puzzle input containing the microwave buttons.

    Returns:
        Sum of all distinct reachable values.
    """
    buttons = parse_buttons(text)
    return sum(reachable_values(buttons, max_presses=PART_ONE_MAX_PRESSES))


def part_two(text: str) -> int:
    """Return the sum of all distinct 4-digit numbers reachable in any presses.

    Args:
        text: Puzzle input containing the microwave buttons.

    Returns:
        Sum of all distinct reachable values up to 9999.
    """
    buttons = parse_buttons(text)
    return sum(reachable_values(buttons, max_value=PART_TWO_MAX_VALUE))


def main() -> None:
    """Solve Part 1 and Part 2 for the puzzle input file."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
