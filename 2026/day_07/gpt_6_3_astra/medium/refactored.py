from fractions import Fraction
from math import gcd
from pathlib import Path

type Row = dict[str, int]


def _parse(line: str) -> tuple[Row, int, int]:
    """Express one instruction as a linear equation for both axes.

    Args:
        line: A location instruction.

    Returns:
        The location coefficients and the two right-hand sides.

    Raises:
        ValueError: If the instruction is malformed.
    """
    match line.split():
        case [name, "is", "at", point]:
            x, y = map(int, point.split(","))
            return {name: 1}, x, y
        case [name, "is", offset, "from", origin]:
            x, y = map(int, offset.split(","))
            row = {name: 1}
            row[origin] = row.get(origin, 0) - 1
        case [name, "is", "between", left, "and", right]:
            x = y = 0
            row = {name: 2}
            for endpoint in (left, right):
                row[endpoint] = row.get(endpoint, 0) - 1
        case _:
            raise ValueError(line)

    return {key: value for key, value in row.items() if value}, x, y


def _locate(text: str, target: str) -> str:
    """Eliminate other locations until one equation determines the target.

    Args:
        text: Location instructions in any order.
        target: Name of the location to find.

    Returns:
        The exact coordinates as x,y.

    Raises:
        ValueError: If the target cannot be determined.
    """
    pivots: dict[str, tuple[Row, int, int]] = {}

    def order(name: str) -> tuple[bool, str]:
        # Keep the target last so unrelated unknowns can remain unsolved.
        return name == target, name

    for line in text.splitlines():
        if not line.strip():
            continue
        row, x, y = _parse(line)
        while row:
            name = min(row, key=order)
            if name == target:
                return f"{Fraction(x, row[name])},{Fraction(y, row[name])}"
            if name not in pivots:
                pivots[name] = row, x, y
                break

            # Cross-multiply to cancel this name without introducing fractions.
            pivot, px, py = pivots[name]
            common = gcd(row[name], pivot[name])
            scale = pivot[name] // common
            factor = row[name] // common
            if scale != 1:
                for key in row:
                    row[key] *= scale
            for key, value in pivot.items():
                row[key] = row.get(key, 0) - factor * value
                if not row[key]:
                    del row[key]
            x = scale * x - factor * px
            y = scale * y - factor * py

    raise ValueError(f"Cannot determine {target}")


def part_one(text: str) -> str:
    """Return the shovel coordinates as x,y.

    Args:
        text: Location instructions in any order.
    """
    return _locate(text, "SHOVEL")


def part_two(text: str) -> str:
    """Return the barrel coordinates as x,y.

    Args:
        text: Location instructions in any order.
    """
    return _locate(text, "X")


if __name__ == "__main__":
    instructions = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(instructions))
    print(part_two(instructions))
