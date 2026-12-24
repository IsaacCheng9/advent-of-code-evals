import sys


def _minimum_instructions(barcode: str) -> int:
    """Find the shortest period that reproduces every known colour."""
    length = len(barcode)
    known = [(i, colour) for i, colour in enumerate(barcode) if colour != "?"]

    for period in range(1, length):
        for index, colour in known:
            # Compare consecutive known colours in the same instruction slot.
            # Agreement along the chain guarantees the entire slot agrees.
            next_index = index + period
            while next_index < length and barcode[next_index] == "?":
                next_index += period
            if next_index < length and barcode[next_index] != colour:
                break
        else:
            return period

    return length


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
