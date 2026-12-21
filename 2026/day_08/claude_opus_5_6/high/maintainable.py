"""Solve Advent of Code 2026 Day 8: Word Pass.

The extended string is far too long to build for Part 2, so each password
letter is traced back through the copies that produced it until it reaches the
seed. All positions are 1-based, matching the puzzle text.
"""

import re
from dataclasses import dataclass
from math import isqrt
from pathlib import Path

PART_TWO_START_OFFSET = 100_000_000_000_000

INPUT_PATTERN = re.compile(
    r"Seed: (?P<seed>\w+)\s+"
    r"Password start: (?P<start>\d+)\s+"
    r"Password length: (?P<length>\d+)"
)


@dataclass(frozen=True)
class PasswordParameters:
    """Describe the seed and where the password sits in its extension."""

    seed: str
    start: int
    length: int


def parse_parameters(text: str) -> PasswordParameters:
    """Parse the puzzle input.

    Raises:
        ValueError: If the text does not match the expected format.
    """
    match = INPUT_PATTERN.search(text)
    if match is None:
        raise ValueError("Input does not match the expected format.")
    return PasswordParameters(
        seed=match["seed"],
        start=int(match["start"]),
        length=int(match["length"]),
    )


def find_step(appended_position: int) -> int:
    """Return the step that wrote a position counted from the seed's end.

    Step N appends N letters, so steps 1 to N append N * (N + 1) / 2 in total.
    The answer is the smallest N whose total reaches the position, which the
    quadratic formula gives exactly using integer arithmetic.
    """
    return (isqrt(8 * appended_position - 7) + 1) // 2


def find_source_position(position: int, seed_length: int) -> int:
    """Return the position that a letter beyond the seed was copied from."""
    appended_position = position - seed_length
    step = find_step(appended_position)
    letters_before_step = step * (step - 1) // 2
    position_in_step = appended_position - letters_before_step
    # Step N copies letters N to 2N - 1 in reverse, so its first appended
    # letter comes from 2N - 1, its second from 2N - 2, and so on.
    return 2 * step - position_in_step


def find_letter(seed: str, position: int) -> str:
    """Return the letter at a position of the extended string.

    Each hop takes a position p to roughly sqrt(p) in magnitude, so even Part
    2 positions reach the seed within a few hops.
    """
    while position > len(seed):
        position = find_source_position(position, len(seed))
    return seed[position - 1]


def read_password(seed: str, start: int, length: int) -> str:
    """Return the password of the given length from the extended string."""
    return "".join(
        find_letter(seed, position) for position in range(start, start + length)
    )


def part_one(text: str) -> str:
    """Return the password at the given start."""
    parameters = parse_parameters(text)
    return read_password(parameters.seed, parameters.start, parameters.length)


def part_two(text: str) -> str:
    """Return the password once the start is moved by the Part 2 offset."""
    parameters = parse_parameters(text)
    return read_password(
        parameters.seed,
        parameters.start + PART_TWO_START_OFFSET,
        parameters.length,
    )


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
