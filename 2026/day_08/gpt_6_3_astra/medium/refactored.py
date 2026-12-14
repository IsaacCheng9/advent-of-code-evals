from math import isqrt


def _substring(seed: str, start: int, length: int) -> str:
    """Read a zero-based range by tracing each overlapping block to its source."""
    stop = start + length
    if stop <= len(seed):
        return seed[start:stop]

    chunks = []
    if start < len(seed):
        chunks.append(seed[start:])
        start = len(seed)

    while start < stop:
        # Invert the triangular numbers to find the block containing start.
        offset = start - len(seed)
        step = (1 + isqrt(8 * offset + 1)) // 2
        within_block = offset - step * (step - 1) // 2

        # Step n appends the reverse of [n - 1, 2n - 1).
        count = min(stop - start, step - within_block)
        source_end = 2 * step - 1 - within_block
        chunks.append(_substring(seed, source_end - count, count)[::-1])
        start += count
    return "".join(chunks)


def _password(text: str, shift: int = 0) -> str:
    """Convert the one-based password position to a shifted zero-based index."""
    seed, start, length = (line.split()[-1] for line in text.splitlines())
    return _substring(seed, int(start) - 1 + shift, int(length))


def part_one(text: str) -> str:
    """Return the password at the given position."""
    return _password(text)


def part_two(text: str) -> str:
    """Return the password at the corrected position."""
    return _password(text, 100_000_000_000_000)
