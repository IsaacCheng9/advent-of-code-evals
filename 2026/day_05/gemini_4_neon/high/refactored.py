"""Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
from dataclasses import dataclass
from pathlib import Path

_BUTTON_RE = re.compile(r"\[([^\]]+)\]")
_PART_ONE_MAX_PRESSES = 3
_PART_TWO_MAX_DIGITS = 4


@dataclass(frozen=True, slots=True)
class Buttons:
    """Deduplicated microwave button operations grouped by kind.

    Attributes:
        appends: Pairs of (scale, suffix) implementing value * scale + suffix.
        multipliers: Multiplication factors strictly greater than 1.
        divisors: Floor-division divisors strictly greater than 1, including 10
            for backspace.
        replacements: Pairs of (source, target) digit strings with
            source != target.
        has_oct: Whether the microwave has an octal conversion button.
    """

    appends: tuple[tuple[int, int], ...]
    multipliers: tuple[int, ...]
    divisors: tuple[int, ...]
    replacements: tuple[tuple[str, str], ...]
    has_oct: bool


def parse_buttons(text: str) -> Buttons:
    """Parse bracketed microwave button definitions into grouped operations.

    Deduplicates repeated buttons and drops no-op transitions (such as [*1],
    [/1], [*0], and [A->A]). Maps [bksp] to floor division by 10.

    Args:
        text: Raw puzzle input containing bracketed button labels.

    Returns:
        Structured Buttons instance describing all effective transitions.

    Raises:
        ValueError: If a button label is unrecognised or divides by zero.
    """
    appends: list[tuple[int, int]] = []
    multipliers: list[int] = []
    divisors: list[int] = []
    replacements: list[tuple[str, str]] = []
    has_oct = False

    for match in _BUTTON_RE.finditer(text):
        label = match.group(1)
        if label == "oct":
            has_oct = True
        elif label == "bksp":
            divisors.append(10)
        elif label.startswith("*") and label[1:].isdigit():
            factor = int(label[1:])
            # Skip *0 (maps to already-visited 0) and *1 (no-op).
            if factor > 1:
                multipliers.append(factor)
        elif label.startswith("/") and label[1:].isdigit():
            divisor = int(label[1:])
            if divisor == 0:
                raise ValueError("Division by zero button: [/0]")
            if divisor > 1:
                divisors.append(divisor)
        elif "->" in label:
            source, target = label.split("->", maxsplit=1)
            if not (source.isdigit() and target.isdigit()):
                raise ValueError(f"Unknown button label: [{label}]")
            if source != target:
                replacements.append((source, target))
        elif label.isdigit():
            appends.append((10 ** len(label), int(label)))
        else:
            raise ValueError(f"Unknown button label: [{label}]")

    return Buttons(
        appends=tuple(dict.fromkeys(appends)),
        multipliers=tuple(dict.fromkeys(multipliers)),
        divisors=tuple(dict.fromkeys(divisors)),
        replacements=tuple(dict.fromkeys(replacements)),
        has_oct=has_oct,
    )


def _expand_frontier(
    frontier: list[int],
    buttons: Buttons,
    max_digits: int | None = None,
) -> list[list[int]]:
    """Compute candidate next values for every button across a BFS frontier.

    Batching by button avoids per-transition closure overhead, converts each
    frontier value to a string at most once across all replacement buttons, and
    prunes values that would exceed max_digits before computing transitions.

    Args:
        frontier: Current BFS layer of reachable display values.
        buttons: Parsed microwave button operations.
        max_digits: Maximum displayable digit count, or None for unbounded.

    Returns:
        List of candidate value lists produced by each button.
    """
    max_value = None if max_digits is None else 10**max_digits - 1
    batches: list[list[int]] = []

    for scale, suffix in buttons.appends:
        if max_value is None:
            batches.append([value * scale + suffix for value in frontier])
        elif suffix <= max_value:
            limit = (max_value - suffix) // scale
            batches.append(
                [value * scale + suffix for value in frontier if value <= limit]
            )

    for factor in buttons.multipliers:
        if max_value is None:
            batches.append([value * factor for value in frontier])
        else:
            limit = max_value // factor
            batches.append([value * factor for value in frontier if value <= limit])

    for divisor in buttons.divisors:
        batches.append([value // divisor for value in frontier])

    if buttons.replacements:
        texts = list(map(str, frontier))
        for source, target in buttons.replacements:
            # Skip bounds check when replacement cannot grow digit count.
            if max_value is None or len(target) <= len(source):
                batches.append(
                    [
                        int(digits.replace(source, target))
                        for digits in texts
                        if source in digits
                    ]
                )
            else:
                batches.append(
                    [
                        nxt
                        for digits in texts
                        if source in digits
                        and (nxt := int(digits.replace(source, target))) <= max_value
                    ]
                )

    if buttons.has_oct:
        if max_digits is None:
            batches.append([int(f"{value:o}") for value in frontier if value >= 8])
        else:
            # Prune values whose octal form exceeds max_digits.
            oct_limit = 8**max_digits
            batches.append(
                [int(f"{value:o}") for value in frontier if 8 <= value < oct_limit]
            )

    return batches


def sum_reachable(
    buttons: Buttons,
    *,
    max_presses: int | None = None,
    max_digits: int | None = None,
) -> int:
    """Sum every distinct value reachable from 0 within press and digit bounds.

    Uses breadth-first search so each integer is expanded at most once at its
    shortest press distance. Uses a dense bytearray visited table when bounded
    by max_digits, and a set when unbounded.

    Args:
        buttons: Parsed microwave button operations.
        max_presses: Maximum number of button presses allowed, or None for
            unlimited presses.
        max_digits: Maximum displayable digit count, or None for unbounded.

    Returns:
        Sum of all distinct reachable integers from 0.
    """
    if max_digits is None:
        seen: set[int] = {0}
        frontier = [0]
        presses = 0
        while frontier and (max_presses is None or presses < max_presses):
            next_frontier: list[int] = []
            for batch in _expand_frontier(frontier, buttons):
                for nxt in batch:
                    if nxt not in seen:
                        seen.add(nxt)
                        next_frontier.append(nxt)
            frontier = next_frontier
            presses += 1
        return sum(seen)

    visited = bytearray(10**max_digits)
    visited[0] = 1
    frontier = [0]
    total = 0
    presses = 0
    while frontier and (max_presses is None or presses < max_presses):
        next_frontier = []
        append_next = next_frontier.append
        for batch in _expand_frontier(frontier, buttons, max_digits):
            for nxt in batch:
                if not visited[nxt]:
                    visited[nxt] = 1
                    total += nxt
                    append_next(nxt)
        frontier = next_frontier
        presses += 1
    return total


def part_one(text: str) -> int:
    """Compute the sum of distinct values reachable in at most three presses.

    Args:
        text: Puzzle input containing the microwave buttons.

    Returns:
        Sum of all distinct integers reachable from 0 in up to 3 presses.
    """
    return sum_reachable(parse_buttons(text), max_presses=_PART_ONE_MAX_PRESSES)


def part_two(text: str) -> int:
    """Compute the sum of distinct values reachable on a four-digit display.

    Args:
        text: Puzzle input containing the microwave buttons.

    Returns:
        Sum of all distinct integers in 0..9999 reachable from 0 in any number
        of presses.
    """
    return sum_reachable(parse_buttons(text), max_digits=_PART_TWO_MAX_DIGITS)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
