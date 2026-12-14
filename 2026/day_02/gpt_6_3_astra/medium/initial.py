from pathlib import Path

COLOURS = "roygbv"


def part_one(text: str) -> int | str:
    """Return the distance travelled from red through the given programme."""
    distance = 0
    for colour in text.strip():
        target = COLOURS.index(colour)
        # Move a full cycle when already at the requested colour.
        distance += (target - distance) % len(COLOURS) or len(COLOURS)
    return distance


def part_two(text: str) -> int | str:
    """Return the distance after choosing the furthest waypoint at each step."""
    # Exhaust each colour for full cycles, then work backwards around the ring.
    order = COLOURS[0] + COLOURS[:0:-1]
    return part_one("".join(colour * text.count(colour) for colour in order))


if __name__ == "__main__":
    programme = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(programme))
    print(part_two(programme))
