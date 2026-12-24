"""Advent of Code 2026 Day 8: Word Pass."""

from math import isqrt
from pathlib import Path

PART_TWO_OFFSET = 100_000_000_000_000


def parse_input(text: str) -> tuple[str, int, int]:
    """Parse the seed, 1-based password start, and password length.

    Args:
        text: Raw puzzle input containing key-value parameter lines.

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
            raise ValueError(f"Invalid input line: {line!r}")
        fields[key.strip().lower()] = value.strip()

    try:
        seed = fields["seed"]
        password_start = int(fields["password start"])
        password_length = int(fields["password length"])
    except KeyError as exc:
        raise ValueError(f"Missing required input field: {exc}") from exc

    return seed, password_start, password_length


def _extract_slice(seed: str, start: int, stop: int) -> str:
    """Resolve the half-open slice ``[start, stop)`` of the extended string.

    Step ``n`` (1-based) appends ``n`` characters copied in reverse from
    0-based indices ``[n - 1, 2n - 2]`` starting at
    ``len(seed) + n * (n - 1) // 2``. While ``[start, stop)`` stays within a
    single step block, map both endpoints backwards iteratively and flip the
    orientation flag. Once the slice reaches the seed or crosses a block
    boundary, split it across blocks and recurse.

    Each backward step maps an index ``i`` into ``O(sqrt(i))``, so resolving
    any slice requires ``O(log log stop)`` levels.

    Args:
        seed: Starting string of letters (length at least 2).
        start: Inclusive 0-based start index.
        stop: Exclusive 0-based stop index.

    Returns:
        The substring at ``[start, stop)`` in the extended string.
    """
    if start >= stop:
        return ""

    seed_len = len(seed)
    flipped = False
    step = 1
    block_start = seed_len

    # Map single-block spans backwards without allocating intermediate text.
    while start >= seed_len:
        dist = start - seed_len
        # Solve n*(n-1)//2 <= dist < n*(n+1)//2 exactly with integer sqrt.
        step = (isqrt(8 * dist + 1) + 1) // 2
        block_start = seed_len + step * (step - 1) // 2
        if stop > block_start + step:
            break
        # Map [a, b) to reversed [mirror - b, mirror - a) since index j maps
        # to (block_start + 2 * step - 2) - j.
        mirror = block_start + 2 * step - 1
        start, stop = mirror - stop, mirror - start
        flipped = not flipped

    if stop <= seed_len:
        result = seed[start:stop]
    else:
        parts: list[str] = []
        pos = start
        if pos < seed_len:
            parts.append(seed[pos:seed_len])
            pos = seed_len
            step = 1
            block_start = seed_len

        # Walk consecutive step blocks covering [pos, stop).
        while pos < stop:
            block_end = block_start + step
            chunk_end = min(stop, block_end)
            mirror = block_start + 2 * step - 1
            chunk = _extract_slice(seed, mirror - chunk_end, mirror - pos)
            parts.append(chunk[::-1])
            pos = chunk_end
            block_start = block_end
            step += 1
        result = "".join(parts)

    return result[::-1] if flipped else result


def extract_password(seed: str, password_start: int, password_length: int) -> str:
    """Extract the password slice using 1-based start and length.

    Args:
        seed: Starting string of letters (must contain at least 2 characters).
        password_start: 1-based starting position of the password.
        password_length: Number of characters in the password.

    Returns:
        The extracted password string.

    Raises:
        ValueError: If parameters fall outside the valid domain.
    """
    if len(seed) < 2:
        raise ValueError("Seed must contain at least 2 characters")
    if password_start < 1:
        raise ValueError("Password start must be at least 1")
    if password_length < 0:
        raise ValueError("Password length must be non-negative")

    start_idx = password_start - 1
    return _extract_slice(seed, start_idx, start_idx + password_length)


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
    return extract_password(seed, password_start + PART_TWO_OFFSET, password_length)


def main() -> None:
    """Run solutions against the local Day 8 input file."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
