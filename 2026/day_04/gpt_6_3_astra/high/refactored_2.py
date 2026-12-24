import sys


def _minimum_instructions(barcode: str) -> int:
    """Find the shortest repeating sequence that matches every known colour."""
    length = len(barcode)
    known = [(i, colour) for i, colour in enumerate(barcode) if colour != "?"]

    def matches(period: int) -> bool:
        """Check that each instruction always prints the same known colour."""
        # Compare every multiple of the period. A wildcard can hide a
        # conflict between non-adjacent repeats, as in r?b with period 1.
        for distance in range(period, length, period):
            stop = length - distance
            for index, colour in known:
                if index >= stop:
                    break
                other = barcode[index + distance]
                if other != "?" and other != colour:
                    return False
        return True

    for period in range(1, length):
        if matches(period):
            return period
    return length


def part_one(text: str) -> int:
    """Sum the minimum instruction counts for the individual barcodes."""
    return sum(_minimum_instructions(line) for line in text.splitlines())


def part_two(text: str) -> int:
    """Find the minimum instruction count for the joined barcode."""
    return _minimum_instructions("".join(text.splitlines()))


if __name__ == "__main__":
    puzzle_input = sys.stdin.read()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
