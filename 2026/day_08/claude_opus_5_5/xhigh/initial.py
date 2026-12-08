"""Advent of Code 2026 Day 8: Word Pass."""

import sys
from math import isqrt
from pathlib import Path

PART_TWO_OFFSET = 100_000_000_000_000


def parse(text: str) -> tuple[str, int, int]:
    """Parse the seed, 1-based password start, and password length."""
    fields = {}
    for line in text.strip().splitlines():
        key, _, value = line.partition(":")
        fields[key.strip().lower()] = value.strip()
    return (
        fields["seed"],
        int(fields["password start"]),
        int(fields["password length"]),
    )


def extend(seed: str, min_length: int) -> str:
    """Extend the seed until it holds at least min_length letters.

    On step N, append the reverse of the N letters starting at the Nth
    (1-based) letter, i.e. s[N - 1 : 2N - 1] reversed.
    """
    letters = list(seed)
    step = 1
    while len(letters) < min_length:
        letters.extend(reversed(letters[step - 1 : 2 * step - 1]))
        step += 1
    return "".join(letters)


def part_one(text: str) -> int | str:
    seed, start, length = parse(text)
    end = start - 1 + length
    return extend(seed, end)[start - 1 : end]


def letter_at(seed: str, index: int) -> str:
    """Return the letter at a 0-based index of the fully extended string.

    Step N appends N letters starting at index L + N(N - 1)/2, where L is
    the seed length. The kth appended letter (0-based) is a copy of the
    letter at index 2N - 2 - k, which lies much earlier in the string, so
    repeatedly map the index back until it falls within the seed.
    """
    base = len(seed)
    while index >= base:
        # Find the largest step N with base + N(N - 1)/2 <= index.
        offset = index - base
        step = (1 + isqrt(1 + 8 * offset)) // 2
        while step * (step - 1) // 2 > offset:
            step -= 1
        while (step + 1) * step // 2 <= offset:
            step += 1
        k = offset - step * (step - 1) // 2
        index = 2 * step - 2 - k
    return seed[index]


def part_two(text: str) -> int | str:
    seed, start, length = parse(text)
    first = start + PART_TWO_OFFSET - 1
    return "".join(letter_at(seed, i) for i in range(first, first + length))


if __name__ == "__main__":
    data = Path(sys.argv[1]).read_text() if len(sys.argv) > 1 else sys.stdin.read()
    print(part_one(data))
    print(part_two(data))
