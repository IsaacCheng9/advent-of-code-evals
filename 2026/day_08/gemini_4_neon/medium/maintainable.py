"""Advent of Code 2026 Day 8: Word Pass."""

import math
from dataclasses import dataclass
from pathlib import Path

PART_TWO_START_OFFSET = 100_000_000_000_000


@dataclass(frozen=True, slots=True)
class PasswordSpec:
    """Parameters for extracting a password from an extended seed string."""

    seed: str
    start: int
    length: int


def parse_input(text: str) -> PasswordSpec:
    """Parse seed, password start, and password length from puzzle input.

    Args:
        text: Raw puzzle input containing 'Key: value' lines.

    Returns:
        Parsed password specification.

    Raises:
        ValueError: If required fields are missing or values are invalid.
    """
    fields: dict[str, str] = {}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if ":" not in stripped:
            raise ValueError(f"Expected 'Key: value' line, got: {stripped!r}")
        key, value = stripped.split(":", maxsplit=1)
        fields[key.strip()] = value.strip()

    required = ("Seed", "Password start", "Password length")
    missing = [key for key in required if key not in fields]
    if missing:
        raise ValueError(f"Missing required field(s): {', '.join(missing)}")

    seed = fields["Seed"]
    start = int(fields["Password start"])
    length = int(fields["Password length"])

    if not seed:
        raise ValueError("Seed must not be empty.")
    if start < 1:
        raise ValueError(f"Password start must be >= 1, got {start}.")
    if length < 0:
        raise ValueError(f"Password length must be >= 0, got {length}.")

    return PasswordSpec(seed=seed, start=start, length=length)


def _step_for_appended_index(appended_index: int) -> int:
    """Return the 1-indexed extension step that wrote appended_index.

    Steps 1..n append 1 + 2 + ... + n = n * (n + 1) // 2 characters in total,
    so appended_index belongs to the unique step n satisfying
    n * (n - 1) // 2 < appended_index <= n * (n + 1) // 2. Rearranging gives
    (2n - 1)^2 <= 8 * appended_index - 7 < (2n + 1)^2, so taking the exact
    integer square root yields either 2n - 1 or 2n, both of which map to n.

    Args:
        appended_index: 1-indexed position counting only appended characters.

    Returns:
        The 1-indexed step number that produced this character.
    """
    return (math.isqrt(8 * appended_index - 7) + 1) // 2


def _char_at(seed: str, pos: int) -> str:
    """Return the 1-indexed character at pos in the extended string.

    Each iteration identifies the step n that appended pos and maps pos back
    to its source in [n, 2n - 1], shrinking pos to O(sqrt(pos)) until it falls
    within the initial seed in O(log log pos) iterations.

    Args:
        seed: Initial seed string.
        pos: 1-indexed character position in the extended string.

    Returns:
        The single character at pos.
    """
    seed_len = len(seed)
    while pos > seed_len:
        appended_index = pos - seed_len
        step = _step_for_appended_index(appended_index)
        chars_before_step = step * (step - 1) // 2
        index_in_step = appended_index - chars_before_step
        # Step n appends [n, 2n - 1] in reverse: 1 -> 2n - 1, ..., n -> n.
        pos = 2 * step - index_in_step
    return seed[pos - 1]


def _extract_password(spec: PasswordSpec, start_offset: int = 0) -> str:
    """Extract a password substring from the extended seed string.

    Args:
        spec: Parsed seed and password window parameters.
        start_offset: Additional offset added to spec.start.

    Returns:
        The extracted password string.
    """
    start = spec.start + start_offset
    return "".join(
        _char_at(spec.seed, pos) for pos in range(start, start + spec.length)
    )


def part_one(text: str) -> str:
    """Extract the Part 1 password from the extended seed string.

    Args:
        text: Raw puzzle input text.

    Returns:
        The extracted Part 1 password.
    """
    return _extract_password(parse_input(text))


def part_two(text: str) -> str:
    """Extract the Part 2 password after applying the protocol offset.

    Args:
        text: Raw puzzle input text.

    Returns:
        The extracted Part 2 password.
    """
    return _extract_password(parse_input(text), start_offset=PART_TWO_START_OFFSET)


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
