"""Advent of Code 2026 Day 5: Rhythmic Factory."""

from collections.abc import Callable
from pathlib import Path

type ButtonOp = Callable[[int], int]


def parse_button(token: str) -> ButtonOp:
    """Parse a single microwave button token into a state transition function.

    Args:
        token: Raw button token enclosed in square brackets, e.g. '[9]',
            '[*9]', '[/2]', '[1->9]', '[oct]', or '[bksp]'.

    Returns:
        A callable mapping the current displayed integer to the next integer.

    Raises:
        ValueError: If the token is malformed or not a recognized button.
    """
    if not (token.startswith("[") and token.endswith("]")):
        raise ValueError(f"Invalid button token: {token!r}")

    label = token[1:-1]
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
        src, dst = label.split("->", maxsplit=1)
        return lambda value: int(str(value).replace(src, dst))
    if label.isdigit():
        append_val = int(label)
        return lambda value: append_val if value == 0 else int(f"{value}{label}")

    raise ValueError(f"Unknown button label: {label!r}")


def parse_buttons(text: str) -> list[ButtonOp]:
    """Parse all button tokens from the puzzle input text.

    Args:
        text: Whitespace-separated button tokens.

    Returns:
        List of button transition callables.
    """
    return [parse_button(token) for token in text.split()]


def reachable_values(
    buttons: list[ButtonOp],
    *,
    max_presses: int | None = None,
    max_value: int | None = None,
) -> set[int]:
    """Find all values reachable from 0 under optional press and display limits.

    Args:
        buttons: Available button transition functions.
        max_presses: Maximum number of button presses allowed, or None for
            unlimited presses.
        max_value: Maximum value the screen can display, or None for no upper
            bound. Transitions exceeding max_value are ignored.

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
                nxt = button(value)
                if max_value is not None and nxt > max_value:
                    continue
                if nxt not in reached:
                    reached.add(nxt)
                    next_frontier.add(nxt)
        frontier = next_frontier
        presses += 1
    return reached


def part_one(text: str) -> int | str:
    """Return the sum of all distinct numbers reachable in at most 3 presses.

    Args:
        text: Puzzle input containing the microwave buttons.

    Returns:
        Sum of all reachable distinct values.
    """
    buttons = parse_buttons(text)
    return sum(reachable_values(buttons, max_presses=3))


def part_two(text: str) -> int | str:
    """Return the sum of all distinct 4-digit numbers reachable in any presses.

    Args:
        text: Puzzle input containing the microwave buttons.

    Returns:
        Sum of all reachable distinct values up to 9999.
    """
    buttons = parse_buttons(text)
    return sum(reachable_values(buttons, max_value=9999))


def main() -> None:
    """Run Part 1 and Part 2 on the example and puzzle input."""
    example_input = "[9] [*9] [/2] [1->9] [oct] [bksp]"
    expected_values = {
        0,
        1,
        2,
        4,
        5,
        8,
        9,
        11,
        13,
        36,
        40,
        49,
        81,
        89,
        99,
        119,
        121,
        143,
        729,
        819,
        891,
        999,
    }
    actual_values = reachable_values(parse_buttons(example_input), max_presses=3)
    assert actual_values == expected_values, (
        f"Expected {sorted(expected_values)}, got {sorted(actual_values)}"
    )
    example_sum = part_one(example_input)
    assert example_sum == 4268, f"Expected 4268, got {example_sum}"

    example_part_two = part_two(example_input)
    assert example_part_two == 35332647, f"Expected 35332647, got {example_part_two}"

    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
