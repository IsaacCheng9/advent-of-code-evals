"""Advent of Code 2026 Day 8: Word Pass.

Step N appends N letters, so with seed length L its letters occupy the
0-based indices [L + N(N - 1)/2, L + N(N + 1)/2). The kth letter it appends
(0-based) is a copy of the letter at index (N - 1) + (N - 1 - k), which is
roughly the square root of its own index. Tracing any letter back to the
seed therefore takes only a handful of hops, so both parts read the
password without building the extended string.
"""

import sys
from math import isqrt
from pathlib import Path

PART_TWO_OFFSET = 100_000_000_000_000


def parse(text: str) -> tuple[str, int, int]:
    """Parse the seed, 1-based password start, and password length."""
    fields = {}
    for line in text.strip().splitlines():
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return (
        fields["Seed"],
        int(fields["Password start"]),
        int(fields["Password length"]),
    )


def letter_at(seed: str, index: int) -> str:
    """Return the letter at a 0-based index of the extended string.

    Args:
        seed: The starting string.
        index: The 0-based position in the fully extended string.

    Returns:
        The letter at that position.
    """
    while index >= len(seed):
        offset = index - len(seed)
        # Take the largest step N with N(N - 1)/2 <= offset, i.e.
        # 2N - 1 <= sqrt(1 + 8 * offset). Since 2N - 1 is an integer, the
        # floor of the square root gives the exact bound.
        step = (1 + isqrt(1 + 8 * offset)) // 2
        k = offset - step * (step - 1) // 2
        index = 2 * step - 2 - k
    return seed[index]


def password(seed: str, start: int, length: int) -> str:
    """Read the password of the given length from the 1-based start."""
    first = start - 1
    return "".join(letter_at(seed, i) for i in range(first, first + length))


def part_one(text: str) -> str:
    seed, start, length = parse(text)
    return password(seed, start, length)


def part_two(text: str) -> str:
    seed, start, length = parse(text)
    return password(seed, start + PART_TWO_OFFSET, length)


if __name__ == "__main__":
    data = Path(sys.argv[1]).read_text() if len(sys.argv) > 1 else sys.stdin.read()
    print(part_one(data))
    print(part_two(data))
