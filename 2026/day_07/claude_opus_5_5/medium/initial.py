"""Advent of Code 2026 Day 7: Lava Flows."""

import re
import sys
from fractions import Fraction

AT = re.compile(r"^(\w+) is at (-?\d+),(-?\d+)$")
REL = re.compile(r"^(\w+) is ([+-]\d+),([+-]\d+) from (\w+)$")
MID = re.compile(r"^(\w+) is between (\w+) and (\w+)$")


def _parse(text: str) -> dict[str, tuple]:
    """Map each location name to its defining rule."""
    rules: dict[str, tuple] = {}
    for line in text.strip().splitlines():
        line = line.strip()
        if m := AT.match(line):
            rules[m[1]] = ("at", Fraction(m[2]), Fraction(m[3]))
        elif m := REL.match(line):
            rules[m[1]] = ("rel", int(m[2]), int(m[3]), m[4])
        elif m := MID.match(line):
            rules[m[1]] = ("mid", m[2], m[3])
        else:
            raise ValueError(f"Unparsed line: {line!r}")
    return rules


def _resolve(rules: dict[str, tuple], target: str) -> tuple:
    """Resolve a location iteratively with memoisation."""
    known: dict[str, tuple] = {}
    stack = [target]
    while stack:
        name = stack[-1]
        if name in known:
            stack.pop()
            continue
        rule = rules[name]
        if rule[0] == "at":
            known[name] = (rule[1], rule[2])
        elif rule[0] == "rel":
            base = rule[3]
            if base not in known:
                stack.append(base)
                continue
            bx, by = known[base]
            known[name] = (bx + rule[1], by + rule[2])
        else:
            missing = [d for d in rule[1:] if d not in known]
            if missing:
                stack.extend(missing)
                continue
            (ax, ay), (cx, cy) = known[rule[1]], known[rule[2]]
            known[name] = ((ax + cx) / 2, (ay + cy) / 2)
        stack.pop()
    return known[target]


def _fmt(v: Fraction) -> str:
    return str(v.numerator) if v.denominator == 1 else str(v)


def part_one(text: str) -> int | str:
    x, y = _resolve(_parse(text), "SHOVEL")
    return f"{_fmt(x)},{_fmt(y)}"


def _equations(text: str) -> list[tuple[dict[str, Fraction], Fraction, Fraction]]:
    """Turn every line into a linear equation `sum(coef * pos) = (bx, by)`.

    Names may be defined by several lines, so each line is kept as its own
    constraint rather than collapsed into one rule per name.
    """
    eqs = []
    for line in text.strip().splitlines():
        line = line.strip()
        if m := AT.match(line):
            eqs.append(({m[1]: Fraction(1)}, Fraction(m[2]), Fraction(m[3])))
        elif m := REL.match(line):
            coef = {m[1]: Fraction(1)}
            coef[m[4]] = coef.get(m[4], Fraction(0)) - 1
            eqs.append((coef, Fraction(m[2]), Fraction(m[3])))
        elif m := MID.match(line):
            coef = {m[1]: Fraction(2)}
            for d in (m[2], m[3]):
                coef[d] = coef.get(d, Fraction(0)) - 1
            eqs.append((coef, Fraction(0), Fraction(0)))
        else:
            raise ValueError(f"Unparsed line: {line!r}")
    return eqs


def _solve(text: str, target: str) -> tuple[Fraction, Fraction]:
    """Solve the whole system exactly with sparse Gauss-Jordan elimination.

    Each pivot row is kept fully reduced against the other pivots, so a name
    is determined exactly when its pivot row has no other free names left.
    """
    pivots: dict[str, tuple[dict[str, Fraction], Fraction, Fraction]] = {}
    for coef, bx, by in _equations(text):
        coef = {n: c for n, c in coef.items() if c}
        for n in [n for n in coef if n in pivots]:
            f = coef.get(n, 0)
            if not f:
                continue
            pc, px, py = pivots[n]
            for pn, pv in pc.items():
                coef[pn] = coef.get(pn, Fraction(0)) - f * pv
            coef = {k: c for k, c in coef.items() if c}
            bx, by = bx - f * px, by - f * py
        if not coef:
            if bx or by:
                raise ValueError("Inconsistent instructions")
            continue
        var = min(coef)
        f = coef[var]
        coef = {k: c / f for k, c in coef.items()}
        bx, by = bx / f, by / f
        for pn, (pc, px, py) in pivots.items():
            if g := pc.get(var):
                nc = dict(pc)
                for k, c in coef.items():
                    nc[k] = nc.get(k, Fraction(0)) - g * c
                pivots[pn] = (
                    {k: c for k, c in nc.items() if c},
                    px - g * bx,
                    py - g * by,
                )
        pivots[var] = (coef, bx, by)
    row = pivots.get(target)
    if row is None or len(row[0]) != 1:
        raise ValueError(f"{target} is not uniquely determined")
    return row[1], row[2]


def part_two(text: str) -> int | str | None:
    x, y = _solve(text, "X")
    return f"{_fmt(x)},{_fmt(y)}"


if __name__ == "__main__":
    data = open(sys.argv[1] if len(sys.argv) > 1 else "input.txt").read()
    print(part_one(data))
    print(part_two(data))
