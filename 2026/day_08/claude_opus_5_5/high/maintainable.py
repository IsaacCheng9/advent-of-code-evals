"""Advent of Code 2026 Day 8: Word Pass.

The seed is extended in steps: step n (1-indexed) copies the n letters
starting at the nth letter, reversed, onto the end of the string. In
0-indexed terms, step n appends reversed(s[n - 1 : 2n - 1]).
"""

import sys
from dataclasses import dataclass
from math import isqrt
from pathlib import Path

PART_TWO_START_OFFSET = 100_000_000_000_000


@dataclass(frozen=True)
class Puzzle:
    """Hold the seed and the 0-indexed span of the password."""

    seed: str
    start: int
    length: int


def parse(text: str) -> Puzzle:
    """Parse the 'Key: value' input lines into a puzzle.

    The puzzle text uses a 1-indexed password start; convert it to a
    0-indexed offset here so the rest of the code never has to.
    """
    fields = {}
    for line in text.strip().splitlines():
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return Puzzle(
        seed=fields["Seed"],
        start=int(fields["Password start"]) - 1,
        length=int(fields["Password length"]),
    )


def extend(seed: str, min_length: int) -> str:
    """Run the extension steps until the string has min_length letters."""
    letters = list(seed)
    step = 1
    while len(letters) < min_length:
        letters.extend(reversed(letters[step - 1 : 2 * step - 1]))
        step += 1
    return "".join(letters)


def letter_at(seed: str, index: int) -> str:
    """Return the letter at a 0-indexed position of the extended string.

    Step n appends a block of n letters starting at len(seed) + n(n-1)/2,
    and offset k within that block is a copy of index 2n - 2 - k. Trace
    the index back through these copies until it lands inside the seed.
    Each hop shrinks the index from p to roughly 2 * sqrt(2p), so even
    astronomically large indices resolve in a handful of hops.
    """
    while index >= len(seed):
        offset = index - len(seed)
        # The largest step n with n(n-1)/2 <= offset; isqrt keeps it exact.
        step = (isqrt(8 * offset + 1) + 1) // 2
        position_in_block = offset - step * (step - 1) // 2
        index = 2 * step - 2 - position_in_block
    return seed[index]


def part_one(text: str) -> str:
    """Build the extended string directly and read the password from it."""
    puzzle = parse(text)
    end = puzzle.start + puzzle.length
    return extend(puzzle.seed, end)[puzzle.start : end]


def part_two(text: str) -> str:
    """Resolve each password letter by tracing it back to the seed."""
    puzzle = parse(text)
    start = puzzle.start + PART_TWO_START_OFFSET
    return "".join(
        letter_at(puzzle.seed, index) for index in range(start, start + puzzle.length)
    )


if __name__ == "__main__":
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "input.txt")
    data = path.read_text()
    print(part_one(data))
    print(part_two(data))
