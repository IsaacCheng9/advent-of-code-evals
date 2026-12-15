def _minimum_instructions(barcode: str) -> int:
    """Find the shortest period with at most one known colour per slot."""
    known = [(i, colour) for i, colour in enumerate(barcode) if colour != "?"]
    for period in range(1, len(barcode)):
        slots: dict[int, str] = {}
        for i, colour in known:
            if slots.setdefault(i % period, colour) != colour:
                break
        else:
            return period
    return len(barcode)


def part_one(text: str) -> int:
    """Sum the minimum instruction counts for all barcodes."""
    return sum(_minimum_instructions(line) for line in text.splitlines())


def part_two(text: str) -> int | str:
    """Find the shortest period across all lines of the single barcode."""
    return _minimum_instructions("".join(text.split()))
