import sys


def _minimum_instructions(barcode: str) -> int:
    """Find the shortest period whose slots each require at most one colour."""
    known = [(i, colour) for i, colour in enumerate(barcode) if colour != "?"]

    def compatible(distance: int) -> bool:
        """Check that known colours this far apart always agree."""
        for index, colour in known:
            if index + distance >= len(barcode):
                break
            if barcode[index + distance] not in ("?", colour):
                return False
        return True

    # Check every multiple because a wildcard can hide a conflict between
    # non-adjacent repetitions of the same slot.
    for period in range(1, len(barcode)):
        if all(compatible(d) for d in range(period, len(barcode), period)):
            return period
    return len(barcode)


def part_one(text: str) -> int:
    """Sum the minimum instruction counts for all barcodes."""
    return sum(_minimum_instructions(line) for line in text.splitlines())


def part_two(text: str) -> int:
    """Find the minimum instruction count for the joined barcode."""
    return _minimum_instructions("".join(text.splitlines()))


if __name__ == "__main__":
    puzzle_input = sys.stdin.read()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
