"""Advent of Code 2026 Day 8: Word Pass."""

import sys
from math import isqrt

PART_TWO_OFFSET = 100_000_000_000_000


def parse(text: str) -> tuple[str, int, int]:
    """Parse the seed, 1-indexed password start, and password length."""
    fields = dict(
        (part.strip() for part in line.split(":", 1))
        for line in text.strip().splitlines()
    )
    return (
        fields["Seed"],
        int(fields["Password start"]),
        int(fields["Password length"]),
    )


def letter_at(seed: str, pos: int) -> str:
    """Return the letter at 1-indexed ``pos`` without building the string.

    Step n appends n letters, so positions beyond the seed fall in step n's
    block when the triangular number T(n-1) < pos - len(seed) <= T(n). The
    k-th appended letter (1 <= k <= n) is a reversed copy of position
    2n - k, which is roughly the square root of ``pos``, so only a handful
    of hops reach the seed even for 15-digit positions.
    """
    base = len(seed)
    while pos > base:
        offset = pos - base
        # Smallest n with T(n) >= offset.
        n = (isqrt(8 * offset + 1) - 1) // 2
        if n * (n + 1) // 2 < offset:
            n += 1
        k = offset - n * (n - 1) // 2
        pos = 2 * n - k
    return seed[pos - 1]


def password(seed: str, start: int, length: int) -> str:
    """Read ``length`` letters from 1-indexed ``start`` in the extension."""
    return "".join(letter_at(seed, start + i) for i in range(length))


def part_one(text: str) -> str:
    """Return the password at the given start."""
    return password(*parse(text))


def part_two(text: str) -> str:
    """Return the password after offsetting the start by 10^14."""
    seed, start, length = parse(text)
    return password(seed, start + PART_TWO_OFFSET, length)


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    with open(path) as f:
        data = f.read()
    print(part_one(data))
    print(part_two(data))
