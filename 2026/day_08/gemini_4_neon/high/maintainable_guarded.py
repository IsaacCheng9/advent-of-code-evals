"""Advent of Code 2026 Day 8: Word Pass."""

import sys
from math import isqrt
from pathlib import Path
from typing import NamedTuple

PART_TWO_START_OFFSET = 100_000_000_000_000


class PasswordSpec(NamedTuple):
    """Parameters defining how to extend the seed and slice the password."""

    seed: str
    password_start: int
    password_length: int


def parse_input(text: str) -> PasswordSpec:
    """Parse the seed, 1-based password start, and password length.

    Args:
        text: Raw puzzle input containing colon-separated key-value lines.

    Returns:
        A ``PasswordSpec`` with the validated seed, 1-based start position,
        and password length.

    Raises:
        ValueError: If a non-empty line is malformed, a required field is
            missing, or any parameter value is invalid.
    """
    fields: dict[str, str] = {}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        key, sep, value = stripped.partition(":")
        if not sep:
            raise ValueError(f"Malformed input line: {stripped!r}")
        fields[key.strip().lower()] = value.strip()

    try:
        seed = fields["seed"]
        password_start = int(fields["password start"])
        password_length = int(fields["password length"])
    except KeyError as exc:
        raise ValueError(f"Missing required input field: {exc}") from exc

    if not seed:
        raise ValueError("Seed must not be empty")
    if password_start < 1:
        raise ValueError(f"Password start must be at least 1, got {password_start}")
    if password_length < 0:
        raise ValueError(f"Password length must be non-negative, got {password_length}")

    return PasswordSpec(seed, password_start, password_length)


def character_at(seed: str, index: int) -> str:
    """Resolve the character at a 0-based index in the extended string.

    Extension step N (1-based) copies the N characters at 0-based indices
    ``[N - 1, 2 * (N - 1)]`` in reverse order, appending them after the
    ``N * (N - 1) // 2`` characters added by earlier steps. Mapping ``index``
    backwards reduces it to ``O(sqrt(index))`` each iteration, reaching the
    seed in ``O(log log index)`` iterations.

    Args:
        seed: Starting string of letters.
        index: Non-negative 0-based index into the extended string.

    Returns:
        The single character at ``index``.

    Raises:
        ValueError: If ``index`` is negative or ``seed`` is too short to
            extend to ``index``.
    """
    seed_len = len(seed)
    if index < 0:
        raise ValueError(f"Index must be non-negative, got {index}")
    if seed_len < 2 and (seed_len == 0 or index >= 2):
        raise ValueError(
            f"Seed of length {seed_len} cannot be extended to index {index}"
        )

    pos = index
    while pos >= seed_len:
        appended_pos = pos - seed_len
        # Locate step N where N*(N-1)//2 <= appended_pos < N*(N+1)//2.
        # Equivalently, (2*N - 1)^2 <= 8*appended_pos + 1 < (2*N + 1)^2.
        step = (isqrt(8 * appended_pos + 1) + 1) // 2
        offset_in_step = appended_pos - step * (step - 1) // 2
        # Step N appends the reverse of source slice [step - 1, 2*(step - 1)].
        pos = 2 * (step - 1) - offset_in_step
    return seed[pos]


def extract_password(spec: PasswordSpec, start_offset: int = 0) -> str:
    """Extract the password slice described by ``spec``.

    Args:
        spec: Parsed seed, 1-based start position, and password length.
        start_offset: Optional offset added to ``spec.password_start``.

    Returns:
        The extracted password string.

    Raises:
        ValueError: If the effective start position is less than 1 or the
            password length is negative.
    """
    seed, password_start, password_length = spec
    start_index = password_start + start_offset - 1
    if start_index < 0:
        raise ValueError(
            f"Effective password start must be at least 1, got {start_index + 1}"
        )
    if password_length < 0:
        raise ValueError(f"Password length must be non-negative, got {password_length}")

    return "".join(
        [
            character_at(seed, index)
            for index in range(start_index, start_index + password_length)
        ]
    )


def part_one(text: str) -> str:
    """Compute the Part 1 password from the puzzle input.

    Args:
        text: Raw puzzle input text.

    Returns:
        The extracted Part 1 password string.
    """
    return extract_password(parse_input(text))


def part_two(text: str) -> str:
    """Compute the Part 2 password with the shifted password start.

    Args:
        text: Raw puzzle input text.

    Returns:
        The extracted Part 2 password string.
    """
    return extract_password(parse_input(text), start_offset=PART_TWO_START_OFFSET)


def main() -> None:
    """Run both parts against a puzzle input file and print the results."""
    input_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().with_name("input.txt")
    )
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
