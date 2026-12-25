"""Solve Advent of Code 2026 Day 8: Word Pass."""

import sys
from dataclasses import dataclass
from math import isqrt
from pathlib import Path

PART_TWO_OFFSET = 100_000_000_000_000


@dataclass(frozen=True, slots=True)
class PuzzleParams:
    """Store the parsed seed and 1-based password slice parameters."""

    seed: str
    start: int
    length: int


def parse_input(text: str) -> PuzzleParams:
    """Parse puzzle input lines into validated seed and password parameters.

    Args:
        text: Raw puzzle input with 'Seed', 'Password start', and
            'Password length' key-value lines.

    Returns:
        Validated puzzle parameters.

    Raises:
        ValueError: If a line is malformed, a required field is missing, or
            any parameter value is invalid.
    """
    fields: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"Expected 'Key: value' line, got {raw_line!r}.")
        fields[key.strip()] = value.strip()

    try:
        seed = fields["Seed"]
        start = int(fields["Password start"])
        length = int(fields["Password length"])
    except KeyError as exc:
        raise ValueError(f"Missing required field: {exc.args[0]}.") from exc
    except ValueError as exc:
        raise ValueError("Password start and length must be integers.") from exc

    if not seed:
        raise ValueError("Seed must be non-empty.")
    if start < 1:
        raise ValueError("Password start must be at least 1.")
    if length < 0:
        raise ValueError("Password length must be non-negative.")

    return PuzzleParams(seed=seed, start=start, length=length)


def letter_at(seed: str, position: int) -> str:
    """Return the letter at a 1-based position of the extended string.

    Step n appends positions n through 2n - 1 in reverse order, so after
    step n the string has len(seed) + n(n + 1) / 2 letters. Tracing a
    position back to its source letter maps p to O(sqrt(p)) per hop,
    reaching the seed in O(log log p) iterations.

    Args:
        seed: Starting string of letters.
        position: 1-based index into the extended string.

    Returns:
        The single letter at the requested position.

    Raises:
        ValueError: If position is less than 1 or the seed is too short to
            extend to position.
    """
    seed_len = len(seed)
    if position < 1:
        raise ValueError("Position must be at least 1.")
    if seed_len == 0 or (seed_len == 1 and position > 2):
        raise ValueError("Seed is too short to reach the requested position.")

    while position > seed_len:
        appended = position - seed_len
        # Solve n(n - 1) / 2 < appended <= n(n + 1) / 2, which is equivalent
        # to (2n - 1)^2 <= 8 * appended - 7 < (2n + 1)^2.
        step = (isqrt(8 * appended - 7) + 1) // 2
        offset = appended - step * (step - 1) // 2
        position = 2 * step - offset

    return seed[position - 1]


def read_password(seed: str, start: int, length: int) -> str:
    """Extract a password slice from the extended string.

    Args:
        seed: Starting string of letters.
        start: 1-based starting position of the password.
        length: Number of letters to read.

    Returns:
        The password string of the requested length.

    Raises:
        ValueError: If length is negative or any requested position is
            invalid for the given seed.
    """
    if length < 0:
        raise ValueError("Password length must be non-negative.")
    return "".join([letter_at(seed, pos) for pos in range(start, start + length)])


def part_one(text: str) -> str:
    """Return the Part 1 password from the puzzle input.

    Args:
        text: Raw puzzle input text.

    Returns:
        The extracted password string.
    """
    params = parse_input(text)
    return read_password(params.seed, params.start, params.length)


def part_two(text: str) -> str:
    """Return the Part 2 password after applying the start offset.

    Args:
        text: Raw puzzle input text.

    Returns:
        The extracted Part 2 password string.
    """
    params = parse_input(text)
    return read_password(params.seed, params.start + PART_TWO_OFFSET, params.length)


def _default_input_path() -> Path:
    """Locate input.txt next to this script or two directories above it."""
    here = Path(__file__).resolve()
    sibling = here.with_name("input.txt")
    if sibling.is_file() or len(here.parents) < 3:
        return sibling
    return here.parents[2] / "input.txt"


def main(argv: list[str] | None = None) -> None:
    """Run both puzzle parts against an input file and print the results.

    Args:
        argv: Optional command-line arguments; the first entry may specify an
            input file path.
    """
    args = sys.argv[1:] if argv is None else argv
    input_path = Path(args[0]) if args else _default_input_path()
    puzzle = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle)}")
    print(f"Part 2: {part_two(puzzle)}")


if __name__ == "__main__":
    main()
