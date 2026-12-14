"""Solve Advent of Code 2026 Day 4, Perilous Pier."""


def _can_share_instruction(colours: str) -> bool:
    """Check whether all legible colours agree."""
    known = None
    for colour in colours:
        if colour == "?":
            continue
        if known is None:
            known = colour
        elif colour != known:
            return False
    return True


def _minimum_instructions(barcode: str) -> int:
    """Find the shortest period consistent with the known colours."""
    if not barcode:
        return 0

    # Trim damaged ends without changing the distances between known colours.
    barcode = barcode.strip("?")
    if len(barcode) < 2:
        return 1

    for period in range(1, len(barcode)):
        # Check the positions printed by each instruction, including repeats
        # separated by one or more unreadable colours.
        for offset in range(period):
            if not _can_share_instruction(barcode[offset::period]):
                break
        else:
            return period
    return len(barcode)


def part_one(text: str) -> int:
    """Sum the minimum instruction counts for the individual barcodes."""
    return sum(map(_minimum_instructions, text.splitlines()))


def part_two(text: str) -> int:
    """Find the minimum instruction count for the joined barcode."""
    return _minimum_instructions("".join(text.split()))
