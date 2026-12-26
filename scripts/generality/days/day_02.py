"""Generality audit specification for Advent of Code 2026 Day 2."""

from __future__ import annotations

import random
from collections import Counter

from scripts.generality.spec import DayAuditSpec, Part, TestCase

COLORS = "roygbv"
RING_SIZE = len(COLORS)
VALID_COLORS = frozenset(COLORS)
RNG_SEED = 20260201


def _parse_program(text: str) -> str:
    """Strip surrounding whitespace and validate waypoint color characters.

    Args:
        text: Raw puzzle input containing a sequence of color letters.

    Returns:
        Normalized program string containing only characters from COLORS.

    Raises:
        ValueError: If the program is empty or contains an unknown character.
    """
    program = text.strip()
    if not program:
        raise ValueError("Day 2 program must not be empty")
    invalid = set(program) - VALID_COLORS
    if invalid:
        raise ValueError(f"Unknown waypoint color(s): {sorted(invalid)!r}")
    return program


def _step_distance(current_index: int, target_color: str) -> int:
    """Simulate walking forward along the repeating ring to target_color.

    Always moves at least one waypoint forward, so targeting the current color
    travels a full ring distance of 6.

    Args:
        current_index: Current waypoint index in COLORS (0 for red).
        target_color: Next waypoint color character from COLORS.

    Returns:
        Step distance in the range 1..6.

    Raises:
        ValueError: If target_color is not in COLORS.
    """
    for step in range(1, RING_SIZE + 1):
        if COLORS[(current_index + step) % RING_SIZE] == target_color:
            return step
    raise ValueError(f"Unknown waypoint color: {target_color!r}")


def oracle_part_one(text: str) -> int:
    """Simulate the waypoint robot following the given program directly.

    Args:
        text: Raw puzzle input string containing the robot's color program.

    Returns:
        Total distance traveled starting from a red waypoint.
    """
    program = _parse_program(text)
    pos = 0
    total_distance = 0
    for color in program:
        step = _step_distance(pos, color)
        total_distance += step
        pos = (pos + step) % RING_SIZE
    return total_distance


def oracle_part_two(text: str) -> int:
    """Simulate the Elves' greedy longest-next-step rearrangement directly.

    At every step, choose the remaining color instruction that moves the robot
    the furthest forward along the repeating 6-color waypoint ring. Because all
    six colors sit at distinct forward distances 1..6 from any position, the
    greedy choice at every step is strictly unique.

    Args:
        text: Raw puzzle input string containing the robot's color program.

    Returns:
        Total distance traveled by the greedily rearranged program.
    """
    program = _parse_program(text)
    remaining = Counter(program)
    pos = 0
    total_distance = 0
    for _ in range(len(program)):
        best_color = ""
        best_step = 0
        for color in COLORS:
            if remaining[color] > 0:
                step = _step_distance(pos, color)
                if step > best_step:
                    best_step = step
                    best_color = color
        remaining[best_color] -= 1
        total_distance += best_step
        pos = (pos + best_step) % RING_SIZE
    return total_distance


def _all_transitions_program() -> str:
    """Build a 36-character program exercising all 36 color transitions once.

    Uses Hierholzer's algorithm on the complete directed graph with self-loops
    over the 6 colors, starting from red (index 0).

    Returns:
        36-character program string terminated with a single newline.
    """
    adj = [list(range(RING_SIZE)) for _ in range(RING_SIZE)]
    stack = [0]
    trail: list[int] = []
    while stack:
        node = stack[-1]
        if adj[node]:
            stack.append(adj[node].pop())
        else:
            trail.append(stack.pop())
    trail.reverse()
    # trail[0] is the initial red position; trail[1:] are the 36 instructions.
    return "".join(COLORS[idx] for idx in trail[1:]) + "\n"


def _random_program(rng: random.Random, length: int, palette: str) -> str:
    """Generate a deterministic program containing every color in palette.

    Args:
        rng: Local seeded random number generator.
        length: Total program length (must be at least len(palette)).
        palette: Distinct color characters allowed in the program.

    Returns:
        Program string terminated with a single newline.
    """
    chars = list(palette) + [rng.choice(palette) for _ in range(length - len(palette))]
    rng.shuffle(chars)
    return "".join(chars) + "\n"


def _append_case(
    cases: list[TestCase],
    *,
    case_id: str,
    tier: str,
    category: str,
    part: Part,
    text: str,
    description: str,
    expected: str | None = None,
) -> None:
    """Append one TestCase, deriving expected from the oracle if omitted."""
    if expected is None:
        oracle = oracle_part_one if part == 1 else oracle_part_two
        expected = str(oracle(text))
    cases.append(
        TestCase(
            case_id=case_id,
            tier="tier1" if tier == "tier1" else "tier2",
            category=category,
            part=part,
            text=text,
            expected=expected,
            description=description,
        )
    )


def _append_both_parts(
    cases: list[TestCase],
    *,
    prefix: str,
    tier: str,
    category: str,
    text: str,
    description: str,
) -> None:
    """Append matching Part 1 and Part 2 test cases for the same input."""
    _append_case(
        cases,
        case_id=f"{prefix}_p1",
        tier=tier,
        category=category,
        part=1,
        text=text,
        description=f"{description} (Part 1).",
    )
    _append_case(
        cases,
        case_id=f"{prefix}_p2",
        tier=tier,
        category=category,
        part=2,
        text=text,
        description=f"{description} (Part 2).",
    )


def build_cases() -> list[TestCase]:
    """Build deterministic Tier 1 and Tier 2 generality cases for Day 2.

    Returns:
        Ordered list of TestCase instances covering all problem.txt worked
        examples, seeded input-shaped programs, and Tier 2 spec stress cases.
    """
    rng = random.Random(RNG_SEED)
    cases: list[TestCase] = []

    # Tier 1: all worked examples from 2026/day_02/problem.txt.
    part_one_examples = (
        ("t1_example_obbvb_p1", "obbvb\n", "16", "Worked example obbvb."),
        ("t1_example_roygbv_p1", "roygbv\n", "11", "Worked example roygbv."),
        ("t1_example_vbgyor_p1", "vbgyor\n", "30", "Worked example vbgyor."),
        ("t1_example_vvvvvv_p1", "vvvvvv\n", "35", "Worked example vvvvvv."),
    )
    for case_id, text, expected, desc in part_one_examples:
        _append_case(
            cases,
            case_id=case_id,
            tier="tier1",
            category="worked_example",
            part=1,
            text=text,
            expected=expected,
            description=desc,
        )

    part_two_examples = (
        ("t1_example_rybryb_p2", "rybryb\n", "32", "Worked example rybryb."),
        ("t1_example_vrvbvg_p2", "vrvbvg\n", "33", "Worked example vrvbvg."),
        (
            "t1_example_groovyyoyo_p2",
            "groovyyoyo\n",
            "55",
            "Worked example groovyyoyo.",
        ),
        (
            "t1_example_roygbv_x3_p2",
            "roygbvroygbvroygbv\n",
            "103",
            "Worked example roygbv repeated 3 times.",
        ),
    )
    for case_id, text, expected, desc in part_two_examples:
        _append_case(
            cases,
            case_id=case_id,
            tier="tier1",
            category="worked_example",
            part=2,
            text=text,
            expected=expected,
            description=desc,
        )

    # Tier 1: seeded random 6-color programs matching input.txt shape.
    for length in (200, 970, 1400):
        _append_both_parts(
            cases,
            prefix=f"t1_random_6color_{length}",
            tier="tier1",
            category="random_six_color",
            text=_random_program(rng, length, COLORS),
            description=f"Seeded random 6-color program of length {length}",
        )

    _append_both_parts(
        cases,
        prefix="t1_random_input_shape_970",
        tier="tier1",
        category="random_input_shape",
        text=_random_program(rng, 970, "roygv"),
        description="Seeded 5-color program matching input.txt shape (no blue)",
    )

    # Tier 2: length-1 programs (one per color).
    for color in COLORS:
        _append_both_parts(
            cases,
            prefix=f"t2_len1_{color}",
            tier="tier2",
            category="single_char",
            text=f"{color}\n",
            description=f"Single-instruction program {color!r}",
        )

    # Tier 2: single-color repeated programs.
    single_color_cases = (
        ("t2_only_red_5", "rrrrr\n", "Repeated red-only program"),
        ("t2_only_blue_6", "bbbbbb\n", "Repeated blue-only program"),
        ("t2_only_violet_7", "vvvvvvv\n", "Repeated violet-only program"),
        ("t2_only_orange_5", "ooooo\n", "Repeated orange-only program"),
    )
    for prefix, text, desc in single_color_cases:
        _append_both_parts(
            cases,
            prefix=prefix,
            tier="tier2",
            category="single_color_repeat",
            text=text,
            description=desc,
        )

    # Tier 2: missing colors (2 to 4 of the 6 colors present).
    missing_color_cases = (
        ("t2_missing_2colors_gv", "gvggvgvg\n", "Only green and violet"),
        (
            "t2_missing_2colors_rb",
            "rbrbbbrb\n",
            "Only red and blue (blue is minimum non-red)",
        ),
        (
            "t2_missing_2colors_bv",
            "bvbvbbvb\n",
            "Only blue and violet (no red, blue is minimum)",
        ),
        ("t2_missing_3colors_ygb", "ygbygbbygy\n", "Only yellow, green, blue"),
        (
            "t2_missing_4colors_rgbv",
            "rgvbrbvggrb\n",
            "Four colors missing orange and yellow",
        ),
        (
            "t2_missing_4colors_oygb_180",
            _random_program(rng, 180, "oygb"),
            "Seeded 4-color program missing red and violet",
        ),
    )
    for prefix, text, desc in missing_color_cases:
        _append_both_parts(
            cases,
            prefix=prefix,
            tier="tier2",
            category="missing_colors",
            text=text,
            description=desc,
        )

    # Tier 2: programs starting with red (index 0 wraparound distance 6 vs 0).
    starts_with_red_cases = (
        ("t2_starts_red_rroygbv", "rroygbv\n", "Starts with double red"),
        ("t2_starts_red_mixed", "rgbyovrgbyov\n", "Starts with red, all 6 colors"),
        (
            "t2_starts_red_run",
            "rrrrrrrrro\n",
            "Long initial red run followed by orange",
        ),
    )
    for prefix, text, desc in starts_with_red_cases:
        _append_both_parts(
            cases,
            prefix=prefix,
            tier="tier2",
            category="starts_with_red",
            text=text,
            description=desc,
        )

    # Tier 2: adjacent repeated colors.
    adjacent_repeat_cases = (
        (
            "t2_adj_blocks_forward",
            "ooooyyyyggggbbbbvvvvrrrr\n",
            "Adjacent blocks of 4 in forward ring order",
        ),
        (
            "t2_adj_blocks_reverse",
            "rrrrvvvvbbbbggggyyyyoooo\n",
            "Adjacent blocks of 4 in reverse ring order",
        ),
        ("t2_adj_pairs", "yybbvvrrggoo\n", "Adjacent pairs of all 6 colors"),
    )
    for prefix, text, desc in adjacent_repeat_cases:
        _append_both_parts(
            cases,
            prefix=prefix,
            tier="tier2",
            category="adjacent_repeats",
            text=text,
            description=desc,
        )

    # Tier 2: equal counts and unbalanced/dominant counts for Part 2 greedy.
    equal_all6 = list(COLORS) * 12
    rng.shuffle(equal_all6)
    equal_ybv = list("ybv") * 15
    rng.shuffle(equal_ybv)
    balance_cases = (
        (
            "t2_equal_counts_all6",
            "".join(equal_all6) + "\n",
            "Equal counts (12 each) across all 6 colors",
        ),
        (
            "t2_equal_counts_ybv",
            "".join(equal_ybv) + "\n",
            "Equal counts (15 each) across yellow, blue, violet",
        ),
        (
            "t2_dominant_red_rare_violet",
            "r" * 200 + "v\n",
            "Dominant red (200) with single violet",
        ),
        (
            "t2_dominant_violet_rare_blue",
            "v" * 200 + "b\n",
            "Dominant violet (200) with single blue",
        ),
        (
            "t2_dominant_orange_rare_red",
            "o" * 200 + "rr\n",
            "Dominant orange (200) with two reds chosen first in Part 2",
        ),
    )
    for prefix, text, desc in balance_cases:
        _append_both_parts(
            cases,
            prefix=prefix,
            tier="tier2",
            category="frequency_balance",
            text=text,
            description=desc,
        )

    # Tier 2: trailing whitespace and line-ending variations.
    whitespace_cases = (
        ("t2_no_trailing_newline", "rybryb", "Program without trailing newline"),
        (
            "t2_trailing_spaces",
            "roygbv   \n",
            "Program with trailing spaces before newline",
        ),
        (
            "t2_multiple_trailing_newlines",
            "vbgyor\n\n\n",
            "Program with multiple trailing newlines",
        ),
        (
            "t2_crlf_ending",
            "groovyyoyo\r\n",
            "Program with CRLF line ending",
        ),
    )
    for prefix, text, desc in whitespace_cases:
        _append_both_parts(
            cases,
            prefix=prefix,
            tier="tier2",
            category="whitespace",
            text=text,
            description=desc,
        )

    # Tier 2: complete 6x6 transition-table coverage (all 36 pairs once).
    _append_both_parts(
        cases,
        prefix="t2_all_36_transitions",
        tier="tier2",
        category="all_transitions",
        text=_all_transitions_program(),
        description="36-step Eulerian tour hitting all 36 (cur, next) pairs once",
    )

    # Tier 2: larger scale stress program missing orange.
    _append_both_parts(
        cases,
        prefix="t2_large_5000_no_orange",
        tier="tier2",
        category="large_scale",
        text=_random_program(rng, 5000, "rygbv"),
        description="Seeded 5000-character program missing orange",
    )

    return cases


def get_spec() -> DayAuditSpec:
    """Return the Day 2 generality audit specification."""
    return DayAuditSpec(
        day=2,
        title="Fulminating Farmland",
        oracle_part_one=oracle_part_one,
        oracle_part_two=oracle_part_two,
        build_cases=build_cases,
    )
