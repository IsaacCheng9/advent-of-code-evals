"""Advent of Code 2026 Day 4: Perilous Pier."""

import sys
from pathlib import Path


def min_period(barcode: str) -> int:
    """Return the shortest instruction length that reproduces the barcode.

    A period p works when every residue class mod p contains at most one
    distinct known colour; '?' positions match anything.
    """
    n = len(barcode)
    for p in range(1, n + 1):
        ok = True
        for r in range(p):
            known = {c for c in barcode[r::p] if c != "?"}
            if len(known) > 1:
                ok = False
                break
        if ok:
            return p
    return max(n, 1)


def part_one(text: str) -> int | str:
    """Sum the minimum instruction counts over all barcodes."""
    return sum(min_period(line) for line in text.split() if line)


SLOT_BYTES = 3  # Each coefficient fits in 24 bits (pair counts <= n).


def _poly(barcode: str, chars: str, reverse: bool) -> int:
    """Encode positions holding any of chars as a packed big integer.

    Position i (or n - 1 - i when reversed) sets the low byte of slot i, so
    multiplying two such integers performs a polynomial convolution.
    """
    n = len(barcode)
    buf = bytearray(SLOT_BYTES * n)
    for i, c in enumerate(barcode):
        if c in chars:
            buf[SLOT_BYTES * (n - 1 - i if reverse else i)] = 1
    return int.from_bytes(buf, "little")


def fast_min_period(barcode: str) -> int:
    """Return the minimal period for a long barcode in near O(n log n).

    Two known positions i < j conflict when their colours differ. Correlating
    the known-position indicator with itself counts all known pairs at each
    distance d; subtracting the per-colour self-correlations leaves the count
    of differently coloured pairs at distance d. A period p is valid exactly
    when no conflicting distance is a multiple of p, checked by a harmonic
    sieve over multiples.
    """
    n = len(barcode)
    colours = sorted(set(barcode) - {"?"})
    known = "".join(colours)
    total = _poly(barcode, known, False) * _poly(barcode, known, True)
    same = sum(_poly(barcode, c, False) * _poly(barcode, c, True) for c in colours)
    raw = (total - same).to_bytes(SLOT_BYTES * (2 * n), "little")

    # The coefficient at slot n - 1 + d counts pairs with i - j = d.
    conflict = [False] * n
    for d in range(1, n):
        k = SLOT_BYTES * (n - 1 + d)
        conflict[d] = raw[k : k + SLOT_BYTES] != b"\x00" * SLOT_BYTES

    for p in range(1, n + 1):
        if not any(conflict[m] for m in range(p, n, p)):
            return p
    return max(n, 1)


def part_two(text: str) -> int | str:
    """Find the minimal period of the concatenated single barcode."""
    return fast_min_period("".join(text.split()))


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    data = Path(path).read_text()
    print(part_one(data))
    print(part_two(data))
