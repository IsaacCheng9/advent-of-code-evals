"""Solve Advent of Code 2026 Day 8, Word Pass."""

from math import isqrt

PART_TWO_START_OFFSET = 100_000_000_000_000


def _parse_input(text: str) -> tuple[str, int, int]:
    """Parse the seed, one-based password start, and password length.

    Args:
        text: Raw puzzle input containing key-value lines.

    Returns:
        A tuple of (seed, start, length), where start is one-based.
    """
    fields: dict[str, str] = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip()

    return (
        fields["Seed"],
        int(fields["Password start"]),
        int(fields["Password length"]),
    )


def _extract_slice(seed: str, start: int, end: int) -> str:
    """Return the half-open slice [start, end) of the extended string.

    Step n (1-based) appends the reversed slice [n - 1, 2n - 1) starting at
    offset n * (n - 1) // 2 past the seed. Map each contiguous chunk that
    falls within a single step's block directly back to its source slice,
    shrinking indices as O(sqrt(index)) per level for O(log log end) depth.

    Args:
        seed: Initial seed string (length at least 2).
        start: Inclusive zero-based start index.
        end: Exclusive zero-based end index.

    Returns:
        The substring at [start, end) in the extended string.
    """
    seed_len = len(seed)
    if end <= seed_len:
        return seed[start:end]

    parts: list[str] = []
    pos = start
    if pos < seed_len:
        parts.append(seed[pos:seed_len])
        pos = seed_len

    while pos < end:
        offset = pos - seed_len
        # Find step n with n * (n - 1) // 2 <= offset < n * (n + 1) // 2.
        step = (isqrt(8 * offset + 1) + 1) // 2
        block_start = step * (step - 1) // 2
        chunk_end = min(end, seed_len + block_start + step)

        # Step n copies [n - 1, 2n - 1) in reverse, so block offset k comes
        # from index 2n - 2 - k; add 1 for the exclusive slice upper bound.
        source_end = 2 * step - 1 - (offset - block_start)
        source_start = source_end - (chunk_end - pos)
        parts.append(_extract_slice(seed, source_start, source_end)[::-1])
        pos = chunk_end

    return "".join(parts)


def _solve(text: str, start_offset: int) -> str:
    """Return the password after shifting the one-based start position.

    Args:
        text: Raw puzzle input.
        start_offset: Offset added to the one-based password start.

    Returns:
        The extracted password string.
    """
    seed, start, length = _parse_input(text)
    first = start - 1 + start_offset
    return _extract_slice(seed, first, first + length)


def part_one(text: str) -> str:
    """Return the password at the configured start position.

    Args:
        text: Raw puzzle input.

    Returns:
        The Part One password.
    """
    return _solve(text, 0)


def part_two(text: str) -> str:
    """Return the password at the protocol-corrected start position.

    Args:
        text: Raw puzzle input.

    Returns:
        The Part Two password.
    """
    return _solve(text, PART_TWO_START_OFFSET)
