import sys


def _matches_period(barcode: str, known: list[tuple[int, str]], period: int) -> bool:
    """Check that each instruction slot requires at most one colour."""
    for index, colour in known:
        # Check every later use of this slot. In 'r?b', the wildcard hides
        # the conflict between the first and third uses for period one.
        for other in range(index + period, len(barcode), period):
            other_colour = barcode[other]
            if other_colour != "?" and other_colour != colour:
                return False
    return True


def _minimum_instructions(barcode: str) -> int:
    """Find the shortest repeating pattern consistent with the barcode."""
    known = [(i, colour) for i, colour in enumerate(barcode) if colour != "?"]
    for period in range(1, len(barcode)):
        if _matches_period(barcode, known, period):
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
