"""Solve Advent of Code 2026 Day 8: Word Pass.

Extending the seed literally is infeasible for part two, so both parts trace
each password letter back through the copies to the seed letter it came from.
"""

import re
from math import isqrt
from pathlib import Path
from typing import NamedTuple

PART_TWO_START_OFFSET = 100_000_000_000_000


class PasswordSpec(NamedTuple):
    """Describe how to generate and locate the password.

    Attributes:
        seed: Letters that the extension algorithm starts from.
        start: 1-indexed position of the first password letter.
        length: Number of letters in the password.
    """

    seed: str
    start: int
    length: int


def parse_spec(raw_input: str) -> PasswordSpec:
    """Parse the seed and password parameters from the puzzle input.

    Raises:
        ValueError: If the input does not match the expected format.
    """
    match = re.fullmatch(
        r"Seed: (\w+)\s+Password start: (\d+)\s+Password length: (\d+)",
        raw_input.strip(),
    )
    if match is None:
        raise ValueError("Unexpected input format")
    seed, start, length = match.groups()
    return PasswordSpec(seed, int(start), int(length))


def copied_from(offset: int) -> int:
    """Return the string index that an appended letter was copied from.

    Args:
        offset: 0-indexed position among the letters appended after the seed.

    Returns:
        The 0-indexed position of the source letter in the whole string.
    """
    # Steps before N append N * (N - 1) / 2 letters in total. Find the largest
    # N whose total does not exceed the offset by solving the quadratic.
    step = (1 + isqrt(8 * offset + 1)) // 2
    offset_in_step = offset - step * (step - 1) // 2

    # Step N copies indices N - 1 to 2N - 2 in reverse, so count back from the
    # last one.
    last_copied_index = 2 * step - 2
    return last_copied_index - offset_in_step


def letter_at(seed: str, index: int) -> str:
    """Return the letter at a 0-indexed position of the extended string.

    Follow the copies backwards until reaching the seed. Each hop reduces the
    index to the order of its square root, so few hops are needed.
    """
    while index >= len(seed):
        index = copied_from(index - len(seed))
    return seed[index]


def read_password(spec: PasswordSpec, start_offset: int = 0) -> str:
    """Read the password, optionally moving its start further along."""
    first_index = spec.start - 1 + start_offset
    return "".join(
        letter_at(spec.seed, index)
        for index in range(first_index, first_index + spec.length)
    )


def part_one(raw_input: str) -> str:
    """Return the password at the given start position."""
    return read_password(parse_spec(raw_input))


def part_two(raw_input: str) -> str:
    """Return the password after applying the updated security protocol."""
    return read_password(parse_spec(raw_input), PART_TWO_START_OFFSET)


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
