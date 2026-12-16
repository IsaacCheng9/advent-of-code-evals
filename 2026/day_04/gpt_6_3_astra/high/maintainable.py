import sys


def _minimum_instructions(barcode: str) -> int:
    """Find the shortest repeating sequence that matches every known colour."""
    known = [(i, colour) for i, colour in enumerate(barcode) if colour != "?"]

    for period in range(1, len(barcode)):
        # Assign each instruction a colour the first time it is needed.
        instructions = ["?"] * period
        for position, colour in known:
            slot = position % period
            if instructions[slot] == "?":
                instructions[slot] = colour
            elif instructions[slot] != colour:
                break
        else:
            return period

    return len(barcode)


def part_one(text: str) -> int:
    """Sum the minimum instruction counts for the individual barcodes."""
    return sum(_minimum_instructions(line) for line in text.splitlines())


def part_two(text: str) -> int:
    """Find the minimum instruction count after joining all lines."""
    return _minimum_instructions("".join(text.splitlines()))


if __name__ == "__main__":
    puzzle_input = sys.stdin.read()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
