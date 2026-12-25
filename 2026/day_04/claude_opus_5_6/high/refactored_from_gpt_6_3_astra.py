import sys

UNKNOWN = "?"


def _min_instructions(barcode: str) -> int:
    """Find the shortest repeating instruction list that prints a barcode."""
    length = len(barcode)
    known = [(i, colour) for i, colour in enumerate(barcode) if colour != UNKNOWN]
    # Pad with unknowns so looking one period ahead never leaves the string.
    padded = barcode + UNKNOWN * length

    def is_printable(period: int) -> bool:
        """Check that every instruction needs to print at most one colour."""
        # Reject most periods cheaply by comparing adjacent repetitions.
        for index, colour in known:
            following = padded[index + period]
            if following != colour and following != UNKNOWN:
                return False

        # Catch conflicts between repetitions separated by unknown colours.
        instructions: dict[int, str] = {}
        for index, colour in known:
            if instructions.setdefault(index % period, colour) != colour:
                return False
        return True

    return next(filter(is_printable, range(1, length)), length)


def part_one(text: str) -> int:
    """Sum the fewest instructions needed for each line's barcode."""
    return sum(map(_min_instructions, text.splitlines()))


def part_two(text: str) -> int:
    """Find the fewest instructions needed for all lines joined together."""
    return _min_instructions("".join(text.splitlines()))


if __name__ == "__main__":
    puzzle_input = sys.stdin.read()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
