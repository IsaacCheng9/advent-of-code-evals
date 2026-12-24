"""Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
from dataclasses import dataclass
from pathlib import Path

_BUTTON_RE = re.compile(r"\[([^\]]*)\]")
_PART_ONE_MAX_PRESSES = 3
_PART_TWO_MAX_VALUE = 9999


@dataclass(frozen=True, slots=True)
class ButtonSet:
    """Parsed, deduplicated microwave button operations.

    No-op transitions (such as multiplying by 0 or 1, dividing by 1, or
    replacing a digit sequence with itself) are dropped during parsing because
    0 is already reachable before any button press.
    """

    appends: tuple[tuple[int, int], ...]
    multiplies: tuple[int, ...]
    divides: tuple[int, ...]
    replacements: tuple[tuple[str, str], ...]
    has_oct: bool


def _is_ascii_digits(text: str) -> bool:
    """Return True if text is a non-empty string of ASCII decimal digits."""
    return bool(text) and text.isascii() and text.isdigit()


def parse_buttons(text: str) -> ButtonSet:
    """Parse all bracketed button definitions from puzzle input text.

    Args:
        text: Raw puzzle input containing bracketed button labels.

    Returns:
        Structured ButtonSet with duplicate and no-op buttons removed.

    Raises:
        ValueError: If any bracketed label is malformed or unknown.
    """
    appends: list[tuple[int, int]] = []
    multiplies: list[int] = []
    divides: list[int] = []
    replacements: list[tuple[str, str]] = []
    has_oct = False

    for match in _BUTTON_RE.finditer(text):
        label = match.group(1)
        if label == "oct":
            has_oct = True
        elif label == "bksp":
            divides.append(10)
        elif label.startswith("*") and _is_ascii_digits(label[1:]):
            factor = int(label[1:])
            if factor > 1:
                multiplies.append(factor)
        elif label.startswith("/") and _is_ascii_digits(label[1:]):
            divisor = int(label[1:])
            if divisor == 0:
                raise ValueError("Division by zero button: [/0]")
            if divisor > 1:
                divides.append(divisor)
        elif "->" in label:
            source, target = label.split("->", maxsplit=1)
            if not (_is_ascii_digits(source) and _is_ascii_digits(target)):
                raise ValueError(f"Invalid replacement button: [{label}]")
            if source != target:
                replacements.append((source, target))
        elif _is_ascii_digits(label):
            appends.append((10 ** len(label), int(label)))
        else:
            raise ValueError(f"Unknown button label: [{label}]")

    return ButtonSet(
        appends=tuple(dict.fromkeys(appends)),
        multiplies=tuple(dict.fromkeys(multiplies)),
        divides=tuple(dict.fromkeys(divides)),
        replacements=tuple(dict.fromkeys(replacements)),
        has_oct=has_oct,
    )


def _max_octal_input(max_value: int) -> int:
    """Return the largest integer whose octal digits as base 10 fit max_value.

    Replacing the first digit greater than '7' and all trailing digits with '7'
    gives the greatest base-10 numeral composed solely of octal digits that is
    at most max_value; interpreting it in base 8 yields the exact input bound.

    Args:
        max_value: Non-negative inclusive upper bound on displayed values.

    Returns:
        Largest integer v such that int(f"{v:o}") <= max_value.
    """
    digits = str(max_value)
    for index, ch in enumerate(digits):
        if ch > "7":
            clamped = digits[:index] + "7" * (len(digits) - index)
            return int(clamped, 8)
    return int(digits, 8)


def _expand_frontier(
    buttons: ButtonSet,
    frontier: list[int],
    max_value: int | None,
    oct_limit: int | None,
) -> list[int]:
    """Generate all valid next values from one BFS frontier wave.

    Applies each button across the entire frontier in turn so input bounds can
    filter out overflowing transitions before computing them, and shares a
    single string conversion per value across all replacement buttons.

    Args:
        buttons: Available microwave button operations.
        frontier: Current wave of distinct display values to expand.
        max_value: Inclusive display upper bound, or None for unbounded.
        oct_limit: Largest input whose octal display fits max_value, or None
            when unbounded.

    Returns:
        List of candidate next values within max_value (may contain
        duplicates).
    """
    candidates: list[int] = []

    for shift, digits in buttons.appends:
        if max_value is None:
            candidates.extend([value * shift + digits for value in frontier])
        elif digits <= max_value:
            limit = (max_value - digits) // shift
            candidates.extend(
                [value * shift + digits for value in frontier if value <= limit]
            )

    for factor in buttons.multiplies:
        if max_value is None:
            candidates.extend([value * factor for value in frontier])
        else:
            limit = max_value // factor
            candidates.extend([value * factor for value in frontier if value <= limit])

    for divisor in buttons.divides:
        candidates.extend([value // divisor for value in frontier])

    if buttons.has_oct:
        if oct_limit is None:
            candidates.extend([int(f"{value:o}") for value in frontier])
        else:
            candidates.extend(
                [int(f"{value:o}") for value in frontier if value <= oct_limit]
            )

    if buttons.replacements:
        texts = list(map(str, frontier))
        for source, target in buttons.replacements:
            if max_value is None:
                candidates.extend(
                    [
                        int(text.replace(source, target))
                        for text in texts
                        if source in text
                    ]
                )
            else:
                candidates.extend(
                    [
                        nxt
                        for text in texts
                        if source in text
                        and (nxt := int(text.replace(source, target))) <= max_value
                    ]
                )

    return candidates


def sum_reachable(
    buttons: ButtonSet,
    *,
    max_presses: int | None = None,
    max_value: int | None = None,
) -> int:
    """Compute the sum of distinct values reachable from 0.

    Uses wave-by-wave breadth-first search with a dense bytearray lookup when
    max_value is bounded and a hash set otherwise.

    Args:
        buttons: Available microwave button operations.
        max_presses: Maximum number of button presses allowed, or None for
            unlimited presses.
        max_value: Maximum displayable integer value, or None for unbounded.

    Returns:
        Sum of all distinct integers reachable from 0 under the given bounds.

    Raises:
        ValueError: If both bounds are None, or if either bound is negative.
    """
    if max_presses is None and max_value is None:
        raise ValueError("At least one of max_presses or max_value must be set.")
    if max_presses is not None and max_presses < 0:
        raise ValueError(f"max_presses must be non-negative: {max_presses}")
    if max_value is not None and max_value < 0:
        raise ValueError(f"max_value must be non-negative: {max_value}")

    visited: bytearray | None = None
    seen: set[int] = {0}
    oct_limit: int | None = None
    if max_value is not None:
        visited = bytearray(max_value + 1)
        visited[0] = 1
        if buttons.has_oct:
            oct_limit = _max_octal_input(max_value)

    frontier = [0]
    total = 0
    presses = 0
    while frontier and (max_presses is None or presses < max_presses):
        total += sum(frontier)
        candidates = _expand_frontier(buttons, frontier, max_value, oct_limit)
        next_frontier: list[int] = []
        add = next_frontier.append
        if visited is not None:
            for nxt in candidates:
                if not visited[nxt]:
                    visited[nxt] = 1
                    add(nxt)
        else:
            for nxt in candidates:
                if nxt not in seen:
                    seen.add(nxt)
                    add(nxt)
        frontier = next_frontier
        presses += 1

    return total + sum(frontier)


def part_one(text: str) -> int:
    """Compute the sum of distinct values reachable in at most three presses.

    Args:
        text: Puzzle input containing the microwave buttons.

    Returns:
        Sum of all distinct integers reachable from 0 in up to 3 presses.
    """
    buttons = parse_buttons(text)
    return sum_reachable(buttons, max_presses=_PART_ONE_MAX_PRESSES)


def part_two(text: str) -> int:
    """Compute the sum of distinct values reachable on a four-digit display.

    Args:
        text: Puzzle input containing the microwave buttons.

    Returns:
        Sum of all distinct integers in 0..9999 reachable from 0 in any number
        of presses.
    """
    buttons = parse_buttons(text)
    return sum_reachable(buttons, max_value=_PART_TWO_MAX_VALUE)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
