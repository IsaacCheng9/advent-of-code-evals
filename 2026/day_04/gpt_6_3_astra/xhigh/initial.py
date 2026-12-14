"""Solve Advent of Code 2026 Day 4, Perilous Pier."""


def _minimum_instructions(barcode: str) -> int:
    """Find the shortest period consistent with the known colours."""
    for period in range(1, len(barcode)):
        # Group positions printed by the same instruction, ignoring damage.
        if all(
            len(set(barcode[offset::period]) - {"?"}) <= 1
            for offset in range(period)
        ):
            return period
    return len(barcode)


def part_one(text: str) -> int | str:
    """Sum the minimum instruction counts for the damaged barcodes."""
    return sum(_minimum_instructions(barcode) for barcode in text.splitlines())


def part_two(text: str) -> int | str:
    """Find the shortest period after joining the barcode fragments."""
    return _minimum_instructions("".join(text.split()))
