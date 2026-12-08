"""Advent of Code 2026 Day 8: Word Pass."""

import sys
from math import isqrt


def parse(text: str) -> tuple[str, int, int]:
    """Parse the seed, 1-indexed password start and password length."""
    values = {}
    for line in text.strip().splitlines():
        key, _, value = line.partition(":")
        values[key.strip()] = value.strip()
    return (
        values["Seed"],
        int(values["Password start"]),
        int(values["Password length"]),
    )


def part_one(text: str) -> int | str:
    seed, start, length = parse(text)
    s = list(seed)
    end = start - 1 + length
    n = 1
    while len(s) < end:
        # Step n copies s[n-1 : 2n-1] reversed onto the end.
        s.extend(reversed(s[n - 1 : 2 * n - 1]))
        n += 1
    return "".join(s[start - 1 : end])


def letter_at(seed: str, p: int) -> str:
    """Return the letter at 0-indexed position p of the extended string.

    Step n appends a block of n letters starting at index
    len(seed) + n(n-1)/2, and block offset k copies index 2n-2-k. Each
    lookup therefore maps p to an index of roughly 2*sqrt(2p), so only a
    handful of iterations reach the seed.
    """
    base = len(seed)
    while p >= base:
        q = p - base
        # Find the largest n with n(n-1)/2 <= q.
        n = (1 + isqrt(1 + 8 * q)) // 2
        while n * (n - 1) // 2 > q:
            n -= 1
        while (n + 1) * n // 2 <= q:
            n += 1
        k = q - n * (n - 1) // 2
        p = 2 * n - 2 - k
    return seed[p]


def part_two(text: str) -> int | str:
    seed, start, length = parse(text)
    first = start + 100000000000000 - 1
    return "".join(letter_at(seed, p) for p in range(first, first + length))


if __name__ == "__main__":
    data = open(sys.argv[1] if len(sys.argv) > 1 else "input.txt").read()
    print(part_one(data))
    print(part_two(data))
