"""Advent of Code 2026 Day 8: Word Pass."""

import math
from pathlib import Path

PART_TWO_OFFSET = 100_000_000_000_000


def parse_input(text: str) -> tuple[str, int, int]:
    """Parse the seed, 1-based password start, and password length.

    Args:
        text: Raw puzzle input containing key-value parameter lines.

    Returns:
        Tuple of ``(seed, password_start, password_length)``.

    Raises:
        ValueError: If any required field is missing from the input.
    """
    fields: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        key, _, value = line.partition(":")
        fields[key.strip().lower()] = value.strip()

    try:
        seed = fields["seed"]
        password_start = int(fields["password start"])
        password_length = int(fields["password length"])
    except KeyError as exc:
        raise ValueError(f"Missing required input field: {exc}") from exc

    return seed, password_start, password_length


def char_at(seed: str, index: int) -> str:
    """Resolve the character at a 0-based index in the extended string.

    Step N appends N characters copied in reverse from 0-based indices
    ``[N - 1, 2N - 2]`` starting at ``len(seed) + N * (N - 1) // 2``.
    Each reverse step maps an index ``i`` to at most ``O(sqrt(i))``, so
    resolving any index takes ``O(log log index)`` steps.

    Args:
        seed: Starting string of letters (must have length at least 2).
        index: 0-based index into the extended string.

    Returns:
        The single character at ``index``.
    """
    seed_len = len(seed)
    i = index
    while i >= seed_len:
        # Locate step N where N*(N-1)//2 <= d < N*(N+1)//2 via integer sqrt.
        d = i - seed_len
        step = (math.isqrt(8 * d + 1) + 1) // 2
        offset = d - step * (step - 1) // 2
        i = 2 * step - 2 - offset
    return seed[i]


def extract_password(seed: str, password_start: int, password_length: int) -> str:
    """Extract the password slice using 1-based start and length.

    Args:
        seed: Starting string of letters.
        password_start: 1-based starting position of the password.
        password_length: Number of characters in the password.

    Returns:
        The extracted password string.
    """
    start_idx = password_start - 1
    return "".join(
        char_at(seed, start_idx + offset) for offset in range(password_length)
    )


def part_one(text: str) -> int | str:
    """Compute the Part 1 password from the puzzle input.

    Args:
        text: Raw puzzle input text.

    Returns:
        The extracted Part 1 password string.
    """
    seed, password_start, password_length = parse_input(text)
    return extract_password(seed, password_start, password_length)


def part_two(text: str) -> int | str:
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
