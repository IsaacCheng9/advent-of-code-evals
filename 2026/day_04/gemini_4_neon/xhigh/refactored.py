"""Advent of Code 2026 Day 4: Perilous Pier."""

import sys
from pathlib import Path

type TranslationTable = dict[int, int]
type PlaneTables = tuple[TranslationTable, tuple[TranslationTable, ...]]

_STANDARD_COLORS = "roygbv"
_STANDARD_CHARS = frozenset(_STANDARD_COLORS + "?")

_BITMASK_THRESHOLD = 48
_WITNESS_SAMPLE_LIMIT = 24
_REVERSE_WITNESS_TRIGGER = 4


def _make_plane_tables(colors: str) -> PlaneTables:
    """Build ``str.translate`` tables encoding ``colors`` into bit-planes.

    Maps every color to a distinct ``bit_count``-bit integer and excludes '?'
    wildcards via a separate ``known`` mask.

    Args:
        colors: String of distinct non-wildcard color characters.

    Returns:
        Tuple of ``(known_table, plane_tables)``.
    """
    alphabet = colors + "?"
    known_table = str.maketrans(alphabet, "1" * len(colors) + "0")
    bit_count = (len(colors) - 1).bit_length()
    plane_tables = tuple(
        str.maketrans(
            alphabet,
            "".join("1" if (code >> bit) & 1 else "0" for code in range(len(colors)))
            + "0",
        )
        for bit in range(bit_count)
    )
    return known_table, plane_tables


_STANDARD_PLANE_TABLES: PlaneTables = _make_plane_tables(_STANDARD_COLORS)


def _plane_tables_for(trimmed: str) -> PlaneTables:
    """Return translation tables mapping a barcode into binary bit-planes.

    Uses prebuilt tables for the standard six-color alphabet and falls back
    to dynamically constructed tables for arbitrary character sets.

    Args:
        trimmed: Barcode string with outer '?' wildcards removed.

    Returns:
        Tuple of ``(known_table, plane_tables)`` for ``str.translate``.
    """
    if _STANDARD_CHARS.issuperset(trimmed):
        return _STANDARD_PLANE_TABLES
    return _make_plane_tables("".join(sorted(set(trimmed) - {"?"})))


def _build_bit_planes(
    trimmed: str, tables: PlaneTables
) -> tuple[int, list[tuple[int, int]]]:
    """Encode known color positions into active binary bit-planes.

    Each returned ``(ones, zeros)`` pair partitions all known positions by one
    bit of the color code, omitting planes where every known color agrees.

    Args:
        trimmed: Non-empty barcode string with outer '?' wildcards removed.
        tables: Translation tables returned by ``_plane_tables_for``.

    Returns:
        Tuple of ``(known_mask, planes)``.
    """
    known_table, plane_tables = tables
    known = int(trimmed.translate(known_table), 2)
    planes = [
        (ones, zeros)
        for table in plane_tables
        if (ones := int(trimmed.translate(table), 2)) and (zeros := known ^ ones)
    ]
    return known, planes


def _forbidden_distances(planes: list[tuple[int, int]], known: int) -> int:
    """Compute a bitmask of distances ruled out by sampled witness positions.

    For any known position ``pos`` belonging to one side of a bit-plane, every
    higher bit set in the opposite side marks a distance ``d`` where two known
    positions disagree, proving period ``d`` invalid.

    Args:
        planes: Active ``(ones, zeros)`` bit-plane pairs.
        known: Bitmask of all non-wildcard positions.

    Returns:
        Bitmask whose bit ``d`` is set when distance ``d`` has a conflict.
    """
    # Seed from both halves of every plane so rare colors are always sampled.
    seeds = {
        bit.bit_length() - 1
        for ones, zeros in planes
        for bit in (ones & -ones, zeros & -zeros)
    }
    remaining = known
    while remaining and len(seeds) < _WITNESS_SAMPLE_LIMIT:
        lsb = remaining & -remaining
        seeds.add(lsb.bit_length() - 1)
        remaining ^= lsb

    forbidden = 0
    for pos in seeds:
        mask = 1 << pos
        for ones, zeros in planes:
            forbidden |= (zeros if ones & mask else ones) >> pos
    return forbidden


def _is_valid_period(planes: list[tuple[int, int]], length: int, period: int) -> bool:
    """Check whether all known colors agree within every residue class.

    Repeatedly folds the upper half of ``period``-sized blocks onto the lower
    half in O(log(length / period)) shifts with halving bit-width, totaling
    O(length / w) machine-word operations per period.

    Args:
        planes: Active ``(ones, zeros)`` bit-plane pairs.
        length: Bit-width of the trimmed barcode.
        period: Candidate repeating pattern length.

    Returns:
        True if no residue class modulo ``period`` has conflicting colors.
    """
    for plane_ones, plane_zeros in planes:
        ones, zeros = plane_ones, plane_zeros
        blocks = (length + period - 1) // period
        while blocks > 1:
            half = (blocks + 1) >> 1
            shift = half * period
            if (ones & (zeros >> shift)) or (zeros & (ones >> shift)):
                return False
            if half > 1:
                low_mask = (1 << shift) - 1
                ones = (ones & low_mask) | (ones >> shift)
                zeros = (zeros & low_mask) | (zeros >> shift)
            blocks = half
    return True


def _min_period_short(trimmed: str) -> int:
    """Return the minimum period for a short wildcard-trimmed barcode.

    Args:
        trimmed: Barcode of length >= 2 with no leading or trailing '?'.

    Returns:
        Fewest single-color instructions needed to print the barcode.
    """
    length = len(trimmed)
    known = trimmed.replace("?", "")
    if known.count(known[0]) == len(known):
        return 1

    for period in range(2, length):
        # Offsets >= length - period contain a single character and cannot
        # conflict.
        for offset in range(min(period, length - period)):
            residue = trimmed[offset::period].replace("?", "")
            if len(residue) > 1 and residue.count(residue[0]) != len(residue):
                break
        else:
            return period
    return length


def _min_period_bitmask(trimmed: str) -> int:
    """Return the minimum period for a long barcode via bit-plane folding.

    Args:
        trimmed: Barcode of length >= 2 with no leading or trailing '?'.

    Returns:
        Fewest single-color instructions needed to print the barcode.
    """
    length = len(trimmed)
    tables = _plane_tables_for(trimmed)
    known, planes = _build_bit_planes(trimmed, tables)
    if not planes:
        return 1

    # Bits 1..length-1 represent candidate periods smaller than length.
    candidates = ((1 << length) - 2) & ~_forbidden_distances(planes, known)
    failures = 0
    while candidates:
        lsb = candidates & -candidates
        period = lsb.bit_length() - 1
        candidates ^= lsb
        if _is_valid_period(planes, length, period):
            return period
        failures += 1
        if failures == _REVERSE_WITNESS_TRIGGER:
            # Periodicity is invariant under reversal; sample from the other
            # end when early witnesses miss tail-heavy conflicts.
            rev_known, rev_planes = _build_bit_planes(trimmed[::-1], tables)
            candidates &= ~_forbidden_distances(rev_planes, rev_known)
    return length


def _min_instructions(barcode: str) -> int:
    """Return the minimum instruction count to reproduce a damaged barcode.

    Leading and trailing '?' wildcards do not constrain periodicity because
    any valid repeating pattern can be cyclically shifted to align with the
    trimmed interior.

    Args:
        barcode: Barcode string containing color letters and '?' wildcards.

    Returns:
        Fewest single-color instructions needed to print the barcode.
    """
    if not barcode:
        return 0
    trimmed = barcode.strip("?")
    if len(trimmed) <= 1:
        return 1
    if len(trimmed) <= _BITMASK_THRESHOLD:
        return _min_period_short(trimmed)
    return _min_period_bitmask(trimmed)


def part_one(text: str) -> int:
    """Compute the total minimum instructions required for all barcodes.

    Args:
        text: Raw puzzle input with one barcode per line.

    Returns:
        Sum of minimum instruction counts across all non-empty barcode lines.
    """
    return sum(_min_instructions(line) for line in text.split())


def part_two(text: str) -> int:
    """Compute the minimum instructions for the concatenated barcode.

    Args:
        text: Raw puzzle input containing a single barcode split by newlines.

    Returns:
        Fewest single-color instructions needed to print the full barcode.
    """
    return _min_instructions("".join(text.split()))


def main() -> None:
    """Read puzzle input and print both part solutions."""
    input_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
