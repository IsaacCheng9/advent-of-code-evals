"""Advent of Code 2026 Day 2: Fulminating Farmland."""

from operator import ge
from pathlib import Path

COLORS = "roygbv"
CYCLE_LENGTH = len(COLORS)
_START_INDEX = b"\x00"
_INVALID_COLOR = 255
_COLOR_INDEX = {color: index for index, color in enumerate(COLORS)}
_COLOR_TABLE = bytes(_COLOR_INDEX.get(chr(byte), _INVALID_COLOR) for byte in range(256))


def _parse_program(text: str) -> bytes:
    """Validate the puzzle input and map each color to its cycle index.

    Encodes `r`, `o`, `y`, `g`, `b`, `v` as bytes `0` through `5` via a
    256-byte translation table so downstream scans run at C speed.

    Args:
        text: Puzzle input containing the robot's color program.

    Returns:
        Byte sequence of cycle indices in `0..5`.

    Raises:
        ValueError: If the program contains any character outside `roygbv`.
    """
    program = text.strip()
    if not program:
        return b""

    try:
        indices = program.encode("ascii").translate(_COLOR_TABLE)
    except UnicodeEncodeError:
        indices = None

    if indices is None or _INVALID_COLOR in indices:
        unknown = sorted(set(program) - _COLOR_INDEX.keys())
        raise ValueError(f"Unknown color(s) in program: {unknown}")

    return indices


def part_one(text: str) -> int:
    """Compute the total distance traveled by the robot along waypoints.

    Waypoints repeat the six-color cycle `r`, `o`, `y`, `g`, `b`, `v`,
    starting at `r` (index `0`). Moving from color index `prev` to `curr`
    stays in the current cycle when `prev < curr` and wraps into the next
    cycle when `prev >= curr`. The final position (total distance) therefore
    equals `wraps * 6 + final_index`. Runs in `O(n)` time.

    Args:
        text: Puzzle input containing the robot's color program.

    Returns:
        Total distance traveled across all instructions.

    Raises:
        ValueError: If the program contains an unknown color.
    """
    indices = _parse_program(text)
    if not indices:
        return 0

    previous = _START_INDEX + indices[:-1]
    wraps = sum(map(ge, previous, indices, strict=True))
    return wraps * CYCLE_LENGTH + indices[-1]


def part_two(text: str) -> int:
    """Compute the total distance after greedily rearranging the program.

    Always picking the remaining color that moves the robot furthest exhausts
    all `r` instructions first, then visits every other present color in
    strictly decreasing index order (`v`, `b`, `g`, `y`, `o`).

    If only `r` is present, every move wraps by `6` for distance `6 * n`.
    Otherwise, the single transition from `r` (index `0`) to the first non-`r`
    color is the only move that stays in the same cycle; all remaining `n - 1`
    moves wrap, ending on the smallest present non-`r` index `k` (`1..5`) for
    distance `(n - 1) * 6 + k`. Runs in `O(n)` time.

    Args:
        text: Puzzle input containing the robot's color program.

    Returns:
        Total distance traveled by the rearranged program.

    Raises:
        ValueError: If the program contains an unknown color.
    """
    indices = _parse_program(text)
    if not indices:
        return 0

    for final_index in range(1, CYCLE_LENGTH):
        if final_index in indices:
            return (len(indices) - 1) * CYCLE_LENGTH + final_index
    return len(indices) * CYCLE_LENGTH


def main() -> None:
    """Run solutions against the local puzzle input."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
