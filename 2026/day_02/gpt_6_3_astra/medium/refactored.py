from pathlib import Path

COLOURS = "roygbv"
CYCLE = len(COLOURS)
OFFSETS = {colour: index for index, colour in enumerate(COLOURS)}


def part_one(text: str) -> int:
    """Return the distance travelled in the given instruction order."""
    cycles = 0
    position = 0
    for colour in text.strip():
        target = OFFSETS[colour]
        # Cross red whenever the target is at or behind the current offset.
        if target <= position:
            cycles += 1
        position = target
    return cycles * CYCLE + position


def part_two(text: str) -> int:
    """Return the distance when each move takes the furthest available colour."""
    programme = text.strip()
    # Exhaust red, then visit the remaining colours in descending offset order.
    # Every move crosses red except the first move to a non-red colour.
    for offset, colour in enumerate(COLOURS[1:], start=1):
        if colour in programme:
            # Finish at the smallest non-red offset present.
            return (len(programme) - 1) * CYCLE + offset
    return len(programme) * CYCLE


if __name__ == "__main__":
    programme = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(programme))
    print(part_two(programme))
