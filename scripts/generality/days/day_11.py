"""Generality audit spec for AoC 2026 Day 11: Sprawling Warehouse."""

from __future__ import annotations

import random
import re
from dataclasses import dataclass
from typing import Literal

from scripts.generality.spec import (
    DayAuditSpec,
    Part,
    TestCase,
    Tier,
    normalize_answer,
)

# Item number of the official North Pole hard copy of pi from problem.txt.
TARGET_ITEM = 2026

# Worked example verbatim from 2026/day_11/problem.txt (P1: 3545, P2: 40).
WORKED_EXAMPLE = (
    "acc = acc + 48 if acc < 460\n"
    "acc = 1538 - acc\n"
    "acc = 2109 - acc if acc > 1055\n"
    "acc = acc + 513\n"
    "acc = acc + -8 if acc > 1554\n"
    "acc = 3937 - acc\n"
    "acc = 4773 - acc if acc > 2385\n"
    "acc = acc + 1 if acc > 2380\n"
    "acc = 4765 - acc if acc < 2382\n"
    "acc = acc + -1 if acc < 2384\n"
    "acc = 4769 - acc if acc < 2385\n"
    "acc = acc + -359\n"
)

_OpKind = Literal["add", "sub"]
_CmpKind = Literal["<", ">"]

_INSTRUCTION_RE = re.compile(
    r"^acc = (?:acc \+ (-?[0-9]+)|(-?[0-9]+) - acc)"
    r"(?: if acc ([<>]) (-?[0-9]+))?$"
)


@dataclass(frozen=True, slots=True)
class Instruction:
    """Parsed representation of one warehouse logistics instruction."""

    kind: _OpKind
    value: int
    cmp_op: _CmpKind | None = None
    threshold: int | None = None


def parse_program(text: str) -> tuple[Instruction, ...]:
    """Parse warehouse logistics assembly instructions from puzzle input.

    Args:
        text: Raw puzzle input containing one instruction per non-empty line.

    Returns:
        Tuple of parsed Instruction records in top-to-bottom execution order.

    Raises:
        ValueError: If text contains no instructions or any malformed line.
    """
    instructions: list[Instruction] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match = _INSTRUCTION_RE.fullmatch(line)
        if match is None:
            raise ValueError(f"Malformed Day 11 instruction: {line!r}")

        add_raw, sub_raw, cmp_raw, thresh_raw = match.groups()
        if add_raw is not None:
            kind: _OpKind = "add"
            value = int(add_raw)
        else:
            kind = "sub"
            value = int(sub_raw)

        cmp_op: _CmpKind | None = None
        threshold: int | None = None
        if cmp_raw is not None:
            cmp_op = "<" if cmp_raw == "<" else ">"
            threshold = int(thresh_raw)

        instructions.append(
            Instruction(
                kind=kind,
                value=value,
                cmp_op=cmp_op,
                threshold=threshold,
            )
        )

    if not instructions:
        raise ValueError("Day 11 program must contain at least one instruction")
    return tuple(instructions)


def execute_program(instructions: tuple[Instruction, ...], start: int) -> int:
    """Execute a parsed Day 11 program forward from an initial accumulator.

    Args:
        instructions: Sequence of instructions to execute top-to-bottom.
        start: Initial integer value of acc.

    Returns:
        Final accumulator value after running all instructions.
    """
    acc = start
    for instr in instructions:
        if instr.cmp_op == "<":
            assert instr.threshold is not None
            if not (acc < instr.threshold):
                continue
        elif instr.cmp_op == ">":
            assert instr.threshold is not None
            if not (acc > instr.threshold):
                continue

        if instr.kind == "add":
            acc += instr.value
        else:
            acc = instr.value - acc
    return acc


def _join_adjacent(
    left: list[tuple[int, int]],
    right: list[tuple[int, int]],
) -> list[tuple[int, int]]:
    """Concatenate two sorted disjoint interval lists separated by a cut.

    Assumes every interval in left lies strictly below every interval in right,
    so only the seam between left[-1] and right[0] can be adjacent.

    Args:
        left: Sorted disjoint non-adjacent intervals below the threshold cut.
        right: Sorted disjoint non-adjacent intervals above the threshold cut.

    Returns:
        Combined sorted disjoint non-adjacent list of inclusive intervals.
    """
    if not left:
        return right
    if not right:
        return left
    if left[-1][1] + 1 == right[0][0]:
        left[-1] = (left[-1][0], right[0][1])
        left.extend(right[1:])
        return left
    left.extend(right)
    return left


def _invert_instruction(
    intervals: list[tuple[int, int]],
    instr: Instruction,
) -> list[tuple[int, int]]:
    """Compute the exact preimage of sorted disjoint intervals under one step.

    Because each forward instruction is a single-valued function on integers,
    preimages of disjoint target intervals are strictly disjoint. Under a
    conditional guard, the guard-true and guard-false preimages lie on
    opposite sides of the threshold cut, preserving sorted order in O(k) time
    without sorting and requiring at most one seam merge.

    Args:
        intervals: Sorted disjoint non-adjacent inclusive target intervals.
        instr: Instruction to invert backwards.

    Returns:
        Sorted disjoint non-adjacent inclusive preimage intervals.
    """
    if not intervals:
        return []

    val = instr.value
    if instr.cmp_op is None:
        if instr.kind == "add":
            return [(lo - val, hi - val) for lo, hi in intervals]
        return [(val - hi, val - lo) for lo, hi in reversed(intervals)]

    assert instr.threshold is not None
    thresh = instr.threshold

    if instr.cmp_op == "<":
        # Guard-true requires x <= thresh - 1; guard-false requires x >= thresh.
        hi_cap = thresh - 1
        left: list[tuple[int, int]] = []
        if instr.kind == "add":
            for lo, hi in intervals:
                a = lo - val
                if a > hi_cap:
                    break
                b = hi - val
                left.append((a, min(hi_cap, b)))
        else:
            for lo, hi in reversed(intervals):
                a = val - hi
                if a > hi_cap:
                    break
                b = val - lo
                left.append((a, min(hi_cap, b)))

        right: list[tuple[int, int]] = []
        for lo, hi in intervals:
            if hi < thresh:
                continue
            right.append((max(thresh, lo), hi))
        return _join_adjacent(left, right)

    # Guard-false requires x <= thresh; guard-true requires x >= thresh + 1.
    lo_cap = thresh + 1
    left = []
    for lo, hi in intervals:
        if lo > thresh:
            break
        left.append((lo, min(thresh, hi)))

    right = []
    if instr.kind == "add":
        for lo, hi in intervals:
            b = hi - val
            if b < lo_cap:
                continue
            a = lo - val
            right.append((max(lo_cap, a), b))
    else:
        for lo, hi in reversed(intervals):
            b = val - lo
            if b < lo_cap:
                continue
            a = val - hi
            right.append((max(lo_cap, a), b))
    return _join_adjacent(left, right)


def preimage_intervals(
    text: str,
    target: int = TARGET_ITEM,
) -> list[tuple[int, int]]:
    """Compute exact sorted disjoint intervals of integers mapping to target.

    Args:
        text: Raw puzzle input containing warehouse logistics instructions.
        target: Final accumulator value to invert from (defaults to 2026).

    Returns:
        Sorted disjoint non-adjacent inclusive intervals covering every
        integer x in Z whose forward execution produces target.

    Raises:
        ValueError: If text contains no instructions or any malformed line.
    """
    instructions = parse_program(text)
    intervals: list[tuple[int, int]] = [(target, target)]
    for instr in reversed(instructions):
        intervals = _invert_instruction(intervals, instr)
        if not intervals:
            return []
    return intervals


def oracle_part_one(text: str) -> int:
    """Run the logistics software forward starting from acc = 2026.

    Args:
        text: Raw puzzle input containing warehouse logistics instructions.

    Returns:
        Final accumulator value after executing all instructions top-to-bottom.

    Raises:
        ValueError: If text contains no instructions or any malformed line.
    """
    return execute_program(parse_program(text), TARGET_ITEM)


def oracle_part_two(text: str) -> int:
    """Count all integer location IDs in Z that produce item number 2026.

    Propagates exact disjoint inclusive intervals backwards from {2026}.

    Args:
        text: Raw puzzle input containing warehouse logistics instructions.

    Returns:
        Exact count of integer inputs x in Z whose final acc equals 2026.

    Raises:
        ValueError: If text contains no instructions or any malformed line.
    """
    intervals = preimage_intervals(text, target=TARGET_ITEM)
    return sum(hi - lo + 1 for lo, hi in intervals)


def _format_instruction(instr: Instruction) -> str:
    """Format one Instruction into canonical Day 11 assembly syntax."""
    if instr.kind == "add":
        body = f"acc = acc + {instr.value}"
    else:
        body = f"acc = {instr.value} - acc"
    if instr.cmp_op is not None:
        assert instr.threshold is not None
        return f"{body} if acc {instr.cmp_op} {instr.threshold}"
    return body


def _format_program(instructions: list[Instruction]) -> str:
    """Format a list of Instruction objects into newline-terminated text."""
    return "\n".join(_format_instruction(instr) for instr in instructions) + "\n"


def _build_standard_seeded(seed: int, *, num_steps: int = 120) -> str:
    """Generate a deterministic input.txt-shaped program via backward growth.

    Walks backwards from {2026}, mixing unconditional shifts/reflections with
    conditional folds and gapped shifts anchored near the active interval
    bounds so the generated program mirrors input.txt's instruction mix,
    multi-scale constants, and non-trivial preimage structure.

    Args:
        seed: Seed for random.Random.
        num_steps: Total number of instructions to emit.

    Returns:
        Newline-terminated assembly program string.
    """
    rng = random.Random(seed)
    intervals: list[tuple[int, int]] = [(TARGET_ITEM, TARGET_ITEM)]
    rev_ops: list[Instruction] = []
    max_width = 10**13

    for step in range(num_steps):
        lo_min = intervals[0][0]
        hi_max = intervals[-1][1]
        span = hi_max - lo_min + 1
        allow_growth = span < max_width
        allow_fragment = step >= 35 and len(intervals) < 300
        roll = rng.random()

        if roll < 0.24:
            # Unconditional addition scaled to the current coordinate range.
            scale = max(50, min(span, 10**11))
            delta = rng.randint(-scale, scale)
            if delta == 0:
                delta = rng.choice((-17, 17))
            instr = Instruction(kind="add", value=delta)
        elif roll < 0.48:
            # Unconditional reflection around a nearby pivot.
            pivot_offset = rng.randint(-max(50, span // 2), max(50, span // 2))
            instr = Instruction(kind="sub", value=lo_min + hi_max + pivot_offset)
        elif allow_growth and roll < 0.76:
            # Conditional reflection near an active interval boundary.
            cmp_op: _CmpKind = rng.choice(("<", ">"))
            if allow_fragment and rng.random() < 0.30:
                gap = rng.randint(1, max(1, min(7, span // 4 + 1)))
            else:
                gap = 0
            if cmp_op == "<":
                thresh = lo_min
                val = 2 * thresh - 1 - gap
            else:
                thresh = hi_max
                val = 2 * thresh + 1 + gap
            instr = Instruction(kind="sub", value=val, cmp_op=cmp_op, threshold=thresh)
        elif allow_growth:
            # Conditional shift creating adjacent or slightly gapped copies.
            cmp_op = rng.choice(("<", ">"))
            if allow_fragment and rng.random() < 0.30:
                shift = max(1, min(span * 2, span + rng.randint(1, max(2, span // 3))))
            else:
                shift = max(1, min(span, max(1, span // rng.randint(1, 2))))
            if cmp_op == "<":
                thresh = lo_min + (
                    0
                    if not allow_fragment
                    else rng.randint(0, min(shift, max(1, span // 4)))
                )
                instr = Instruction(
                    kind="add", value=shift, cmp_op="<", threshold=thresh
                )
            else:
                thresh = hi_max - (
                    0
                    if not allow_fragment
                    else rng.randint(0, min(shift, max(1, span // 4)))
                )
                instr = Instruction(
                    kind="add", value=-shift, cmp_op=">", threshold=thresh
                )
        else:
            # Non-exploding conditional or unconditional tweak near the bounds.
            cmp_op = rng.choice(("<", ">"))
            if cmp_op == "<":
                thresh = lo_min + rng.randint(1, max(1, span // 10))
                delta = rng.randint(-max(10, span // 20), max(10, span // 20))
            else:
                thresh = hi_max - rng.randint(1, max(1, span // 10))
                delta = rng.randint(-max(10, span // 20), max(10, span // 20))
            instr = Instruction(
                kind="add", value=delta, cmp_op=cmp_op, threshold=thresh
            )

        candidate = _invert_instruction(intervals, instr)
        if not candidate or len(candidate) > 2000:
            # Fall back to an unconditional shift so preimages stay healthy.
            fallback = Instruction(kind="add", value=rng.randint(-500, 500) or 13)
            intervals = _invert_instruction(intervals, fallback)
            rev_ops.append(fallback)
        else:
            intervals = candidate
            rev_ops.append(instr)

    rev_ops.reverse()
    return _format_program(rev_ops)


def _build_deep_doubling_program() -> str:
    """Build a 45-fold program expanding {2026} to 2**45 contiguous IDs."""
    intervals: list[tuple[int, int]] = [(TARGET_ITEM, TARGET_ITEM)]
    rev_ops: list[Instruction] = []

    for step in range(45):
        lo, hi = intervals[0]
        width = hi - lo + 1
        mode = step % 4
        if mode == 0:
            # Exact doubling reflection on '<': [lo - width, hi].
            instr = Instruction(kind="sub", value=2 * lo - 1, cmp_op="<", threshold=lo)
        elif mode == 1:
            # Exact doubling reflection on '>': [lo, hi + width].
            instr = Instruction(kind="sub", value=2 * hi + 1, cmp_op=">", threshold=hi)
        elif mode == 2:
            # Exact doubling shift on '<': [lo - width, hi].
            instr = Instruction(kind="add", value=width, cmp_op="<", threshold=lo)
        else:
            # Exact doubling shift on '>': [lo, hi + width].
            instr = Instruction(kind="add", value=-width, cmp_op=">", threshold=hi)
        intervals = _invert_instruction(intervals, instr)
        rev_ops.append(instr)

        # Interleave periodic unconditional moves without breaking contiguity.
        if step % 9 == 4:
            move = Instruction(kind="add", value=137 if step % 2 == 0 else -251)
            intervals = _invert_instruction(intervals, move)
            rev_ops.append(move)

    rev_ops.reverse()
    return _format_program(rev_ops)


def _build_deep_mixed_merging_program() -> str:
    """Build a 55-line mix of +/-1 boundary shifts and doubling folds."""
    intervals: list[tuple[int, int]] = [(TARGET_ITEM, TARGET_ITEM)]
    rev_ops: list[Instruction] = []

    # First apply 15 unit-step boundary folds (+1 if < Y, -1 if > Y).
    for step in range(15):
        lo, hi = intervals[0]
        if step % 2 == 0:
            instr = Instruction(kind="add", value=1, cmp_op="<", threshold=lo + 1)
        else:
            instr = Instruction(kind="add", value=-1, cmp_op=">", threshold=hi - 1)
        intervals = _invert_instruction(intervals, instr)
        rev_ops.append(instr)

    # Then apply 32 doubling reflections/shifts and 8 unconditional moves.
    for step in range(32):
        lo, hi = intervals[0]
        width = hi - lo + 1
        if step % 2 == 0:
            instr = Instruction(kind="sub", value=2 * hi + 1, cmp_op=">", threshold=hi)
        else:
            instr = Instruction(kind="add", value=width, cmp_op="<", threshold=lo)
        intervals = _invert_instruction(intervals, instr)
        rev_ops.append(instr)
        if step % 4 == 3:
            move = Instruction(
                kind="sub", value=lo + hi + (73 if step % 8 == 3 else -91)
            )
            intervals = _invert_instruction(intervals, move)
            rev_ops.append(move)

    rev_ops.reverse()
    return _format_program(rev_ops)


def _build_scaling_unmerged_blowup() -> str:
    """Build a 34-fold cascade that blows up unmerged branch splitters.

    Every conditional instruction splits every active interval into two pieces
    that coalesce back into <= 32 merged intervals, so unmerged branching
    explores 2**34 paths while interval merging finishes in under 1 ms.
    """
    intervals: list[tuple[int, int]] = [(TARGET_ITEM, TARGET_ITEM)]
    rev_ops: list[Instruction] = []

    for step in range(34):
        lo = intervals[0][0]
        hi = intervals[-1][1]
        span = hi - lo + 1
        if step % 3 == 0:
            # Exact-seam reflection across lo: doubles and merges at seam.
            instr = Instruction(kind="sub", value=2 * lo - 1, cmp_op="<", threshold=lo)
        elif step % 3 == 1:
            # Exact-seam reflection across hi: doubles and merges at seam.
            instr = Instruction(kind="sub", value=2 * hi + 1, cmp_op=">", threshold=hi)
        else:
            # Overlapping shift by half-span (min 1) that coalesces seamlessly.
            shift = max(1, span // 2)
            instr = Instruction(
                kind="add", value=shift, cmp_op="<", threshold=lo + shift
            )
        intervals = _invert_instruction(intervals, instr)
        rev_ops.append(instr)

    rev_ops.reverse()
    return _format_program(rev_ops)


def _build_scaling_fragment_remerge() -> str:
    """Build a 28-step cascade that fragments into ~2000 intervals then merges.

    Alternates gapped reflections/shifts (which split contiguous blocks into
    thousands of disjoint intervals) with bridging shifts/reflections that
    coalesce adjacent intervals back together.
    """
    intervals: list[tuple[int, int]] = [(TARGET_ITEM, TARGET_ITEM)]
    rev_ops: list[Instruction] = []

    # 4 contiguous doublings -> [lo, hi] of width 16.
    for step in range(4):
        lo, hi = intervals[0]
        if step % 2 == 0:
            instr = Instruction(kind="sub", value=2 * hi + 1, cmp_op=">", threshold=hi)
        else:
            instr = Instruction(kind="sub", value=2 * lo - 1, cmp_op="<", threshold=lo)
        intervals = _invert_instruction(intervals, instr)
        rev_ops.append(instr)

    # 11 gapped folds (gap 1..3), growing to ~2048 disjoint intervals.
    for step in range(11):
        lo = intervals[0][0]
        hi = intervals[-1][1]
        gap = (step % 3) + 1
        if step % 2 == 0:
            instr = Instruction(
                kind="sub",
                value=2 * hi + 1 + gap,
                cmp_op=">",
                threshold=hi,
            )
        else:
            instr = Instruction(
                kind="sub",
                value=2 * lo - 1 - gap,
                cmp_op="<",
                threshold=lo,
            )
        intervals = _invert_instruction(intervals, instr)
        rev_ops.append(instr)

    # 13 interleaved overlapping shifts and reflections re-merging fragments.
    for step in range(13):
        lo = intervals[0][0]
        hi = intervals[-1][1]
        if step % 3 == 0:
            # Shift left part by +2 to bridge width-1/2 gaps.
            mid = (lo + hi) // 2
            instr = Instruction(kind="add", value=2, cmp_op="<", threshold=mid)
        elif step % 3 == 1:
            # Shift right part by -3 to bridge remaining gaps.
            mid = (lo + hi) // 2
            instr = Instruction(kind="add", value=-3, cmp_op=">", threshold=mid)
        else:
            # Seamless reflection on outer edge preserving all intervals.
            instr = Instruction(kind="sub", value=2 * lo - 1, cmp_op="<", threshold=lo)
        intervals = _invert_instruction(intervals, instr)
        rev_ops.append(instr)

    rev_ops.reverse()
    return _format_program(rev_ops)


def _make_case(
    *,
    case_id: str,
    tier: Tier,
    category: str,
    part: Part,
    text: str,
    description: str,
    expected: str | None = None,
) -> TestCase:
    """Build one TestCase, deriving expected from the oracle when omitted."""
    if expected is None:
        oracle = oracle_part_one if part == 1 else oracle_part_two
        expected = normalize_answer(oracle(text))
    return TestCase(
        case_id=case_id,
        tier=tier,
        category=category,
        part=part,
        text=text,
        expected=expected,
        description=description,
    )


def _both_parts_cases(
    *,
    case_prefix: str,
    tier: Tier,
    category: str,
    text: str,
    description: str,
    expected_p1: str | None = None,
    expected_p2: str | None = None,
) -> list[TestCase]:
    """Create paired Part 1 and Part 2 TestCase entries for one program."""
    return [
        _make_case(
            case_id=f"{case_prefix}_p1",
            tier=tier,
            category=category,
            part=1,
            text=text,
            description=f"{description} (part 1)",
            expected=expected_p1,
        ),
        _make_case(
            case_id=f"{case_prefix}_p2",
            tier=tier,
            category=category,
            part=2,
            text=text,
            description=f"{description} (part 2)",
            expected=expected_p2,
        ),
    ]


def build_cases() -> list[TestCase]:
    """Build deterministic Tier 1 and Tier 2 generality test cases for Day 11.

    Returns:
        Ordered list of TestCase objects covering the problem.txt worked
        example, seeded input-shaped baselines, and valid-spec stress cases.
    """
    cases: list[TestCase] = []

    # Tier 1: Worked example from 2026/day_11/problem.txt.
    cases.extend(
        _both_parts_cases(
            case_prefix="t1_worked_example",
            tier="tier1",
            category="worked_example",
            text=WORKED_EXAMPLE,
            description="Worked example verbatim from problem.txt",
            expected_p1="3545",
            expected_p2="40",
        )
    )

    # Tier 1: Seeded input.txt-shaped programs.
    for idx, seed in enumerate((20261101, 20261102, 20261103), start=1):
        cases.extend(
            _both_parts_cases(
                case_prefix=f"t1_standard_seeded_s{idx}",
                tier="tier1",
                category="standard_seeded",
                text=_build_standard_seeded(seed, num_steps=120),
                description=f"Seeded input-shaped 120-line program (seed {seed})",
            )
        )

    # Tier 2: Unconditional-only programs (always exactly 1 Part 2 solution).
    uncond_mixed = (
        "acc = acc + 17\n"
        "acc = 500 - acc\n"
        "acc = acc + -93\n"
        "acc = acc + 0\n"
        "acc = -412 - acc\n"
        "acc = 0 - acc\n"
        "acc = acc + 888\n"
        "acc = 12345 - acc\n"
        "acc = acc + -7777\n"
        "acc = -1000 - acc\n"
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_unconditional_mixed",
            tier="tier2",
            category="unconditional_only",
            text=uncond_mixed,
            description="Unconditional chain with positive, negative, and zero X",
            expected_p2="1",
        )
    )

    uncond_rng = random.Random(20261110)
    uncond_deep_ops: list[Instruction] = []
    for step in range(30):
        kind: _OpKind = "add" if step % 2 == 0 else "sub"
        val = uncond_rng.randint(-(10**9), 10**9)
        uncond_deep_ops.append(Instruction(kind=kind, value=val))
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_unconditional_deep",
            tier="tier2",
            category="unconditional_only",
            text=_format_program(uncond_deep_ops),
            description="30-line unconditional add/sub chain with large constants",
            expected_p2="1",
        )
    )

    # Tier 2: Zero-solution Part 2 programs (2026 unreachable from all Z).
    zero_lt_gap = "acc = acc + 3\nacc = acc + -10 if acc < 2030\n"
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_zero_solutions_lt_gap",
            tier="tier2",
            category="zero_solutions_p2",
            text=zero_lt_gap,
            description="Conditional '<' shift evacuating [2020..2029] around 2026",
            expected_p2="0",
        )
    )

    zero_gt_gap = "acc = 4000 - acc\nacc = acc + 10 if acc > 2020\n"
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_zero_solutions_gt_gap",
            tier="tier2",
            category="zero_solutions_p2",
            text=zero_gt_gap,
            description="Conditional '>' shift evacuating [2021..2030] around 2026",
            expected_p2="0",
        )
    )

    # Mid-program elimination: downstream branches split {2026} into 4 disjoint
    # values > 1000, then `acc = 2000 - acc if acc > 1000` (image <= 1000)
    # empties every interval before earlier instructions execute.
    zero_mid_chain = (
        "acc = acc + 15 if acc < 500\n"
        "acc = 1200 - acc if acc > 600\n"
        "acc = 2000 - acc if acc > 1000\n"
        "acc = acc + -10 if acc > 2025\n"
        "acc = 4055 - acc if acc > 2026\n"
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_zero_solutions_mid_chain",
            tier="tier2",
            category="zero_solutions_p2",
            text=zero_mid_chain,
            description=(
                "Multi-step program where mid-chain reflection empties all "
                "preimage intervals"
            ),
            expected_p2="0",
        )
    )

    # Tier 2: Exact acc == Y boundary checks for '<' and '>'.
    boundary_lt_eq = "acc = acc + 5 if acc < 2026\nacc = 4060 - acc if acc < 2026\n"
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_boundary_lt_eq_y",
            tier="tier2",
            category="exact_boundary_eq_y",
            text=boundary_lt_eq,
            description="Exact acc == Y boundary on 'if acc < Y' for add and sub",
        )
    )

    boundary_gt_eq = "acc = acc + -5 if acc > 2026\nacc = 4040 - acc if acc > 2026\n"
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_boundary_gt_eq_y",
            tier="tier2",
            category="exact_boundary_eq_y",
            text=boundary_gt_eq,
            description="Exact acc == Y boundary on 'if acc > Y' for add and sub",
        )
    )

    boundary_combined = (
        "acc = acc + 7 if acc < 2026\n"
        "acc = acc + -11 if acc > 2026\n"
        "acc = 4059 - acc if acc < 2026\n"
        "acc = 4045 - acc if acc > 2026\n"
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_boundary_combined_chain",
            tier="tier2",
            category="exact_boundary_eq_y",
            text=boundary_combined,
            description=(
                "Combined chain hitting acc == Y on both '<' and '>' guards "
                "for add and sub"
            ),
        )
    )

    # Tier 2: Strictly negative Part 2 location IDs.
    neg_ids_shift = (
        "acc = acc + 50000\n"
        "acc = acc + 25 if acc < -49980\n"
        "acc = -99959 - acc if acc > -49980\n"
        "acc = acc + 52006\n"
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_negative_ids_shift",
            tier="tier2",
            category="negative_location_ids",
            text=neg_ids_shift,
            description="All Part 2 preimages strictly negative around -100000",
        )
    )

    neg_ids_reflect = (
        "acc = -999995 - acc if acc > -500000\n"
        "acc = acc + 20 if acc < -500001\n"
        "acc = -1000003 - acc if acc < -500000\n"
        "acc = -999999 - acc if acc > -500000\n"
        "acc = -497974 - acc\n"
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_negative_ids_reflect",
            tier="tier2",
            category="negative_location_ids",
            text=neg_ids_reflect,
            description=(
                "Multiple disjoint strictly negative Part 2 preimage intervals "
                "around -500000"
            ),
        )
    )

    # Tier 2: Huge 10**12 to 10**16 constants (positive and negative).
    huge_pos = (
        "acc = acc + 10000000000000000\n"
        "acc = 20000000000000001 - acc if acc > 10000000000000000\n"
        "acc = acc + 5000000000000 if acc < 10000000000000000\n"
        "acc = 19999999999999999 - acc if acc < 10000000000000000\n"
        "acc = 20000000000000005 - acc if acc > 10000000000000000\n"
        "acc = acc + -9999999999997974\n"
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_huge_constants_positive",
            tier="tier2",
            category="huge_constants",
            text=huge_pos,
            description="Positive 10**12 to 10**16 constants and thresholds",
        )
    )

    huge_neg = (
        "acc = -20000000000000000 - acc if acc < -10000000000000000\n"
        "acc = acc + -3000000000000 if acc > -10000000000000000\n"
        "acc = -19999999999999999 - acc if acc > -10000000000000000\n"
        "acc = -20000000000000005 - acc if acc < -10000000000000000\n"
        "acc = acc + 10000000000002026\n"
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_huge_constants_negative",
            tier="tier2",
            category="huge_constants",
            text=huge_neg,
            description="Negative -10**12 to -10**16 constants and thresholds",
        )
    )

    huge_int64_overflow = (
        "acc = acc + 100000000000000000000\n"
        "acc = 200000000000000000001 - acc if acc > 100000000000000000000\n"
        "acc = acc + 50000000000000000000 if acc < 100000000000000000000\n"
        "acc = 199999999999999999999 - acc if acc < 100000000000000000000\n"
        "acc = acc + -99999999999999997974\n"
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_huge_constants_beyond_int64",
            tier="tier2",
            category="huge_constants",
            text=huge_int64_overflow,
            description="10**20 constants exceeding signed 64-bit integer bounds",
        )
    )

    # Tier 2: Zero operands, self-inverses, fixed points, and 1-line inputs.
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_single_add_zero",
            tier="tier2",
            category="zero_and_self_inverse",
            text="acc = acc + 0\n",
            description="Single-instruction identity 'acc = acc + 0'",
            expected_p1="2026",
            expected_p2="1",
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_single_negate",
            tier="tier2",
            category="zero_and_self_inverse",
            text="acc = 0 - acc\n",
            description="Single-instruction negation 'acc = 0 - acc'",
            expected_p1="-2026",
            expected_p2="1",
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_single_cond_add_zero",
            tier="tier2",
            category="zero_and_self_inverse",
            text="acc = acc + 0 if acc < 2026\n",
            description="Single conditional no-op 'acc = acc + 0 if acc < 2026'",
            expected_p1="2026",
            expected_p2="1",
        )
    )

    fixed_point_chain = (
        "acc = acc + 0\n"
        "acc = 0 - acc\n"
        "acc = 0 - acc\n"
        "acc = acc + 0 if acc < 2026\n"
        "acc = 4052 - acc if acc > 2026\n"
        "acc = 4051 - acc if acc < 2026\n"
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_fixed_point_reflection",
            tier="tier2",
            category="zero_and_self_inverse",
            text=fixed_point_chain,
            description=(
                "Zero shifts, double negation, and fixed-point reflection "
                "'4052 - acc if acc > 2026'"
            ),
        )
    )

    # Tier 2: Deep interval merging (~45-55 folds -> huge contiguous ranges).
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_deep_merging_doubling",
            tier="tier2",
            category="deep_interval_merging",
            text=_build_deep_doubling_program(),
            description=(
                "45 conditional folds producing 2**45 contiguous location IDs "
                "in 1 merged interval"
            ),
            expected_p2=str(2**45),
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_deep_merging_mixed_steps",
            tier="tier2",
            category="deep_interval_merging",
            text=_build_deep_mixed_merging_program(),
            description=(
                "55-instruction mix of +/-1 boundary shifts and 32 doubling "
                "folds in O(1) merged intervals"
            ),
        )
    )

    # Tier 2: Scaling stress (Part 2 only, category 'scaling_stress').
    cases.append(
        _make_case(
            case_id="t2_scaling_stress_unmerged_blowup_p2",
            tier="tier2",
            category="scaling_stress",
            part=2,
            text=_build_scaling_unmerged_blowup(),
            description=(
                "34-fold overlapping reflection/shift cascade blowing up "
                "unmerged branch splitters while interval merging stays O(1)"
            ),
        )
    )
    cases.append(
        _make_case(
            case_id="t2_scaling_stress_fragment_remerge_p2",
            tier="tier2",
            category="scaling_stress",
            part=2,
            text=_build_scaling_fragment_remerge(),
            description=(
                "28-step gapped reflection and bridging shift cascade "
                "fragmenting into ~2000 intervals and re-merging"
            ),
        )
    )

    # 35 conditional folds strictly below 0 (unreachable from target 2026),
    # catching naive forward whole-domain splitters while backward stays O(1).
    irrelevant_ops: list[Instruction] = []
    for step in range(35):
        thresh = -100 - step * 37
        if step % 2 == 0:
            irrelevant_ops.append(
                Instruction(
                    kind="sub", value=2 * thresh - 11, cmp_op="<", threshold=thresh
                )
            )
        else:
            irrelevant_ops.append(
                Instruction(kind="add", value=-19, cmp_op="<", threshold=thresh)
            )
    irrelevant_ops.extend(
        [
            Instruction(kind="sub", value=4053, cmp_op=">", threshold=2026),
            Instruction(kind="add", value=5, cmp_op="<", threshold=2026),
        ]
    )
    cases.append(
        _make_case(
            case_id="t2_scaling_stress_irrelevant_folds_p2",
            tier="tier2",
            category="scaling_stress",
            part=2,
            text=_format_program(irrelevant_ops),
            description=(
                "35 conditional folds strictly below 0 followed by 2 folds "
                "near 2026 (O(1) backward vs exponential forward splitting)"
            ),
        )
    )

    return cases


def get_spec() -> DayAuditSpec:
    """Return the DayAuditSpec for Advent of Code 2026 Day 11."""
    return DayAuditSpec(
        day=11,
        title="Sprawling Warehouse",
        oracle_part_one=oracle_part_one,
        oracle_part_two=oracle_part_two,
        build_cases=build_cases,
    )
