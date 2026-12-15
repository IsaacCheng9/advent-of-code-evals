from math import isqrt


def _letter(seed: str, index: int) -> str:
    """Trace a zero-based index back through reversed copies to the seed."""
    while index >= len(seed):
        # Find the step whose block contains this offset after the seed.
        offset = index - len(seed)
        step = (1 + isqrt(8 * offset + 1)) // 2
        block_start = step * (step - 1) // 2

        # Map the start of the block to the last copied letter.
        index = 2 * step - 2 - (offset - block_start)
    return seed[index]


def _password(text: str, shift: int) -> str:
    """Read the password after shifting its one-based start position."""
    seed, start, length = (line.split(": ")[1] for line in text.splitlines())
    first = int(start) - 1 + shift
    return "".join(_letter(seed, i) for i in range(first, first + int(length)))


def part_one(text: str) -> str:
    """Return the password at the given position."""
    return _password(text, 0)


def part_two(text: str) -> str:
    """Return the password at the corrected position."""
    return _password(text, 100_000_000_000_000)
