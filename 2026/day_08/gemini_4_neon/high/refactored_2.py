"""Advent of Code 2026 Day 8: Word Pass."""

from math import isqrt
from pathlib import Path

PART_TWO_OFFSET = 100_000_000_000_000


def parse_input(text: str) -> tuple[str, int, int]:
    """Parse the seed, 1-based password start, and password length.

    Args:
        text: Raw puzzle input containing colon-separated key-value lines.

    Returns:
        Tuple of ``(seed, password_start, password_length)``.

    Raises:
        ValueError: If any line is malformed or a required field is missing.
    """
    fields: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"Malformed input line: {line!r}")
        fields[key.strip().lower()] = value.strip()

    try:
        seed = fields["seed"]
        password_start = int(fields["password start"])
        password_length = int(fields["password length"])
    except KeyError as exc:
        raise ValueError(f"Missing required input field: {exc}") from exc

    return seed, password_start, password_length


def _extract_slice(
    seed: str,
    start: int,
    stop: int,
    *,
    reverse: bool = False,
) -> str:
    """Resolve the half-open slice ``[start, stop)`` of the extended string.

    Step ``n`` (1-based) appends the reverse of 0-based slice
    ``[n - 1, 2n - 1)`` starting at ``len(seed) + n * (n - 1) // 2``. When a
    slice falls within a single step, map it back iteratively in place by
    toggling ``reverse``; split and recurse only when a slice crosses a step
    boundary or straddles the end of the seed.

    Args:
        seed: Starting string of letters.
        start: Inclusive 0-based start index.
        stop: Exclusive 0-based stop index.
        reverse: Whether to return the slice reversed.

    Returns:
        The resolved substring (reversed when ``reverse`` is true).
    """
    seed_len = len(seed)
    while start >= seed_len:
        # Solve n*(n - 1)//2 <= start - seed_len < n*(n + 1)//2 for step n.
        offset_past_seed = start - seed_len
        step = (isqrt(8 * offset_past_seed + 1) + 1) // 2
        step_start = seed_len + step * (step - 1) // 2
        step_end = step_start + step

        if stop <= step_end:
            # Map the whole slice into step's reversed source window in place.
            src_stop = 2 * step - 1 - (start - step_start)
            start = src_stop - (stop - start)
            stop = src_stop
            reverse = not reverse
            continue

        # Split slices crossing step boundaries into per-step reversed chunks.
        parts: list[str] = []
        pos = start
        while pos < stop:
            chunk_end = min(stop, step_end)
            src_stop = 2 * step - 1 - (pos - step_start)
            src_start = src_stop - (chunk_end - pos)
            parts.append(_extract_slice(seed, src_start, src_stop, reverse=True))
            pos = chunk_end
            step_start = step_end
            step += 1
            step_end = step_start + step

        segment = "".join(parts)
        return segment[::-1] if reverse else segment

    if stop <= seed_len:
        segment = seed[start:stop]
        return segment[::-1] if reverse else segment

    # Combine the seed prefix with the extended suffix from step 1 onwards.
    segment = seed[start:seed_len] + _extract_slice(seed, seed_len, stop)
    return segment[::-1] if reverse else segment


def extract_password(
    seed: str,
    password_start: int,
    password_length: int,
) -> str:
    """Extract the password slice using 1-based start and length.

    Args:
        seed: Starting string of letters.
        password_start: 1-based starting position of the password.
        password_length: Number of characters in the password.

    Returns:
        The extracted password string.

    Raises:
        ValueError: If parameters are out of range or the seed is too short to
            extend to the requested end index.
    """
    if password_start < 1:
        raise ValueError("Password start must be at least 1.")
    if password_length < 0:
        raise ValueError("Password length must be non-negative.")
    if password_length == 0:
        return ""

    start = password_start - 1
    stop = start + password_length
    if not seed or (len(seed) == 1 and stop > 2):
        raise ValueError(
            "Seed must have at least 2 characters to extend past length 2."
        )

    return _extract_slice(seed, start, stop)


def part_one(text: str) -> str:
    """Compute the Part 1 password from the puzzle input.

    Args:
        text: Raw puzzle input text.

    Returns:
        The extracted Part 1 password string.
    """
    seed, password_start, password_length = parse_input(text)
    return extract_password(seed, password_start, password_length)


def part_two(text: str) -> str:
    """Compute the Part 2 password with the shifted password start.

    Args:
        text: Raw puzzle input text.

    Returns:
        The extracted Part 2 password string.
    """
    seed, password_start, password_length = parse_input(text)
    return extract_password(
        seed,
        password_start + PART_TWO_OFFSET,
        password_length,
    )


def main() -> None:
    """Run solutions against the local Day 8 input file."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
