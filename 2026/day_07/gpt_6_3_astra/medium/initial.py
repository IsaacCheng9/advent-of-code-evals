from fractions import Fraction
from pathlib import Path


def _locate(text: str, target: str) -> str:
    """Solve sparse linear equations for both coordinates at once.

    Args:
        text: Location instructions in any order.
        target: Location to resolve.

    Returns:
        The target coordinates as x,y.

    Raises:
        ValueError: If the instructions cannot determine the target.
    """
    pivots = {}
    for line in text.splitlines():
        if not line:
            continue
        match line.split():
            case [name, "is", "at", point]:
                row = {name: Fraction(1)}
                x, y = map(Fraction, point.split(","))
            case [name, "is", offset, "from", origin]:
                row = {name: Fraction(1)}
                row[origin] = row.get(origin, 0) - Fraction(1)
                x, y = map(Fraction, offset.split(","))
            case [name, "is", "between", left, "and", right]:
                row = {name: Fraction(2)}
                for endpoint in (left, right):
                    row[endpoint] = row.get(endpoint, 0) - Fraction(1)
                x = y = Fraction(0)
            case _:
                raise ValueError(line)

        # Eliminate the target last. A row with only the target left
        # determines its coordinates even if other names remain unknown.
        while row:
            name = min(row, key=lambda key: (key == target, key))
            factor = row.pop(name)
            if not factor:
                continue
            if name == target:
                return f"{x / factor},{y / factor}"
            if name not in pivots:
                pivots[name] = (
                    {key: value / factor for key, value in row.items()},
                    x / factor,
                    y / factor,
                )
                break
            terms, px, py = pivots[name]
            x -= factor * px
            y -= factor * py
            for key, value in terms.items():
                row[key] = row.get(key, 0) - factor * value
                if not row[key]:
                    del row[key]

    raise ValueError(f"Cannot determine {target}")


def part_one(text: str) -> int | str:
    """Return the shovel coordinates as x,y.

    Args:
        text: Location instructions in any order.
    """
    return _locate(text, "SHOVEL")


def part_two(text: str) -> int | str:
    """Return the barrel coordinates as x,y.

    Args:
        text: Location instructions in any order.
    """
    return _locate(text, "X")


if __name__ == "__main__":
    instructions = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(instructions))
    print(part_two(instructions))
