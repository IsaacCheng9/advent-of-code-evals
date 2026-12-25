"""Solve Advent of Code 2026 Day 5: Rhythmic Factory."""

import sys
from dataclasses import dataclass

PART_ONE_MAX_PRESSES = 3
PART_TWO_MAX_DIGITS = 4


def _parse_digits(raw: str, token: str) -> int:
    """Parse a non-empty ASCII decimal digit string into an integer."""
    if not (raw and raw.isascii() and raw.isdigit()):
        raise ValueError(f"Invalid numeric argument in button: {token!r}")
    return int(raw)


@dataclass(frozen=True, slots=True)
class _Buttons:
    """Store parsed microwave buttons grouped by operation kind."""

    appends: tuple[tuple[int, int], ...]
    multipliers: tuple[int, ...]
    divisors: tuple[int, ...]
    replacements: tuple[tuple[str, str], ...]
    has_oct: bool

    def expand_frontier(
        self,
        frontier: list[int],
        *,
        max_digits: int | None = None,
    ) -> list[int]:
        """Return candidate values reached in one press from the frontier.

        Skip transitions that exceed the screen digit limit or leave a value
        unchanged after string replacement.

        Args:
            frontier: Non-negative display values to expand, each within
                max_digits when set.
            max_digits: Optional screen width in decimal digits.

        Returns:
            All valid next display values (may contain duplicates).
        """
        limit = None if max_digits is None else 10**max_digits
        # An octal string has at most max_digits digits iff value < 8**d.
        oct_limit = None if max_digits is None else 8**max_digits
        candidates: list[int] = []
        extend = candidates.extend
        append = candidates.append

        for scale, addend in self.appends:
            if limit is None:
                extend([value * scale + addend for value in frontier])
            else:
                max_value = (limit - 1 - addend) // scale
                if max_value >= 0:
                    extend(
                        [
                            value * scale + addend
                            for value in frontier
                            if value <= max_value
                        ]
                    )

        for factor in self.multipliers:
            if limit is None:
                extend([value * factor for value in frontier])
            elif factor == 0:
                if frontier:
                    append(0)
            else:
                max_value = (limit - 1) // factor
                extend([value * factor for value in frontier if value <= max_value])

        # Floor division by a positive divisor never increases a non-negative
        # display value, so it cannot overflow the screen limit.
        for divisor in self.divisors:
            extend([value // divisor for value in frontier])

        if self.has_oct:
            if oct_limit is None:
                extend([int(f"{value:o}") for value in frontier])
            else:
                extend([int(f"{value:o}") for value in frontier if value < oct_limit])

        if self.replacements:
            for value in frontier:
                digits = str(value)
                for old, new in self.replacements:
                    if old in digits:
                        candidate = int(digits.replace(old, new))
                        if limit is None or candidate < limit:
                            append(candidate)

        return candidates


def _parse_buttons(text: str) -> _Buttons:
    """Parse bracketed microwave button tokens into structured operations."""
    appends: list[tuple[int, int]] = []
    multipliers: list[int] = []
    divisors: list[int] = []
    replacements: list[tuple[str, str]] = []
    has_oct = False

    for token in dict.fromkeys(text.split()):
        if not (token.startswith("[") and token.endswith("]")):
            raise ValueError(f"Expected bracketed button token: {token!r}")
        body = token[1:-1]

        if body == "bksp":
            # Backspace drops the rightmost digit, matching floor div by 10.
            divisors.append(10)
        elif body == "oct":
            has_oct = True
        elif body.startswith("*"):
            multipliers.append(_parse_digits(body[1:], token))
        elif body.startswith("/"):
            divisor = _parse_digits(body[1:], token)
            if divisor == 0:
                raise ValueError(f"Division by zero in button: {token!r}")
            divisors.append(divisor)
        elif "->" in body:
            old, new = body.split("->", maxsplit=1)
            _parse_digits(old, token)
            _parse_digits(new, token)
            if old != new:
                replacements.append((old, new))
        else:
            addend = _parse_digits(body, token)
            appends.append((10 ** len(body), addend))

    return _Buttons(
        appends=tuple(dict.fromkeys(appends)),
        multipliers=tuple(dict.fromkeys(multipliers)),
        divisors=tuple(dict.fromkeys(divisors)),
        replacements=tuple(dict.fromkeys(replacements)),
        has_oct=has_oct,
    )


def _reachable_sum(
    buttons: _Buttons,
    *,
    max_presses: int | None = None,
    max_digits: int | None = None,
) -> int:
    """Sum distinct display values reachable via breadth-first search.

    Args:
        buttons: Parsed microwave button operations.
        max_presses: Optional upper bound on button presses.
        max_digits: Optional screen width in decimal digits.

    Returns:
        Sum of all distinct reachable non-negative display values.

    Raises:
        ValueError: If neither bound is set or a bound is invalid.
    """
    if max_presses is None and max_digits is None:
        raise ValueError("Specify max_presses, max_digits, or both.")
    if max_presses is not None and max_presses < 0:
        raise ValueError(f"max_presses must be non-negative: {max_presses}")
    if max_digits is not None and max_digits <= 0:
        raise ValueError(f"max_digits must be positive: {max_digits}")

    reached = {0}
    frontier = [0]
    presses = 0
    while frontier and (max_presses is None or presses < max_presses):
        next_values = set(buttons.expand_frontier(frontier, max_digits=max_digits))
        next_values -= reached
        reached |= next_values
        frontier = list(next_values)
        presses += 1
    return sum(reached)


def part_one(text: str) -> int:
    """Sum all distinct displays reachable in at most three button presses.

    Args:
        text: Puzzle input containing whitespace-separated button labels.

    Returns:
        Sum of every distinct display value reachable in up to three presses.
    """
    return _reachable_sum(_parse_buttons(text), max_presses=PART_ONE_MAX_PRESSES)


def part_two(text: str) -> int:
    """Sum all distinct displays reachable on a four-digit microwave screen.

    Args:
        text: Puzzle input containing whitespace-separated button labels.

    Returns:
        Sum of every distinct display value reachable within four digits.
    """
    return _reachable_sum(_parse_buttons(text), max_digits=PART_TWO_MAX_DIGITS)


def main() -> None:
    """Read puzzle input from stdin and print both part answers."""
    text = sys.stdin.read()
    print(part_one(text))
    print(part_two(text))


if __name__ == "__main__":
    main()
