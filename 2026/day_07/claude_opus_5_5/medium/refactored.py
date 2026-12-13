"""Advent of Code 2026 Day 7: Lava Flows."""

import re
import sys
from fractions import Fraction

type Row = dict[str, Fraction]

# Location names are capital letters, so these keys cannot collide with them.
RHS_X, RHS_Y = "#x", "#y"

AT = re.compile(r"(\w+) is at (-?\d+),(-?\d+)")
OFFSET = re.compile(r"(\w+) is ([+-]\d+),([+-]\d+) from (\w+)")
BETWEEN = re.compile(r"(\w+) is between (\w+) and (\w+)")


def _equation(line: str) -> Row:
    """Turn one instruction into a linear equation over location positions.

    The row maps each name to its coefficient and the RHS keys to the
    constant on the right-hand side, so `Y is dx,dy from X` becomes
    `Y - X = (dx, dy)` and `Z is between X and Y` becomes `2Z - X - Y = 0`.
    """
    row: Row = {}

    def add(key: str, value: Fraction | int) -> None:
        row[key] = row.get(key, Fraction(0)) + value

    if m := AT.fullmatch(line):
        add(m[1], 1)
        add(RHS_X, int(m[2]))
        add(RHS_Y, int(m[3]))
    elif m := OFFSET.fullmatch(line):
        add(m[1], 1)
        add(m[4], -1)
        add(RHS_X, int(m[2]))
        add(RHS_Y, int(m[3]))
    elif m := BETWEEN.fullmatch(line):
        add(m[1], 2)
        add(m[2], -1)
        add(m[3], -1)
    else:
        raise ValueError(f"Unparsed line: {line!r}")
    return {k: v for k, v in row.items() if v}


def _subtract(row: Row, pivot: Row, factor: Fraction) -> Row:
    """Return `row - factor * pivot`, dropping zero coefficients."""
    out = dict(row)
    for key, value in pivot.items():
        out[key] = out.get(key, Fraction(0)) - factor * value
    return {k: v for k, v in out.items() if v}


def _locate(text: str, target: str) -> str:
    """Solve every instruction at once and return the target's coordinates.

    Names may be defined by several (consistent) lines, so the instructions
    form a general linear system. Solve it with online Gauss-Jordan
    elimination: each pivot row is kept free of every other pivot variable,
    so a name is determined once its pivot row has no free names left.

    Raises:
        ValueError: If the instructions are inconsistent or the target is
            not uniquely determined.
    """
    pivots: dict[str, Row] = {}
    for line in text.strip().splitlines():
        row = _equation(line.strip())
        for name in [k for k in row if k in pivots]:
            row = _subtract(row, pivots[name], row[name])
        names = [k for k in row if k not in (RHS_X, RHS_Y)]
        if not names:
            if row:
                raise ValueError("Inconsistent instructions")
            continue
        var = names[0]
        scale = row[var]
        row = {k: v / scale for k, v in row.items()}
        for name, pivot in pivots.items():
            if var in pivot:
                pivots[name] = _subtract(pivot, row, pivot[var])
        pivots[var] = row

    row = pivots.get(target, {})
    if row.keys() - {RHS_X, RHS_Y} != {target}:
        raise ValueError(f"{target} is not uniquely determined")
    return ",".join(str(row.get(k, 0)) for k in (RHS_X, RHS_Y))


def part_one(text: str) -> str:
    return _locate(text, "SHOVEL")


def part_two(text: str) -> str:
    return _locate(text, "X")


if __name__ == "__main__":
    with open(sys.argv[1] if len(sys.argv) > 1 else "input.txt") as f:
        data = f.read()
    print(part_one(data))
    print(part_two(data))
