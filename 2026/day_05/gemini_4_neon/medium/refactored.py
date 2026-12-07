"""Advent of Code 2026 Day 5: Rhythmic Factory."""

from dataclasses import dataclass
from pathlib import Path

PART_ONE_MAX_PRESSES = 3
PART_TWO_MAX_VALUE = 9999


def _max_oct_input(max_value: int) -> int:
    """Return the largest integer whose octal digits do not exceed max_value.

    Interpreting a non-negative integer's base-8 representation as a base-10
    number is strictly increasing, so clamping the decimal digits of max_value
    from the first digit above 7 to 7s and parsing in base 8 yields the exact
    upper bound on valid inputs.

    Args:
        max_value: Inclusive upper bound on the resulting base-10 value.

    Returns:
        Largest integer v such that int(f"{v:o}") <= max_value.
    """
    octal_digits: list[str] = []
    clamped = False
    for ch in str(max_value):
        if clamped or ch > "7":
            octal_digits.append("7")
            clamped = True
        else:
            octal_digits.append(ch)
    return int("".join(octal_digits), 8)


@dataclass(frozen=True, slots=True)
class Microwave:
    """Parsed button configuration for a fancy microwave."""

    appends: tuple[tuple[int, int], ...]
    multipliers: tuple[int, ...]
    divisors: tuple[int, ...]
    replacements: tuple[tuple[str, str], ...]
    has_oct: bool

    @classmethod
    def from_text(cls, text: str) -> Microwave:
        """Parse whitespace-separated microwave button tokens into a Microwave.

        Args:
            text: Puzzle input containing bracketed button tokens such as
                '[9]', '[*9]', '[/2]', '[1->9]', '[oct]', and '[bksp]'.

        Returns:
            A deduplicated Microwave instance.

        Raises:
            ValueError: If any token is malformed or has an invalid operand.
        """
        appends: set[tuple[int, int]] = set()
        multipliers: set[int] = set()
        divisors: set[int] = set()
        replacements: set[tuple[str, str]] = set()
        has_oct = False

        for token in text.split():
            if not (token.startswith("[") and token.endswith("]")):
                raise ValueError(f"Invalid button token: {token!r}")

            label = token[1:-1]
            if label == "oct":
                has_oct = True
            elif label == "bksp":
                # Removing the rightmost digit is integer division by 10.
                divisors.add(10)
            elif label.startswith("*") and label[1:].isdigit():
                multipliers.add(int(label[1:]))
            elif label.startswith("/") and label[1:].isdigit():
                divisor = int(label[1:])
                if divisor == 0:
                    raise ValueError(f"Division by zero button: {token!r}")
                divisors.add(divisor)
            elif "->" in label:
                src, dst = label.split("->", maxsplit=1)
                if not (src.isdigit() and dst.isdigit()):
                    raise ValueError(f"Invalid replacement button: {token!r}")
                if src != dst:
                    replacements.add((src, dst))
            elif label.isdigit():
                appends.add((10 ** len(label), int(label)))
            else:
                raise ValueError(f"Unknown button label: {label!r}")

        return cls(
            appends=tuple(sorted(appends)),
            multipliers=tuple(sorted(multipliers)),
            divisors=tuple(sorted(divisors)),
            replacements=tuple(sorted(replacements)),
            has_oct=has_oct,
        )

    def _transitions(
        self,
        value: int,
        max_value: int | None,
        oct_limit: int | None,
    ) -> list[int]:
        """Compute all valid next display values from a single button press.

        Args:
            value: Current displayed value (guaranteed <= max_value if set).
            max_value: Optional inclusive upper bound on displayed values.
            oct_limit: Precomputed upper bound on value for [oct], or None.

        Returns:
            List of next display values within max_value.
        """
        results: list[int] = []
        for scale, addend in self.appends:
            nxt = value * scale + addend
            if max_value is None or nxt <= max_value:
                results.append(nxt)
        for factor in self.multipliers:
            nxt = value * factor
            if max_value is None or nxt <= max_value:
                results.append(nxt)
        for divisor in self.divisors:
            # Since divisor >= 1 and value >= 0, value // divisor <= value.
            results.append(value // divisor)
        if self.has_oct and (oct_limit is None or value <= oct_limit):
            results.append(int(f"{value:o}"))
        if self.replacements:
            digits = str(value)
            for src, dst in self.replacements:
                if src in digits:
                    nxt = int(digits.replace(src, dst))
                    if max_value is None or nxt <= max_value:
                        results.append(nxt)
        return results

    def reachable_values(
        self,
        *,
        max_presses: int | None = None,
        max_value: int | None = None,
    ) -> list[int]:
        """Find all distinct values reachable from 0 under optional limits.

        Uses breadth-first search over an index-sliced queue so each press
        depth is processed level by level without allocating per-level sets.
        When max_value is bounded, membership is tracked in a bytearray for
        O(1) array lookups.

        Args:
            max_presses: Maximum number of button presses allowed, or None for
                unlimited presses.
            max_value: Inclusive upper bound on displayed values, or None for
                no upper bound. Transitions exceeding max_value are ignored.

        Returns:
            List of all distinct reachable integer values.
        """
        visited = [0]
        if max_value is not None:
            mask = bytearray(max_value + 1)
            mask[0] = 1
            seen_mask: bytearray | None = mask
            seen_set: set[int] = set()
            oct_limit: int | None = _max_oct_input(max_value)
        else:
            seen_mask = None
            seen_set = {0}
            oct_limit = None

        start = 0
        presses = 0
        while start < len(visited) and (max_presses is None or presses < max_presses):
            end = len(visited)
            for idx in range(start, end):
                for nxt in self._transitions(visited[idx], max_value, oct_limit):
                    if seen_mask is not None:
                        if not seen_mask[nxt]:
                            seen_mask[nxt] = 1
                            visited.append(nxt)
                    elif nxt not in seen_set:
                        seen_set.add(nxt)
                        visited.append(nxt)
            start = end
            presses += 1
        return visited


def part_one(text: str) -> int:
    """Return the sum of all distinct numbers reachable in at most 3 presses.

    Args:
        text: Puzzle input containing the microwave buttons.

    Returns:
        Sum of all reachable distinct values.
    """
    microwave = Microwave.from_text(text)
    return sum(microwave.reachable_values(max_presses=PART_ONE_MAX_PRESSES))


def part_two(text: str) -> int:
    """Return the sum of all distinct 4-digit numbers reachable in any presses.

    Args:
        text: Puzzle input containing the microwave buttons.

    Returns:
        Sum of all reachable distinct values up to 9999.
    """
    microwave = Microwave.from_text(text)
    return sum(microwave.reachable_values(max_value=PART_TWO_MAX_VALUE))


def main() -> None:
    """Run Part 1 and Part 2 on the example and puzzle input."""
    example_input = "[9] [*9] [/2] [1->9] [oct] [bksp]"
    expected_values = {
        0,
        1,
        2,
        4,
        5,
        8,
        9,
        11,
        13,
        36,
        40,
        49,
        81,
        89,
        99,
        119,
        121,
        143,
        729,
        819,
        891,
        999,
    }
    actual_values = set(
        Microwave.from_text(example_input).reachable_values(
            max_presses=PART_ONE_MAX_PRESSES
        )
    )
    assert actual_values == expected_values, (
        f"Expected {sorted(expected_values)}, got {sorted(actual_values)}"
    )
    example_part_one = part_one(example_input)
    assert example_part_one == 4268, f"Expected 4268, got {example_part_one}"

    example_part_two = part_two(example_input)
    assert example_part_two == 35332647, f"Expected 35332647, got {example_part_two}"

    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
