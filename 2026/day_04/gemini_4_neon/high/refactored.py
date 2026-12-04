"""Advent of Code 2026 Day 4: Perilous Pier."""

from collections import Counter
from pathlib import Path

_COLORS = "roygbv"
_ALPHABET = f"{_COLORS}?"
_COLOR_TABLES: tuple[tuple[str, dict[int, int]], ...] = tuple(
    (
        color,
        str.maketrans(
            _ALPHABET,
            "".join("1" if ch == color else "0" for ch in _ALPHABET),
        ),
    )
    for color in _COLORS
)
_PROBE_BITS = 512
_PROBE_MASK = (1 << _PROBE_BITS) - 1


def _fold_mask(mask: int, period: int, initial_step: int) -> int:
    """Fold all set bits of mask into [0, period) modulo period.

    Apply top-down power-of-two halving shifts starting from initial_step
    (the largest power-of-two multiple of period strictly below the barcode
    length), keeping total bit work linear in the barcode length.

    Args:
        mask: Bitmask of positions for a single color.
        period: Candidate repeating period.
        initial_step: Largest ``period * 2^k`` strictly less than barcode
            length.

    Returns:
        Bitmask of width ``period`` whose bit ``r`` is set iff ``mask`` has
        any set bit congruent to ``r`` modulo ``period``.
    """
    step = initial_step
    while step >= period:
        mask = (mask & ((1 << step) - 1)) | (mask >> step)
        step >>= 1
    return mask


def _is_valid_period(masks: list[int], period: int, length: int) -> bool:
    """Check whether all color masks remain disjoint modulo period.

    Args:
        masks: Non-empty color bitmasks for a barcode of length ``length``.
        period: Candidate repeating period with ``1 <= period < length``.
        length: Trimmed barcode length.

    Returns:
        True if no two distinct colors share a residue class modulo period.
    """
    initial_step = period << (((length - 1) // period).bit_length() - 1)
    seen = 0
    for mask in masks:
        folded = _fold_mask(mask, period, initial_step)
        if seen & folded:
            return False
        seen |= folded
    return True


def min_instructions(barcode: str) -> int:
    """Return the minimum repeating instruction length for a barcode.

    Args:
        barcode: Damaged barcode string containing color letters and '?'.

    Returns:
        Smallest positive period whose repeated pattern matches all known
        positions in ``barcode``.
    """
    # Strip leading and trailing wildcards because shifting all known indices
    # by a constant preserves congruence modulo any period.
    trimmed = barcode.strip("?")
    length = len(trimmed)
    if length <= 1:
        return 1

    masks = [
        int(trimmed.translate(table), 2)
        for color, table in _COLOR_TABLES
        if color in trimmed
    ]
    if len(masks) <= 1:
        return 1

    # Order the densest color first to maximize early collision detection.
    masks.sort(key=int.bit_count, reverse=True)
    primary = masks[0]
    others = 0
    for mask in masks[1:]:
        others |= mask

    # Probe a fixed low-bit window of the primary color against all other
    # colors at distance period. Any overlap proves a conflict modulo period;
    # candidates with no direct hit fall through to the exact fold check.
    probe = primary & _PROBE_MASK if length > _PROBE_BITS else primary

    # By the pigeonhole principle, any valid period needs at least one slot
    # per distinct known color.
    for period in range(len(masks), length):
        if (probe << period) & others:
            continue
        if _is_valid_period(masks, period, length):
            return period

    return length


def part_one(text: str) -> int:
    """Compute the total minimum instructions required for all barcodes.

    Args:
        text: Puzzle input with one barcode per line.

    Returns:
        Sum of minimum instruction counts across all non-empty lines.
    """
    counts = Counter(
        line.strip("?") for raw_line in text.splitlines() if (line := raw_line.strip())
    )
    return sum(min_instructions(barcode) * count for barcode, count in counts.items())


def part_two(text: str) -> int:
    """Compute the minimum instructions for the combined single barcode.

    Args:
        text: Puzzle input with whitespace splitting a single barcode.

    Returns:
        Minimum number of repeating instructions for the joined barcode.
    """
    return min_instructions("".join(text.split()))


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
