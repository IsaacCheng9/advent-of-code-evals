from pathlib import Path


def _press(value: int, button: str) -> int:
    """Return the display after pressing one button without its brackets."""
    if button == "bksp":
        return value // 10
    if button == "oct":
        return int(format(value, "o"))
    if button.startswith("*"):
        return value * int(button[1:])
    if button.startswith("/"):
        return value // int(button[1:])
    if "->" in button:
        old, new = button.split("->")
        return int(str(value).replace(old, new))
    return int(str(value) + button)


def part_one(text: str) -> int | str:
    """Sum distinct values reachable in at most three presses."""
    buttons = [token[1:-1] for token in text.split()]
    reachable = {0}
    for _ in range(3):
        reachable |= {
            _press(value, button) for value in reachable for button in buttons
        }
    return sum(reachable)


def part_two(text: str) -> int | str:
    """Sum all reachable values that fit on the four-digit display."""
    buttons = [token[1:-1] for token in text.split()]
    reachable = {0}
    pending = [0]
    while pending:
        value = pending.pop()
        for button in buttons:
            result = _press(value, button)
            if result < 10_000 and result not in reachable:
                reachable.add(result)
                pending.append(result)
    return sum(reachable)


if __name__ == "__main__":
    text = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(text))
    print(part_two(text))
