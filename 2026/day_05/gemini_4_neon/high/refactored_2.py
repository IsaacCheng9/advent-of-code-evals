"""Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
from dataclasses import dataclass
from pathlib import Path

_BUTTON_RE = re.compile(r"\[([^\]]+)\]")
_PART_ONE_MAX_PRESSES = 3
_PART_TWO_MAX_VALUE = 9999


@dataclass(frozen=True, slots=True)
class ButtonSet:
    """Deduplicated microwave button operations grouped by transition kind."""

    appends: tuple[tuple[int, int], ...]
    multipliers: tuple[int, ...]
    divisors: tuple[int, ...]
    replacements: tuple[tuple[str, str], ...]
    has_octal: bool


def _parse_operand(raw: str, label: str) -> int:
    """Parse a non-empty ASCII digit operand or raise ValueError."""
    if not (raw and raw.isascii() and raw.isdigit()):
        raise ValueError(f"Unknown button label: [{label}]")
    return int(raw)


def parse_buttons(text: str) -> ButtonSet:
    """Parse bracketed microwave button labels into grouped operations.

    Drops no-op buttons (multiplying by 0 or 1, dividing by 1, identity
    replacements), folds backspace into integer division by 10, and removes
    duplicate operations while preserving first-seen order.

    Args:
        text: Raw puzzle input containing bracketed button labels.

    Returns:
        Grouped, deduplicated button operations.

    Raises:
        ValueError: If a button label is unrecognised, uses non-digit
            operands, or divides by zero.
    """
    appends: list[tuple[int, int]] = []
    multipliers: list[int] = []
    divisors: list[int] = []
    replacements: list[tuple[str, str]] = []
    has_octal = False

    for match in _BUTTON_RE.finditer(text):
        label = match.group(1)
        if label == "oct":
            has_octal = True
        elif label == "bksp":
            # Backspace drops the last digit, matching floor division by 10.
            divisors.append(10)
        elif label.startswith("*"):
            multipliers.append(_parse_operand(label[1:], label))
        elif label.startswith("/"):
            divisor = _parse_operand(label[1:], label)
            if divisor == 0:
                raise ValueError(f"Division by zero in button: [{label}]")
            divisors.append(divisor)
        elif "->" in label:
            source, target = label.split("->", maxsplit=1)
            _parse_operand(source, label)
            _parse_operand(target, label)
            replacements.append((source, target))
        else:
            appends.append((10 ** len(label), _parse_operand(label, label)))

    return ButtonSet(
        appends=tuple(dict.fromkeys(appends)),
        multipliers=tuple(dict.fromkeys(f for f in multipliers if f > 1)),
        divisors=tuple(dict.fromkeys(d for d in divisors if d > 1)),
        replacements=tuple(dict.fromkeys((s, t) for s, t in replacements if s != t)),
        has_octal=has_octal,
    )


def _max_octal_input(max_value: int) -> int:
    """Compute the largest integer whose octal digits fit within max_value.

    Because interpreting base-8 digits in base 10 is strictly increasing,
    clamping from the first digit above 7 downward to 7 yields the exact
    largest valid octal digit string not exceeding max_value.

    Args:
        max_value: Inclusive upper bound on the displayed integer.

    Returns:
        Largest non-negative integer v such that int(f"{v:o}") <= max_value.
    """
    digits = str(max_value)
    for index, ch in enumerate(digits):
        if ch > "7":
            digits = digits[:index] + "7" * (len(digits) - index)
            break
    return int(digits, 8)


def _expand_frontier(
    frontier: list[int],
    buttons: ButtonSet,
    max_value: int | None = None,
    octal_limit: int | None = None,
) -> list[int]:
    """Generate all values produced in one button press from frontier.

    Applies each button kind across the whole frontier to avoid per-value
    closure dispatch and shares string conversions across replacement buttons.

    Args:
        frontier: Non-empty breadth-first search layer of display values.
        buttons: Grouped button operations to apply.
        max_value: Inclusive display upper bound, or None when unbounded.
        octal_limit: Precomputed upper bound on inputs whose octal display
            fits within max_value, or None when unbounded.

    Returns:
        Candidate next display values (may contain duplicates; replacement
        candidates still require an upper-bound check when max_value is set).
    """
    candidates: list[int] = []
    max_input = max(frontier)

    for scale, suffix in buttons.appends:
        limit = max_input if max_value is None else (max_value - suffix) // scale
        candidates.extend(
            [value * scale + suffix for value in frontier if value <= limit]
        )

    for factor in buttons.multipliers:
        limit = max_input if max_value is None else max_value // factor
        candidates.extend([value * factor for value in frontier if 0 < value <= limit])

    for divisor in buttons.divisors:
        candidates.extend([value // divisor for value in frontier if value])

    if buttons.has_octal:
        limit = max_input if octal_limit is None else octal_limit
        candidates.extend(
            [int(f"{value:o}") for value in frontier if 0 < value <= limit]
        )

    if buttons.replacements:
        str_frontier = list(map(str, frontier))
        for source, target in buttons.replacements:
            candidates.extend(
                [
                    int(digits.replace(source, target))
                    for digits in str_frontier
                    if source in digits
                ]
            )

    return candidates


def sum_reachable(
    buttons: ButtonSet,
    *,
    max_presses: int | None = None,
    max_value: int | None = None,
) -> int:
    """Sum every distinct value reachable from 0 under press and display bounds.

    Uses breadth-first expansion so each value is expanded at most once at its
    shortest press distance. When max_value is set, tracks visited states in a
    dense bytearray instead of a hash set.

    Args:
        buttons: Grouped microwave button operations.
        max_presses: Maximum number of button presses allowed, or None for
            unlimited presses.
        max_value: Maximum displayable integer value, or None for unbounded.

    Returns:
        Sum of all distinct reachable integers starting from 0.
    """
    frontier = [0]
    total = 0
    presses = 0

    if max_value is None:
        seen_values: set[int] = {0}
        while frontier and (max_presses is None or presses < max_presses):
            next_frontier: list[int] = []
            for nxt in _expand_frontier(frontier, buttons):
                if nxt not in seen_values:
                    seen_values.add(nxt)
                    next_frontier.append(nxt)
            total += sum(next_frontier)
            frontier = next_frontier
            presses += 1
        return total

    seen = bytearray(max_value + 1)
    seen[0] = 1
    octal_limit = _max_octal_input(max_value)
    while frontier and (max_presses is None or presses < max_presses):
        next_frontier = []
        add = next_frontier.append
        for nxt in _expand_frontier(frontier, buttons, max_value, octal_limit):
            if nxt <= max_value and not seen[nxt]:
                seen[nxt] = 1
                add(nxt)
        total += sum(next_frontier)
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
