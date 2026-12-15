"""Advent of Code 2026 Day 8: Word Pass."""

import math
from dataclasses import dataclass
from pathlib import Path

PART_TWO_START_OFFSET = 100_000_000_000_000
DEFAULT_INPUT_PATH = Path(__file__).resolve().parents[2] / "input.txt"


@dataclass(frozen=True, slots=True)
class PuzzleInput:
    """Validated parameters for the Day 8 password extension algorithm."""

    seed: str
    password_start: int
    password_length: int

    def __post_init__(self) -> None:
        if not self.seed:
            raise ValueError("Seed must not be empty.")
        if self.password_start < 1:
            raise ValueError(
                f"Password start must be at least 1, got {self.password_start}."
            )
        if self.password_length < 0:
            raise ValueError(
                f"Password length must be non-negative, got {self.password_length}."
            )


def parse_input(text: str) -> PuzzleInput:
    """Parse the seed, 1-based password start, and password length.

    Args:
        text: Raw puzzle input containing 'Key: value' parameter lines.

    Returns:
        Validated PuzzleInput instance.

    Raises:
        ValueError: If a line is malformed, a required field is missing, or
            any parsed parameter is invalid.
    """
    fields: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"Expected 'Key: value' line, got {line!r}.")
        fields[key.strip().lower()] = value.strip()

    try:
        seed = fields["seed"]
        password_start = int(fields["password start"])
        password_length = int(fields["password length"])
    except KeyError as exc:
        raise ValueError(f"Missing required input field: {exc}") from exc

    return PuzzleInput(
        seed=seed,
        password_start=password_start,
        password_length=password_length,
    )


def _trace_back_one_step(index: int, seed_len: int) -> int:
    """Map an appended 0-based index back to its source index.

    Steps 1 through N - 1 append T(N - 1) = N * (N - 1) // 2 characters after
    the seed. Step N then copies the N characters at 0-based indices
    [N - 1, 2N - 2] in reverse order, placing them at appended offsets
    [T(N - 1), T(N) - 1].

    Args:
        index: 0-based index strictly past the initial seed.
        seed_len: Length of the initial seed string.

    Returns:
        The 0-based source index from which ``index`` was copied.
    """
    appended_offset = index - seed_len
    # Locate step N where N*(N - 1)//2 <= appended_offset < N*(N + 1)//2.
    step = (math.isqrt(8 * appended_offset + 1) + 1) // 2
    step_start = step * (step - 1) // 2
    offset_in_step = appended_offset - step_start
    source_end = 2 * step - 2
    return source_end - offset_in_step


def char_at(seed: str, index: int) -> str:
    """Resolve the character at a 0-based index in the extended string.

    Each backtracking step reduces an index ``i`` to at most ``O(sqrt(i))``, so
    resolving any index takes ``O(log log index)`` steps without materialising
    the extended string.

    Args:
        seed: Starting string of letters.
        index: Non-negative 0-based index into the extended string.

    Returns:
        The single character at ``index``.

    Raises:
        ValueError: If ``seed`` is empty, ``index`` is negative, or ``seed`` is
            too short to extend to ``index``.
    """
    if not seed:
        raise ValueError("Seed must not be empty.")
    if index < 0:
        raise ValueError(f"Index must be non-negative, got {index}.")

    seed_len = len(seed)
    current = index
    while current >= seed_len:
        previous = _trace_back_one_step(current, seed_len)
        if previous >= current:
            raise ValueError(
                "Seed must have at least 2 characters to extend past step 1."
            )
        current = previous
    return seed[current]


def extract_password(puzzle: PuzzleInput, start_offset: int = 0) -> str:
    """Extract the password slice from the extended string.

    Args:
        puzzle: Parsed seed, 1-based start position, and password length.
        start_offset: Additional offset added to ``puzzle.password_start``.

    Returns:
        The extracted password string.

    Raises:
        ValueError: If the shifted 1-based start position is less than 1.
    """
    start_position = puzzle.password_start + start_offset
    if start_position < 1:
        raise ValueError(f"Password start must be at least 1, got {start_position}.")
    start_index = start_position - 1
    return "".join(
        char_at(puzzle.seed, start_index + offset)
        for offset in range(puzzle.password_length)
    )


def part_one(text: str) -> str:
    """Compute the Part 1 password from the puzzle input.

    Args:
        text: Raw puzzle input text.

    Returns:
        The extracted Part 1 password string.
    """
    return extract_password(parse_input(text))


def part_two(text: str) -> str:
    """Compute the Part 2 password with the shifted password start.

    Args:
        text: Raw puzzle input text.

    Returns:
        The extracted Part 2 password string.
    """
    return extract_password(parse_input(text), start_offset=PART_TWO_START_OFFSET)


def main() -> None:
    """Run solutions against the local Day 8 input file."""
    text = DEFAULT_INPUT_PATH.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
