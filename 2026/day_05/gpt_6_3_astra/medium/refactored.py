from collections.abc import Callable
from pathlib import Path

type Button = Callable[[int], int]


def _parse_button(label: str) -> Button:
    """Convert a bracketed label into an operation on the display."""
    button = label[1:-1]
    if button == "bksp":
        return lambda value: value // 10
    if button == "oct":
        return lambda value: int(format(value, "o"))
    if button.startswith("*"):
        factor = int(button[1:])
        return lambda value: value * factor
    if button.startswith("/"):
        divisor = int(button[1:])
        return lambda value: value // divisor
    if "->" in button:
        old, new = button.split("->")
        return lambda value: int(str(value).replace(old, new))

    scale = 10 ** len(button)
    suffix = int(button)
    return lambda value: value * scale + suffix


def part_one(text: str) -> int:
    """Sum distinct values reachable in at most three presses."""
    buttons = [_parse_button(label) for label in text.split()]
    reachable = {0}
    frontier = {0}
    for _ in range(3):
        frontier = {press(value) for value in frontier for press in buttons} - reachable
        reachable.update(frontier)
    return sum(reachable)


def part_two(text: str) -> int:
    """Sum all reachable values that fit on the four-digit display."""
    buttons = [_parse_button(label) for label in text.split()]
    reachable = {0}
    pending = [0]
    while pending:
        value = pending.pop()
        for press in buttons:
            result = press(value)
            if result < 10_000 and result not in reachable:
                reachable.add(result)
                pending.append(result)
    return sum(reachable)


if __name__ == "__main__":
    text = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(text))
    print(part_two(text))
