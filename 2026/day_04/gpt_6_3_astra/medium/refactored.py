def _minimum_instructions(barcode: str) -> int:
    """Find the shortest repeating pattern compatible with all known colours."""
    colours = set(barcode)
    colours.discard("?")
    if len(colours) <= 1:
        return 1 if barcode else 0

    # Reserve at least one instruction for each distinct colour.
    for period in range(len(colours), len(barcode)):
        slots = list(barcode[:period])
        for i in range(period, len(barcode)):
            colour = barcode[i]
            if colour == "?":
                continue

            # Keep the first known colour even across missing repetitions.
            slot = i % period
            if slots[slot] == "?":
                slots[slot] = colour
            elif slots[slot] != colour:
                break
        else:
            return period
    return len(barcode)


def part_one(text: str) -> int:
    """Sum the minimum instruction counts for individual barcodes."""
    return sum(_minimum_instructions(line) for line in text.splitlines())


def part_two(text: str) -> int:
    """Find the minimum instruction count for the combined barcode."""
    return _minimum_instructions("".join(text.split()))
