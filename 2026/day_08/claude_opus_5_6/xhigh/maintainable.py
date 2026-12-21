"""Advent of Code 2026 Day 8: Word Pass.

Every appended letter is a copy of an earlier one, so each password letter can
be traced back to the seed without building the extended string.
"""

from math import isqrt
from pathlib import Path
from typing import NamedTuple

PART_TWO_START_INCREASE = 100_000_000_000_000


class PasswordParameters(NamedTuple):
    """Describe where the password sits in the string extended from a seed."""

    seed: str
    start: int  # Position of the first letter, counting from 1.
    length: int


def parse_parameters(text: str) -> PasswordParameters:
    """Parse the seed, password start, and password length."""
    fields = dict(line.split(": ") for line in text.strip().splitlines())
    return PasswordParameters(
        seed=fields["Seed"],
        start=int(fields["Password start"]),
        length=int(fields["Password length"]),
    )


def find_copied_index(appended_index: int) -> int:
    """Return the string index that an appended letter was copied from.

    Args:
        appended_index: 0-based index among the appended letters only, so 0 is
            the first letter after the seed.

    Returns:
        The 0-based index of the original letter in the whole string.
    """
    # Steps before step N append 1 + 2 + ... + (N - 1) = N * (N - 1) / 2
    # letters. Solve for the largest N where that is at most appended_index.
    step = (1 + isqrt(1 + 8 * appended_index)) // 2
    offset_in_step = appended_index - step * (step - 1) // 2

    # Step N copies indices N - 1 to 2N - 2, starting from the last one.
    last_copied_index = 2 * step - 2
    return last_copied_index - offset_in_step


def find_letter(seed: str, index: int) -> str:
    """Return the letter at a 0-based index of the extended string."""
    while index >= len(seed):
        index = find_copied_index(index - len(seed))
    return seed[index]


def read_password(parameters: PasswordParameters) -> str:
    """Read the password from the extended string."""
    first_index = parameters.start - 1
    return "".join(
        find_letter(parameters.seed, index)
        for index in range(first_index, first_index + parameters.length)
    )


def part_one(text: str) -> str:
    """Return the password at the given start."""
    return read_password(parse_parameters(text))


def part_two(text: str) -> str:
    """Return the password after increasing the given start."""
    parameters = parse_parameters(text)
    new_start = parameters.start + PART_TWO_START_INCREASE
    return read_password(parameters._replace(start=new_start))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
