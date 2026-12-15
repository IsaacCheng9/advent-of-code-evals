"""Advent of Code 2026 Day 8: Word Pass."""

import math
import sys
from dataclasses import dataclass
from pathlib import Path

PART_TWO_START_OFFSET = 100_000_000_000_000


@dataclass(frozen=True, slots=True)
class PuzzleInput:
    """Validated parameters for the Word Pass string-extension algorithm.

    Attributes:
        seed: Non-empty initial string of letters.
        password_start: 1-based starting position of the password.
        password_length: Number of characters to extract.
    """

    seed: str
    password_start: int
    password_length: int

    def __post_init__(self) -> None:
        """Validate puzzle parameter bounds."""
        if not self.seed:
            raise ValueError("Seed must not be empty.")
        if self.password_start < 1:
            raise ValueError("Password start must be at least 1.")
        if self.password_length < 0:
            raise ValueError("Password length must be non-negative.")


def _parse_input(text: str) -> PuzzleInput:
    """Parse puzzle parameters from key-value lines.

    Args:
        text: Raw puzzle input containing Seed, Password start, and
            Password length fields.

    Returns:
        Validated puzzle parameters.

    Raises:
        ValueError: If any line is malformed, a required field is missing,
            or a field value is invalid.
    """
    fields: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"Expected 'Key: Value' line, got {raw_line!r}.")
        fields[key.strip().lower()] = value.strip()

    try:
        return PuzzleInput(
            seed=fields["seed"],
            password_start=int(fields["password start"]),
            password_length=int(fields["password length"]),
        )
    except KeyError as exc:
        raise ValueError(f"Missing required field: {exc.args[0]!r}.") from exc


def _step_for_appended_offset(appended_offset: int) -> int:
    """Return the 1-based step that writes a 0-based post-seed offset.

    Step N appends N characters at post-seed offsets
    [N * (N - 1) // 2, N * (N + 1) // 2). Solving that inequality gives
    (2N - 1)^2 <= 8 * offset + 1 < (2N + 1)^2, so taking the integer
    square root yields N = (isqrt(8 * offset + 1) + 1) // 2.

    Args:
        appended_offset: Non-negative 0-based offset past the seed.

    Returns:
        The 1-based step number N that generates this offset.
    """
    return (math.isqrt(8 * appended_offset + 1) + 1) // 2


def _char_at(seed: str, index: int) -> str:
    """Return the character at a 0-based index in the extended string.

    Trace the index backwards to the seed in O(log log index) steps
    instead of building the extended string. Each 1-based step N copies
    the N characters at 0-based slice [N - 1, 2N - 1) in reverse order
    to the end of the string.

    Args:
        seed: Initial character sequence.
        index: Non-negative 0-based position in the extended string.

    Returns:
        The character at the requested position.

    Raises:
        ValueError: If index is negative or the seed is too short to
            extend to index.
    """
    if index < 0:
        raise ValueError("Index must be non-negative.")

    seed_len = len(seed)
    while index >= seed_len:
        step = _step_for_appended_offset(index - seed_len)
        # Steps 1..step-1 append step * (step - 1) // 2 chars total, so
        # block_start is also the string length before step runs.
        block_start = seed_len + step * (step - 1) // 2
        source_start = step - 1
        source_end = source_start + step
        if source_end > block_start:
            raise ValueError(f"Seed of length {seed_len} is too short for step {step}.")
        offset_in_block = index - block_start
        index = (source_end - 1) - offset_in_block

    return seed[index]


def _extract_password(puzzle: PuzzleInput, *, start_offset: int = 0) -> str:
    """Extract a password from the extended string without building it.

    Args:
        puzzle: Validated seed and password window parameters.
        start_offset: Additional offset added to the 1-based start.

    Returns:
        The extracted password string.
    """
    start_index = puzzle.password_start + start_offset - 1
    return "".join(
        _char_at(puzzle.seed, index)
        for index in range(start_index, start_index + puzzle.password_length)
    )


def part_one(text: str) -> str:
    """Solve Advent of Code 2026 Day 8 Part 1.

    Args:
        text: Raw puzzle input.

    Returns:
        The extracted password string.
    """
    return _extract_password(_parse_input(text))


def part_two(text: str) -> str:
    """Solve Advent of Code 2026 Day 8 Part 2.

    Args:
        text: Raw puzzle input.

    Returns:
        The extracted password string using the Part 2 start offset.
    """
    return _extract_password(_parse_input(text), start_offset=PART_TWO_START_OFFSET)


def main() -> None:
    """Run the solver on a puzzle input file and print both answers."""
    input_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
