"""Advent of Code 2026 Day 8: Word Pass."""

from math import isqrt
from pathlib import Path
from typing import NamedTuple

PART_TWO_OFFSET = 100_000_000_000_000


class PuzzleInput(NamedTuple):
    """Parsed parameters for the Word Pass password generator."""

    seed: str
    password_start: int
    password_length: int


def parse_input(text: str) -> PuzzleInput:
    """Parse the seed, 1-based password start, and password length.

    Args:
        text: Raw puzzle input containing ``Key: value`` parameter lines.

    Returns:
        A ``PuzzleInput`` containing the seed, 1-based start, and length.

    Raises:
        ValueError: If any line is malformed or a required field is missing
            or out of range.
    """
    fields: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"Malformed input line: {raw_line!r}")
        fields[key.strip().lower()] = value.strip()

    try:
        seed = fields["seed"]
        password_start = int(fields["password start"])
        password_length = int(fields["password length"])
    except KeyError as exc:
        raise ValueError(f"Missing required input field: {exc}") from exc

    if not seed:
        raise ValueError("Seed must be non-empty.")
    if password_start < 1:
        raise ValueError("Password start must be at least 1.")
    if password_length < 0:
        raise ValueError("Password length must be non-negative.")

    return PuzzleInput(seed, password_start, password_length)


def _extract_slice(seed: str, start: int, end: int) -> str:
    """Return the 0-based half-open slice ``extended[start:end]``.

    Step N (1-based) appends N characters to ``[step_start, step_start + N)``
    where ``step_start = len(seed) + N * (N - 1) // 2``, copied in reverse
    from ``[N - 1, 2 * N - 1)``. When the requested interval fits within a
    single step, project it back to its reversed source interval in place;
    otherwise split along step boundaries and resolve each chunk.

    Args:
        seed: Starting string of letters.
        start: Inclusive 0-based start index.
        end: Exclusive 0-based end index.

    Returns:
        The substring ``extended[start:end]``.
    """
    seed_len = len(seed)
    is_reversed = False

    while start >= seed_len:
        # Solve N*(N-1)//2 <= d < N*(N+1)//2 for the step containing start.
        offset_past_seed = start - seed_len
        step = (isqrt(8 * offset_past_seed + 1) + 1) // 2
        step_start = seed_len + step * (step - 1) // 2
        step_end = step_start + step

        if end > step_end:
            chunks: list[str] = []
            pos = start
            while pos < end:
                chunk_end = min(end, step_start + step)
                src_end = 2 * step - 1 - (pos - step_start)
                src_start = src_end - (chunk_end - pos)
                chunks.append(_extract_slice(seed, src_start, src_end)[::-1])
                step_start += step
                step += 1
                pos = chunk_end
            result = "".join(chunks)
            return result[::-1] if is_reversed else result

        # Project the entire interval back to its reversed source in step N.
        src_end = 2 * step - 1 - (start - step_start)
        start = src_end - (end - start)
        end = src_end
        is_reversed = not is_reversed

    if end <= seed_len:
        result = seed[start:end]
    else:
        result = seed[start:seed_len] + _extract_slice(seed, seed_len, end)
    return result[::-1] if is_reversed else result


def extract_password(
    seed: str,
    password_start: int,
    password_length: int,
) -> str:
    """Extract the password slice using a 1-based start and length.

    Args:
        seed: Starting string of letters.
        password_start: 1-based starting position of the password.
        password_length: Number of characters in the password.

    Returns:
        The extracted password string.

    Raises:
        ValueError: If parameters are invalid or the seed cannot extend to
            the requested range.
    """
    if password_start < 1:
        raise ValueError("Password start must be at least 1.")
    if password_length < 0:
        raise ValueError("Password length must be non-negative.")
    if password_length == 0:
        return ""

    start = password_start - 1
    end = start + password_length
    if not seed or (len(seed) == 1 and end > 2):
        raise ValueError("Seed is too short to extend to the requested password range.")
    return _extract_slice(seed, start, end)


def part_one(text: str) -> str:
    """Compute the Part 1 password from the puzzle input.

    Args:
        text: Raw puzzle input text.

    Returns:
        The extracted Part 1 password string.
    """
    params = parse_input(text)
    return extract_password(
        params.seed,
        params.password_start,
        params.password_length,
    )


def part_two(text: str) -> str:
    """Compute the Part 2 password with the shifted password start.

    Args:
        text: Raw puzzle input text.

    Returns:
        The extracted Part 2 password string.
    """
    params = parse_input(text)
    return extract_password(
        params.seed,
        params.password_start + PART_TWO_OFFSET,
        params.password_length,
    )


def main() -> None:
    """Run solutions against the local Day 8 input file."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
