"""Advent of Code 2026 Day 8: Word Pass."""

import sys
from math import isqrt
from pathlib import Path

PART_TWO_START_OFFSET = 100_000_000_000_000


def _parse_input(text: str) -> tuple[str, int, int]:
    """Parse the seed, 1-based password start, and password length.

    Args:
        text: Raw puzzle input containing key-value parameter lines.

    Returns:
        A tuple of (seed, password_start, password_length).

    Raises:
        ValueError: If required fields are missing or invalid.
    """
    fields: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"Invalid input line: {raw_line!r}")
        fields[key.strip().lower()] = value.strip()

    try:
        seed = fields["seed"]
        password_start = int(fields["password start"])
        password_length = int(fields["password length"])
    except KeyError as exc:
        raise ValueError(f"Missing required field: {exc.args[0]!r}") from exc

    if not seed:
        raise ValueError("Seed must not be empty.")
    if password_start < 1:
        raise ValueError("Password start must be at least 1.")
    if password_length < 0:
        raise ValueError("Password length must be non-negative.")

    return seed, password_start, password_length


def _extract_slice(seed: str, start: int, end: int, reverse: bool = False) -> str:
    """Return extended[start:end], reversed when requested.

    Invert whole slices in O(log log start) time while they stay within a
    single step's appended block, splitting only across block boundaries.
    Step N (1-based) copies extended[N - 1 : 2*N - 1] in reverse to
    [block_start, block_start + N), where
    block_start = len(seed) + N * (N - 1) // 2. Because target index
    block_start + j maps to source index 2*N - 2 - j, a half-open slice
    [lo, hi) inside that block mirrors to [mirror - hi, mirror - lo) in
    reverse, with mirror = block_start + 2*N - 1.

    Args:
        seed: Initial character sequence (length >= 2, or length 1 with
            end <= 2).
        start: Inclusive 0-based start index.
        end: Exclusive 0-based end index (must satisfy start < end).
        reverse: Whether to return the slice in reverse order.

    Returns:
        The requested substring of the extended string.
    """
    seed_len = len(seed)

    while start >= seed_len:
        # Solve N*(N - 1)/2 <= start - seed_len < N*(N + 1)/2 for step N.
        step = (isqrt(8 * (start - seed_len) + 1) + 1) // 2
        block_start = seed_len + step * (step - 1) // 2
        block_end = block_start + step
        if end <= block_end:
            # Reflect the whole slice when it fits inside one step's block.
            mirror = block_start + 2 * step - 1
            start, end = mirror - end, mirror - start
            reverse = not reverse
            continue

        # Split slices spanning multiple blocks across consecutive steps.
        parts: list[str] = []
        cursor = start
        while cursor < end:
            chunk_end = min(end, block_end)
            mirror = block_start + 2 * step - 1
            parts.append(
                _extract_slice(seed, mirror - chunk_end, mirror - cursor, not reverse)
            )
            cursor = chunk_end
            block_start = block_end
            step += 1
            block_end += step
        if reverse:
            parts.reverse()
        return "".join(parts)

    if end <= seed_len:
        return seed[start:end][::-1] if reverse else seed[start:end]
    head = seed[start:seed_len]
    tail = _extract_slice(seed, seed_len, end, reverse)
    return tail + head[::-1] if reverse else head + tail


def _extract_password(seed: str, password_start: int, password_length: int) -> str:
    """Extract a substring from the extended string without building it.

    Args:
        seed: Initial character sequence.
        password_start: 1-based starting position of the password.
        password_length: Number of characters to extract.

    Returns:
        The extracted password string.

    Raises:
        ValueError: If the seed is too short to reach the password end.
    """
    if password_length == 0:
        return ""
    start = password_start - 1
    end = start + password_length
    if len(seed) == 1 and end > 2:
        raise ValueError("Seed of length 1 cannot extend past 2 characters.")
    return _extract_slice(seed, start, end)


def part_one(text: str) -> int | str:
    """Solve Advent of Code 2026 Day 8 Part 1.

    Args:
        text: Raw puzzle input.

    Returns:
        The extracted password string.
    """
    seed, password_start, password_length = _parse_input(text)
    return _extract_password(seed, password_start, password_length)


def part_two(text: str) -> int | str:
    """Solve Advent of Code 2026 Day 8 Part 2.

    Args:
        text: Raw puzzle input.

    Returns:
        The extracted password string using the Part 2 start offset.
    """
    seed, password_start, password_length = _parse_input(text)
    return _extract_password(
        seed, password_start + PART_TWO_START_OFFSET, password_length
    )


def main() -> None:
    """Run the solver on a puzzle input file and print the results."""
    if len(sys.argv) > 1:
        input_path = Path(sys.argv[1])
    else:
        input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
