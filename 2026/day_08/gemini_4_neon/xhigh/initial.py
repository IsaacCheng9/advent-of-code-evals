"""Advent of Code 2026 Day 8: Word Pass."""

import math
import sys
from pathlib import Path

PART_TWO_START_OFFSET = 100_000_000_000_000


def _parse_input(text: str) -> tuple[str, int, int]:
    """Parse the seed, 1-based password start, and password length.

    Args:
        text: Raw puzzle input containing key-value parameter lines.

    Returns:
        A tuple of (seed, password_start, password_length).

    Raises:
        ValueError: If required fields are missing or invalid.
    """
    fields: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"Invalid input line: {raw_line!r}")
        fields[key.strip().lower()] = value.strip()

    try:
        seed = fields["seed"]
        password_start = int(fields["password start"])
        password_length = int(fields["password length"])
    except KeyError as exc:
        raise ValueError(f"Missing required field: {exc.args[0]!r}") from exc

    if not seed:
        raise ValueError("Seed must not be empty.")
    if password_start < 1:
        raise ValueError("Password start must be at least 1.")
    if password_length < 0:
        raise ValueError("Password length must be non-negative.")

    return seed, password_start, password_length


def _char_at(seed: str, index: int) -> str:
    """Return the character at a 0-based index in the extended string.

    Invert the extension steps in O(log log index) time instead of
    building the string. Step N (1-based) appends the reversed slice
    [N - 1, 2N - 1) starting at len(seed) + N * (N - 1) // 2.

    Args:
        seed: Initial character sequence.
        index: Non-negative 0-based position in the extended string.

    Returns:
        The character at the requested position.

    Raises:
        ValueError: If the seed is too short to extend to index.
    """
    seed_len = len(seed)
    if seed_len == 1 and index >= 2:
        raise ValueError("String length 2 is too short for step 2.")

    while index >= seed_len:
        offset_from_seed = index - seed_len
        # Solve N*(N-1)/2 <= offset_from_seed < N*(N+1)/2 for 1-based step N.
        step = (math.isqrt(8 * offset_from_seed + 1) + 1) // 2
        block_start = seed_len + step * (step - 1) // 2
        offset_in_block = index - block_start
        index = 2 * step - 2 - offset_in_block

    return seed[index]


def _extract_password(seed: str, password_start: int, password_length: int) -> str:
    """Extract a substring from the extended string without building it.

    Args:
        seed: Initial character sequence.
        password_start: 1-based starting index of the password.
        password_length: Number of characters to extract.

    Returns:
        The extracted password string.
    """
    if password_length == 0:
        return ""
    start_index = password_start - 1
    return "".join(
        _char_at(seed, index)
        for index in range(start_index, start_index + password_length)
    )


def part_one(text: str) -> int | str:
    """Solve Advent of Code 2026 Day 8 Part 1.

    Args:
        text: Raw puzzle input.

    Returns:
        The extracted password string.
    """
    seed, password_start, password_length = _parse_input(text)
    return _extract_password(seed, password_start, password_length)


def part_two(text: str) -> int | str:
    """Solve Advent of Code 2026 Day 8 Part 2.

    Args:
        text: Raw puzzle input.

    Returns:
        The extracted password string using the Part 2 start offset.
    """
    seed, password_start, password_length = _parse_input(text)
    return _extract_password(
        seed, password_start + PART_TWO_START_OFFSET, password_length
    )


def main() -> None:
    """Run the solver on a puzzle input file and print the results."""
    if len(sys.argv) > 1:
        input_path = Path(sys.argv[1])
    else:
        input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    answer_two = part_two(text)
    if answer_two is not None:
        print(f"Part 2: {answer_two}")


if __name__ == "__main__":
    main()
