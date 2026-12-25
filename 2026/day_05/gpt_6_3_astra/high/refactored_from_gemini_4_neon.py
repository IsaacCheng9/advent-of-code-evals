"""Solve Advent of Code 2026 Day 5: Rhythmic Factory."""

import re
from pathlib import Path

_DISPLAY_SIZE = 10_000


class _Buttons:
    """Group buttons by operation so each press uses pre-parsed operands."""

    def __init__(self, text: str) -> None:
        self.factors: list[int] = []
        self.divisors: list[int] = []
        self.suffixes: list[tuple[int, int]] = []
        self.replacements: list[tuple[str, str]] = []
        self.octal = False

        for label in re.findall(r"\[([^\]]+)\]", text):
            if label == "oct":
                self.octal = True
            elif label == "bksp":
                self.divisors.append(10)
            elif label.startswith("*"):
                self.factors.append(int(label[1:]))
            elif label.startswith("/"):
                self.divisors.append(int(label[1:]))
            elif "->" in label:
                source, target = label.split("->", 1)
                self.replacements.append((source, target))
            elif label.isdigit():
                # Preserve the width of suffixes such as [03].
                self.suffixes.append((10 ** len(label), int(label)))
            else:
                raise ValueError(f"Unknown button label: [{label}]")

    def successors(self, value: int) -> list[int]:
        """Return candidate displays after one press, skipping absent matches."""
        results = [value * factor for factor in self.factors]
        for divisor in self.divisors:
            results.append(value // divisor)
        for scale, suffix in self.suffixes:
            results.append(value * scale + suffix)
        if self.octal:
            results.append(int(f"{value:o}"))
        if self.replacements:
            digits = str(value)
            for source, target in self.replacements:
                if source in digits:
                    results.append(int(digits.replace(source, target)))
        return results


def part_one(text: str) -> int:
    """Sum the distinct displays reachable in at most three presses.

    Args:
        text: Bracketed microwave button labels.

    Returns:
        Sum of reachable values with no display size limit.
    """
    buttons = _Buttons(text)
    seen = {0}
    frontier = {0}
    for _ in range(3):
        frontier = {n for value in frontier for n in buttons.successors(value)} - seen
        seen.update(frontier)
    return sum(seen)


def part_two(text: str) -> int:
    """Sum the distinct displays reachable on a four-digit screen.

    Args:
        text: Bracketed microwave button labels.

    Returns:
        Sum of reachable values with no press limit.
    """
    buttons = _Buttons(text)
    seen = bytearray(_DISPLAY_SIZE)
    seen[0] = 1
    reachable = [0]
    # Append discoveries to the list being traversed to visit each value once.
    for value in reachable:
        for candidate in buttons.successors(value):
            if candidate < _DISPLAY_SIZE and not seen[candidate]:
                seen[candidate] = 1
                reachable.append(candidate)
    return sum(reachable)


if __name__ == "__main__":
    puzzle_input = Path(__file__).with_name("input.txt").read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
