import sys


def _matches_period(barcode: str, period: int) -> bool:
    """Check that each instruction slot requires at most one colour."""
    for slot in range(period):
        required = "?"
        for colour in barcode[slot::period]:
            if colour == "?":
                continue
            if required == "?":
                required = colour
            elif colour != required:
                return False
    return True


def _minimum_instructions(barcode: str) -> int:
    """Find the shortest repeating instruction sequence for a barcode."""
    if not barcode:
        return 0

    # Trim wildcard ends since shifting the start only rotates the slots.
    barcode = barcode.strip("?")
    if not barcode:
        return 1

    for period in range(1, len(barcode)):
        if _matches_period(barcode, period):
            return period
    return len(barcode)


def part_one(text: str) -> int | str:
    """Sum the minimum instruction counts for the individual barcodes."""
    return sum(_minimum_instructions(line) for line in text.splitlines())


def part_two(text: str) -> int | str:
    """Find the minimum instruction count for the joined barcode."""
    return _minimum_instructions("".join(text.splitlines()))


if __name__ == "__main__":
    puzzle_input = sys.stdin.read()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
