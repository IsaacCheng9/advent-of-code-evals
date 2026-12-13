"""Advent of Code 2026 Day 4: Perilous Pier."""

import sys


def min_period(code: str) -> int:
    """Return the smallest period consistent with all known colours."""
    n = len(code)
    for p in range(1, n + 1):
        seen: dict[int, str] = {}
        ok = True
        for i, c in enumerate(code):
            if c == "?":
                continue
            prev = seen.setdefault(i % p, c)
            if prev != c:
                ok = False
                break
        if ok:
            return p
    return n


def part_one(text: str) -> int | str:
    return sum(min_period(line) for line in text.split() if line)


def part_two(text: str) -> int | str:
    return min_period("".join(text.split()))


if __name__ == "__main__":
    data = open(sys.argv[1] if len(sys.argv) > 1 else "input.txt").read()
    print(part_one(data))
    print(part_two(data))
