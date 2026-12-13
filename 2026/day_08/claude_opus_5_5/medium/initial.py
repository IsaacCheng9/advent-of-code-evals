"""Advent of Code 2026 Day 8: Word Pass."""

import math
import sys


def parse(text: str) -> tuple[str, int, int]:
    """Parse the seed, 1-indexed password start, and password length."""
    fields = {}
    for line in text.strip().splitlines():
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return (
        fields["Seed"],
        int(fields["Password start"]),
        int(fields["Password length"]),
    )


def part_one(text: str) -> int | str:
    """Extend the seed until it covers the password, then slice it out."""
    seed, start, length = parse(text)
    chars = list(seed)
    end = start - 1 + length
    step = 1
    while len(chars) < end:
        # Step N copies the N letters starting at letter N, reversed.
        chars.extend(reversed(chars[step - 1 : 2 * step - 1]))
        step += 1
    return "".join(chars[start - 1 : end])


def char_at(seed: str, pos: int) -> str:
    """Return the letter at 1-indexed ``pos`` without building the string.

    After step n the string has length L(n) = len(seed) + n(n+1)/2. A
    position L(n-1) + k (1 <= k <= n) was written by step n, which copies
    positions n..2n-1 reversed, so it equals position 2n - k. Each mapping
    shrinks the position to roughly its square root, so this converges fast.
    """
    base = len(seed)
    while pos > base:
        # Smallest n with base + n(n+1)/2 >= pos.
        n = (math.isqrt(8 * (pos - base)) - 1) // 2
        while base + n * (n + 1) // 2 < pos:
            n += 1
        k = pos - (base + (n - 1) * n // 2)
        pos = 2 * n - k
    return seed[pos - 1]


def part_two(text: str) -> int | str:
    """Locate each password letter at the offset start by tracing back."""
    seed, start, length = parse(text)
    start += 100_000_000_000_000
    return "".join(char_at(seed, start + i) for i in range(length))


if __name__ == "__main__":
    data = open(sys.argv[1] if len(sys.argv) > 1 else "input.txt").read()
    print(part_one(data))
    print(part_two(data))
