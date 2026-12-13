"""Advent of Code 2026 Day 5: Rhythmic Factory."""

import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

type Step = Callable[[list[int]], list[int]]

PART_ONE_MAX_PRESSES = 3
MAX_DISPLAY_VALUE = 9999


@dataclass(frozen=True, slots=True)
class Microwave:
    """Deduplicated, non-trivial button operations of a fancy microwave.

    Attributes:
        appends: Pairs of (multiplier, addend) implementing [A] as
            value * multiplier + addend.
        multipliers: Factors (> 1) implementing [*A].
        divisors: Divisors (> 1) implementing [/A] and [bksp] (divisor 10).
        replacements: Non-identical (src, dst) pairs implementing [A->B].
        has_octal: Whether the microwave has an [oct] button.
    """

    appends: tuple[tuple[int, int], ...]
    multipliers: tuple[int, ...]
    divisors: tuple[int, ...]
    replacements: tuple[tuple[str, str], ...]
    has_octal: bool


def _is_ascii_digits(text: str) -> bool:
    """Return whether text is a non-empty string of ASCII digits."""
    return text.isascii() and text.isdigit()


def _unwrap_label(token: str) -> str:
    """Strip surrounding square brackets from a button token."""
    if not (token.startswith("[") and token.endswith("]")):
        raise ValueError(f"Invalid button token: {token!r}")
    return token[1:-1]


def _parse_unsigned(raw: str, token: str) -> int:
    """Parse an ASCII non-negative integer operand from a button token."""
    if not _is_ascii_digits(raw):
        raise ValueError(f"Unsupported button token: {token!r}")
    return int(raw)


def _parse_divisor(raw: str, token: str) -> int:
    """Parse a positive integer divisor from a division button token."""
    divisor = _parse_unsigned(raw, token)
    if divisor == 0:
        raise ValueError(f"Divisor must be positive: {token!r}")
    return divisor


def _parse_replacement(label: str, token: str) -> tuple[str, str]:
    """Parse a digit-replacement label 'A->B' into source and target texts."""
    src, dst = label.split("->", maxsplit=1)
    if not (_is_ascii_digits(src) and _is_ascii_digits(dst)):
        raise ValueError(f"Invalid replacement button: {token!r}")
    return src, dst


def parse_microwave(text: str) -> Microwave:
    """Parse microwave button tokens from puzzle input text.

    Normalise [bksp] to integer division by 10, deduplicate equivalent
    buttons, and omit no-op transitions ([*0], [*1], [/1], and [A->A]) that
    cannot reach any value outside 0 or the current display.

    Args:
        text: Raw puzzle input containing whitespace-separated button tokens.

    Returns:
        A Microwave grouping the deduplicated, non-trivial button operations.

    Raises:
        ValueError: If any token has invalid syntax or a zero divisor.
    """
    appends: list[tuple[int, int]] = []
    multipliers: list[int] = []
    divisors: list[int] = []
    replacements: list[tuple[str, str]] = []
    has_octal = False

    for token in text.split():
        label = _unwrap_label(token)
        if label == "oct":
            has_octal = True
        elif label == "bksp":
            # Removing the rightmost digit is equivalent to [/10].
            divisors.append(10)
        elif label.startswith("*"):
            factor = _parse_unsigned(label[1:], token)
            if factor > 1:
                multipliers.append(factor)
        elif label.startswith("/"):
            divisor = _parse_divisor(label[1:], token)
            if divisor > 1:
                divisors.append(divisor)
        elif "->" in label:
            src, dst = _parse_replacement(label, token)
            if src != dst:
                replacements.append((src, dst))
        else:
            addend = _parse_unsigned(label, token)
            appends.append((10 ** len(label), addend))

    return Microwave(
        appends=tuple(dict.fromkeys(appends)),
        multipliers=tuple(dict.fromkeys(multipliers)),
        divisors=tuple(dict.fromkeys(divisors)),
        replacements=tuple(dict.fromkeys(replacements)),
        has_octal=has_octal,
    )


def _max_octal_input(max_value: int) -> int:
    """Return the largest integer whose octal digits do not exceed max_value.

    Interpreting octal digits in base 10 is strictly increasing, so every
    non-negative integer above this threshold overflows max_value under [oct].
    """
    octal_digits: list[str] = []
    clamped = False
    for digit in str(max_value):
        if clamped or digit >= "8":
            octal_digits.append("7")
            clamped = True
        else:
            octal_digits.append(digit)
    return int("".join(octal_digits), 8)


def _make_append_step(multiplier: int, addend: int, limit: int | None) -> Step:
    """Build a batch step for an [A] append button."""
    if limit is None:
        return lambda values: [value * multiplier + addend for value in values]
    return lambda values: [
        value * multiplier + addend for value in values if value <= limit
    ]


def _make_multiply_step(factor: int, limit: int | None) -> Step:
    """Build a batch step for a [*A] multiply button."""
    if limit is None:
        return lambda values: [value * factor for value in values]
    return lambda values: [value * factor for value in values if value <= limit]


def _make_divisor_step(divisor: int) -> Step:
    """Build a batch step computing floor division by divisor."""
    return lambda values: [value // divisor for value in values]


def _make_octal_step(max_value: int | None) -> Step:
    """Build a batch step interpreting octal digits in base 10."""
    if max_value is None:
        return lambda values: [int(oct(value)[2:]) for value in values]
    limit = _max_octal_input(max_value)
    return lambda values: [int(oct(value)[2:]) for value in values if value <= limit]


def _make_replace_step(
    replacements: tuple[tuple[str, str], ...], max_value: int | None
) -> Step:
    """Build a batch step applying all [A->B] buttons with shared str()."""
    if max_value is None:

        def step_unbounded(values: list[int]) -> list[int]:
            texts = list(map(str, values))
            return [
                int(text.replace(src, dst))
                for src, dst in replacements
                for text in texts
                if src in text
            ]

        return step_unbounded

    cap = max_value

    def step_bounded(values: list[int]) -> list[int]:
        texts = list(map(str, values))
        return [
            nxt
            for src, dst in replacements
            for text in texts
            if src in text and (nxt := int(text.replace(src, dst))) <= cap
        ]

    return step_bounded


def _compile_steps(microwave: Microwave, max_value: int | None) -> list[Step]:
    """Compile microwave buttons into batch transition steps for BFS."""
    steps: list[Step] = []
    for multiplier, addend in microwave.appends:
        if max_value is None:
            steps.append(_make_append_step(multiplier, addend, None))
        elif addend <= max_value:
            limit = (max_value - addend) // multiplier
            steps.append(_make_append_step(multiplier, addend, limit))
    for factor in microwave.multipliers:
        limit = None if max_value is None else max_value // factor
        steps.append(_make_multiply_step(factor, limit))
    steps.extend(_make_divisor_step(divisor) for divisor in microwave.divisors)
    if microwave.has_octal:
        steps.append(_make_octal_step(max_value))
    if microwave.replacements:
        steps.append(_make_replace_step(microwave.replacements, max_value))
    return steps


def _bfs_unbounded(steps: list[Step], max_presses: int) -> int:
    """Run press-limited BFS with a hash set for uncapped display values."""
    visited: set[int] = {0}
    frontier = [0]
    for _ in range(max_presses):
        if not frontier:
            break
        next_frontier: list[int] = []
        for step in steps:
            for nxt in step(frontier):
                if nxt not in visited:
                    visited.add(nxt)
                    next_frontier.append(nxt)
        frontier = next_frontier
    return sum(visited)


def _bfs_bounded(steps: list[Step], max_value: int, max_presses: int | None) -> int:
    """Run BFS using a dense visited list over 0..max_value."""
    visited = [False] * (max_value + 1)
    visited[0] = True
    frontier = [0]
    total = 0
    presses = 0
    while frontier and (max_presses is None or presses < max_presses):
        next_frontier: list[int] = []
        append = next_frontier.append
        for step in steps:
            for nxt in step(frontier):
                if not visited[nxt]:
                    visited[nxt] = True
                    append(nxt)
        total += sum(next_frontier)
        frontier = next_frontier
        presses += 1
    return total


def sum_reachable(
    microwave: Microwave,
    *,
    max_presses: int | None = None,
    max_value: int | None = None,
) -> int:
    """Return the sum of distinct values reachable under the given limits.

    Uses level-by-level breadth-first search starting from 0. Because every
    button depends only on the current display value, revisiting an earlier
    value at greater depth cannot unlock new values.

    Args:
        microwave: Parsed microwave button operations.
        max_presses: Maximum number of button presses allowed, or None for no
            press limit.
        max_value: Maximum value the display can show, or None for no display
            limit.

    Returns:
        The sum of all distinct reachable values starting from 0.

    Raises:
        ValueError: If both limits are None or either limit is negative.
    """
    if max_presses is not None and max_presses < 0:
        raise ValueError(f"max_presses must be non-negative: {max_presses}")
    if max_value is not None and max_value < 0:
        raise ValueError(f"max_value must be non-negative: {max_value}")

    steps = _compile_steps(microwave, max_value)
    if max_value is None:
        if max_presses is None:
            raise ValueError("At least one of max_presses or max_value must be set.")
        return _bfs_unbounded(steps, max_presses)
    return _bfs_bounded(steps, max_value, max_presses)


def part_one(text: str) -> int:
    """Return the sum of distinct values reachable in at most three presses.

    Args:
        text: Raw puzzle input listing the microwave buttons.

    Returns:
        The sum of all distinct reachable values starting from 0.
    """
    return sum_reachable(parse_microwave(text), max_presses=PART_ONE_MAX_PRESSES)


def part_two(text: str) -> int:
    """Return the sum of distinct values reachable on a four-digit display.

    Args:
        text: Raw puzzle input listing the microwave buttons.

    Returns:
        The sum of all distinct reachable values up to 9999 starting from 0.
    """
    return sum_reachable(parse_microwave(text), max_value=MAX_DISPLAY_VALUE)


def main() -> None:
    """Run the Day 5 solution on the specified or default puzzle input."""
    input_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
