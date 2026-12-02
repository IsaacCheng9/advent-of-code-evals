"""Advent of Code 2026 Day 2: Fulminating Farmland."""

from operator import ge
from pathlib import Path

_COLORS = "roygbv"
_CYCLE_LEN = len(_COLORS)
# Order colors by increasing distance from red (o=1, y=2, ..., r=6).
_OFFSET_ORDER = _COLORS[1:] + _COLORS[0]
_COLOR_RANKS = bytes.maketrans(
    _COLORS.encode("ascii"),
    bytes(range(_CYCLE_LEN)),
)


def part_one(text: str) -> int:
    """Compute total distance traveled following the waypoint color program.

    Each transition from rank u to v travels ``(v - u) + 6 * (v <= u)``, so
    the sum telescopes to ``6 * laps + final_rank`` starting from red (0),
    where a new lap begins whenever the next rank does not strictly increase.

    Args:
        text: Puzzle input containing the sequence of waypoint color codes.

    Returns:
        Total distance traveled across all instructions.
    """
    program = text.strip()
    if not program:
        return 0
    ranks = program.encode("ascii").translate(_COLOR_RANKS)
    # Prepend rank 0 (red) so map(ge, ...) checks every transition and counts
    # each wrap where prev_rank >= next_rank.
    laps = sum(map(ge, b"\x00" + ranks, ranks, strict=False))
    return _CYCLE_LEN * laps + ranks[-1]


def part_two(text: str) -> int:
    """Compute total distance under the Elves' greedy rearrangement rule.

    From red, picking the furthest remaining color visits present colors in
    reverse cyclic order (r, v, b, g, y, o), exhausting all copies of each
    color consecutively. If only r is present, every move travels 6. Otherwise,
    only the move from r to the first non-r color avoids a wrap, giving n - 1
    laps plus the final color's rank (the earliest present color in oygbv).
    Both cases unify to ``6 * (n - 1) + offset`` using 1-based offsets in
    ``oygbvr``.

    Args:
        text: Puzzle input containing the sequence of waypoint color codes.

    Returns:
        Total distance traveled across the rearranged instructions.

    Raises:
        ValueError: If a non-empty program contains no valid color codes.
    """
    program = text.strip()
    if not program:
        return 0
    for offset, color in enumerate(_OFFSET_ORDER, start=1):
        if color in program:
            return _CYCLE_LEN * (len(program) - 1) + offset
    raise ValueError("Program contains no valid waypoint colors.")


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
