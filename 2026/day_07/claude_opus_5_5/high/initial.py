"""Advent of Code 2026 Day 7: Lava Flows."""

import re
import sys
from fractions import Fraction
from pathlib import Path

AT_RE = re.compile(r"^(\w+) is at (-?\d+),(-?\d+)$")
OFFSET_RE = re.compile(r"^(\w+) is ([+-]\d+),([+-]\d+) from (\w+)$")
BETWEEN_RE = re.compile(r"^(\w+) is between (\w+) and (\w+)$")


def parse(text: str) -> list[tuple]:
    """Parse instructions into constraint tuples."""
    rules = []
    for line in text.strip().splitlines():
        line = line.strip()
        if m := AT_RE.match(line):
            rules.append(("at", m[1], (Fraction(m[2]), Fraction(m[3]))))
        elif m := OFFSET_RE.match(line):
            rules.append(("off", m[1], (Fraction(m[2]), Fraction(m[3])), m[4]))
        elif m := BETWEEN_RE.match(line):
            rules.append(("mid", m[1], m[2], m[3]))
        elif line:
            raise ValueError(f"Unparsed line: {line!r}")
    return rules


def solve(text: str) -> dict[str, tuple[Fraction, Fraction]]:
    """Propagate every constraint in all directions until a fixpoint.

    Each offset rule Y = X + d can solve either side; each midpoint rule
    2Z = X + Y can solve any one unknown from the other two.
    """
    rules = parse(text)
    pos: dict[str, tuple[Fraction, Fraction]] = {}

    def setp(name: str, p: tuple[Fraction, Fraction]) -> bool:
        if name in pos:
            if pos[name] != p:
                raise ValueError(f"Conflict for {name}: {pos[name]} vs {p}")
            return False
        pos[name] = p
        return True

    changed = True
    while changed:
        changed = False
        for r in rules:
            if r[0] == "at":
                changed |= setp(r[1], r[2])
            elif r[0] == "off":
                _, y, (dx, dy), x = r
                if x in pos:
                    changed |= setp(y, (pos[x][0] + dx, pos[x][1] + dy))
                elif y in pos:
                    changed |= setp(x, (pos[y][0] - dx, pos[y][1] - dy))
            else:
                _, z, x, y = r
                if x in pos and y in pos:
                    changed |= setp(
                        z,
                        (
                            (pos[x][0] + pos[y][0]) / 2,
                            (pos[x][1] + pos[y][1]) / 2,
                        ),
                    )
                elif z in pos and x in pos:
                    changed |= setp(
                        y,
                        (2 * pos[z][0] - pos[x][0], 2 * pos[z][1] - pos[x][1]),
                    )
                elif z in pos and y in pos:
                    changed |= setp(
                        x,
                        (2 * pos[z][0] - pos[y][0], 2 * pos[z][1] - pos[y][1]),
                    )
    return pos


def fmt(p: tuple[Fraction, Fraction]) -> str:
    """Format a coordinate pair as 'x,y'."""
    return ",".join(str(v.numerator) if v.denominator == 1 else str(v) for v in p)


def part_one(text: str) -> int | str:
    """Return the SHOVEL coordinates."""
    return fmt(solve(text)["SHOVEL"])


def linear_solve(text: str) -> dict[str, tuple[Fraction, Fraction]]:
    """Solve all constraints as a linear system, one axis at a time.

    Plain propagation stalls on cyclic constraints (e.g. midpoint chains that
    loop back), so run sparse Gauss-Jordan elimination instead. Each pivot
    row expresses one variable in terms of free variables; a variable is
    determined once its row has no remaining free terms.
    """
    rules = parse(text)
    axes = []
    for axis in (0, 1):
        pivots: dict[str, tuple[dict[str, Fraction], Fraction]] = {}
        for r in rules:
            if r[0] == "at":
                row, rhs = {r[1]: Fraction(1)}, r[2][axis]
            elif r[0] == "off":
                row, rhs = {r[1]: Fraction(1)}, r[2][axis]
                row[r[3]] = row.get(r[3], Fraction(0)) - 1
            else:
                row, rhs = {r[1]: Fraction(2)}, Fraction(0)
                for v in (r[2], r[3]):
                    row[v] = row.get(v, Fraction(0)) - 1
            # Substitute existing pivots so the row only has free variables.
            for v in [v for v in row if v in pivots]:
                c = row.pop(v)
                prow, prhs = pivots[v]
                for k, val in prow.items():
                    row[k] = row.get(k, Fraction(0)) - c * val
                rhs -= c * prhs
            row = {k: v for k, v in row.items() if v}
            if not row:
                if rhs:
                    raise ValueError(f"Inconsistent rule: {r}")
                continue
            p, c = next(iter(row.items()))
            del row[p]
            row = {k: v / c for k, v in row.items()}
            rhs /= c
            # Eliminate the new pivot variable from every earlier pivot row.
            for q, (qrow, qrhs) in pivots.items():
                if p in qrow:
                    f = qrow.pop(p)
                    for k, val in row.items():
                        qrow[k] = qrow.get(k, Fraction(0)) - f * val
                        if not qrow[k]:
                            del qrow[k]
                    pivots[q] = (qrow, qrhs - f * rhs)
            pivots[p] = (row, rhs)
        axes.append({v: rhs for v, (row, rhs) in pivots.items() if not row})
    return {v: (axes[0][v], axes[1][v]) for v in axes[0].keys() & axes[1].keys()}


def part_two(text: str) -> int | str:
    """Return the coordinates of location X."""
    return fmt(linear_solve(text)["X"])


if __name__ == "__main__":
    data = Path(sys.argv[1] if len(sys.argv) > 1 else "input.txt").read_text()
    print(part_one(data))
    print(part_two(data))
