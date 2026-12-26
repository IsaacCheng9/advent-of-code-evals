"""Generality audit specification for Advent of Code 2026 Day 1: Dusty Shed."""

from __future__ import annotations

import math
import random
from collections import Counter
from collections.abc import Sequence

from scripts.generality.spec import DayAuditSpec, TestCase, Tier

EXAMPLE_INPUT = (
    "57\n"
    "57\n"
    "55\n"
    "57\n"
    "76\n"
    "78\n"
    "57\n"
    "45\n"
    "43\n"
    "78\n"
    "43\n"
    "76\n"
    "43\n"
    "78\n"
    "57\n"
    "45\n"
    "57\n"
    "76\n"
    "43\n"
    "43\n"
    "76\n"
)

_SEED_BASELINE_1 = 20260101
_SEED_BASELINE_2 = 20260102
_SEED_BASELINE_SMALL = 20260103
_SEED_EXACT_THREE = 20260104
_SEED_FOUR_OVERLAP = 20260105
_SEED_LARGE_IDS = 20260106
_SEED_MIXED_WIDTH = 20260107
_SEED_ZERO_ID_P1 = 20260108
_SEED_ZERO_ID_P2 = 20260109
_SEED_HIGH_MIN_FREQ = 20260110
_SEED_DUPLICATE_HEAVY = 20260111
_SEED_MANY_DISTINCT = 20260112
_SEED_WHITESPACE = 20260113


def _parse_ids(text: str) -> list[int]:
    """Parse one integer container ID per non-empty line.

    Args:
        text: Raw puzzle input text.

    Returns:
        List of parsed integer container IDs in input order.
    """
    return [int(stripped) for line in text.splitlines() if (stripped := line.strip())]


def oracle_part_one(text: str) -> int:
    """Compute the product of the three most common container IDs.

    Args:
        text: Raw puzzle input text containing one integer ID per line.

    Returns:
        Product of the three IDs with the highest occurrence counts.

    Raises:
        ValueError: If fewer than three distinct IDs exist or the 3rd and 4th
            most common IDs are tied in frequency.
    """
    counts = Counter(_parse_ids(text))
    if len(counts) < 3:
        raise ValueError(f"Expected at least 3 distinct IDs, got {len(counts)}")
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    if len(ranked) > 3 and ranked[2][1] == ranked[3][1]:
        raise ValueError(
            f"Ambiguous top-3 frequency boundary: 3rd={ranked[2]} ties 4th={ranked[3]}"
        )
    return math.prod(item_id for item_id, _ in ranked[:3])


def oracle_part_two(text: str) -> int:
    """Compute the product of the three least common container IDs.

    Args:
        text: Raw puzzle input text containing one integer ID per line.

    Returns:
        Product of the three IDs with the lowest occurrence counts.

    Raises:
        ValueError: If fewer than three distinct IDs exist or the 3rd and 4th
            least common IDs are tied in frequency.
    """
    counts = Counter(_parse_ids(text))
    if len(counts) < 3:
        raise ValueError(f"Expected at least 3 distinct IDs, got {len(counts)}")
    ranked = sorted(counts.items(), key=lambda item: (item[1], item[0]))
    if len(ranked) > 3 and ranked[2][1] == ranked[3][1]:
        raise ValueError(
            "Ambiguous bottom-3 frequency boundary: "
            f"3rd={ranked[2]} ties 4th={ranked[3]}"
        )
    return math.prod(item_id for item_id, _ in ranked[:3])


def _expand_and_shuffle(
    freq_pairs: Sequence[tuple[int, int]],
    rng: random.Random,
    *,
    shuffle: bool = True,
) -> list[int]:
    """Expand (id, count) pairs into a flat list and optionally shuffle it."""
    entries: list[int] = []
    for item_id, count in freq_pairs:
        entries.extend([item_id] * count)
    if shuffle:
        rng.shuffle(entries)
    return entries


def _format_lines(entries: Sequence[int], *, trailing_newline: bool = True) -> str:
    """Format integer IDs as one ID per line."""
    body = "\n".join(str(item_id) for item_id in entries)
    return f"{body}\n" if trailing_newline else body


def _make_pair(
    base_id: str,
    *,
    tier: Tier,
    category: str,
    text: str,
    description_p1: str,
    description_p2: str,
) -> list[TestCase]:
    """Build Part 1 and Part 2 TestCase entries validated by both oracles."""
    exp_p1 = str(oracle_part_one(text))
    exp_p2 = str(oracle_part_two(text))
    return [
        TestCase(
            case_id=f"{base_id}_p1",
            tier=tier,
            category=category,
            part=1,
            text=text,
            expected=exp_p1,
            description=description_p1,
        ),
        TestCase(
            case_id=f"{base_id}_p2",
            tier=tier,
            category=category,
            part=2,
            text=text,
            expected=exp_p2,
            description=description_p2,
        ),
    ]


def _build_random_baseline(
    seed: int,
    *,
    distinct_count: int,
    id_low: int,
    id_high: int,
    top_counts: tuple[int, int, int],
    bottom_counts: tuple[int, int, int],
    mid_low: int,
    mid_high: int,
) -> str:
    """Generate a deterministic input with strictly unique frequency cutoffs.

    Top-3 IDs receive top_counts (all strictly above mid_high), bottom-3 IDs
    receive bottom_counts (all strictly below mid_low), and remaining IDs
    receive uniform counts in [mid_low, mid_high].
    """
    rng = random.Random(seed)
    ids = rng.sample(range(id_low, id_high + 1), distinct_count)
    freq_pairs: list[tuple[int, int]] = [
        (ids[0], top_counts[0]),
        (ids[1], top_counts[1]),
        (ids[2], top_counts[2]),
        (ids[3], bottom_counts[0]),
        (ids[4], bottom_counts[1]),
        (ids[5], bottom_counts[2]),
    ]
    for item_id in ids[6:]:
        freq_pairs.append((item_id, rng.randint(mid_low, mid_high)))
    entries = _expand_and_shuffle(freq_pairs, rng)
    return _format_lines(entries)


def _build_mixed_width_input(seed: int) -> str:
    """Generate an input mixing 1-digit through 6-digit positive IDs."""
    rng = random.Random(seed)
    ids = [
        1,
        7,
        9,
        12,
        42,
        99,
        105,
        512,
        999,
        1004,
        4096,
        9876,
        12345,
        54321,
        104857,
        654321,
    ]
    rng.shuffle(ids)
    freq_pairs: list[tuple[int, int]] = [
        (ids[0], 11),
        (ids[1], 10),
        (ids[2], 9),
        (ids[3], 1),
        (ids[4], 1),
        (ids[5], 2),
    ]
    for item_id in ids[6:]:
        freq_pairs.append((item_id, rng.randint(3, 7)))
    entries = _expand_and_shuffle(freq_pairs, rng)
    return _format_lines(entries)


def _build_zero_id_input(seed: int, *, zero_in_top: bool) -> str:
    """Generate an input where ID 0 lies in either the top-3 or bottom-3."""
    rng = random.Random(seed)
    other_ids = rng.sample(range(10, 990), 25)
    if zero_in_top:
        freq_pairs: list[tuple[int, int]] = [
            (0, 9),
            (other_ids[0], 8),
            (other_ids[1], 7),
            (other_ids[2], 1),
            (other_ids[3], 1),
            (other_ids[4], 2),
        ]
    else:
        freq_pairs = [
            (other_ids[0], 9),
            (other_ids[1], 8),
            (other_ids[2], 7),
            (0, 1),
            (other_ids[3], 2),
            (other_ids[4], 2),
        ]
    for item_id in other_ids[5:]:
        freq_pairs.append((item_id, rng.randint(3, 6)))
    entries = _expand_and_shuffle(freq_pairs, rng)
    return _format_lines(entries)


def _build_whitespace_input(seed: int) -> str:
    """Generate an input with blank lines, padding spaces, and no final NL."""
    rng = random.Random(seed)
    ids = rng.sample(range(20, 800), 18)
    freq_pairs: list[tuple[int, int]] = [
        (ids[0], 8),
        (ids[1], 7),
        (ids[2], 7),
        (ids[3], 1),
        (ids[4], 2),
        (ids[5], 2),
    ]
    for item_id in ids[6:]:
        freq_pairs.append((item_id, rng.randint(3, 6)))
    entries = _expand_and_shuffle(freq_pairs, rng)

    lines: list[str] = ["", "   "]
    for idx, item_id in enumerate(entries):
        if idx % 7 == 0:
            lines.append(f"  {item_id}")
        elif idx % 7 == 1:
            lines.append(f"{item_id}   ")
        elif idx % 7 == 2:
            lines.append(f"\t {item_id} \t")
        else:
            lines.append(str(item_id))
        if idx % 11 == 0:
            lines.append("")
    lines.append("  ")
    # Omit trailing newline to test parsers that assume a final '\n'.
    return "\n".join(lines)


def build_cases() -> list[TestCase]:
    """Build deterministic Tier 1 and Tier 2 generality test cases for Day 1.

    Returns:
        Ordered list of TestCase objects covering Tier 1 baselines and Tier 2
        spec-valid stress cases for both Part 1 and Part 2.
    """
    cases: list[TestCase] = []

    # Tier 1: Worked example from problem.txt.
    cases.extend(
        _make_pair(
            "t1_example",
            tier="tier1",
            category="example",
            text=EXAMPLE_INPUT,
            description_p1="Worked example from problem.txt (Part 1 = 186276).",
            description_p2="Worked example from problem.txt (Part 2 = 193050).",
        )
    )

    # Tier 1: Seeded baseline matching input.txt scale (500 3-digit IDs).
    baseline_1 = _build_random_baseline(
        _SEED_BASELINE_1,
        distinct_count=500,
        id_low=100,
        id_high=999,
        top_counts=(8, 7, 7),
        bottom_counts=(1, 1, 2),
        mid_low=3,
        mid_high=5,
    )
    cases.extend(
        _make_pair(
            "t1_baseline_input_shape",
            tier="tier1",
            category="baseline_random",
            text=baseline_1,
            description_p1="Seeded 500-ID 3-digit baseline matching input.txt shape.",
            description_p2="Seeded 500-ID 3-digit baseline matching input.txt shape.",
        )
    )

    # Tier 1: Medium seeded baseline with ties inside top-3 and bottom-3.
    baseline_2 = _build_random_baseline(
        _SEED_BASELINE_2,
        distinct_count=180,
        id_low=100,
        id_high=999,
        top_counts=(9, 9, 9),
        bottom_counts=(1, 1, 1),
        mid_low=2,
        mid_high=6,
    )
    cases.extend(
        _make_pair(
            "t1_baseline_internal_ties",
            tier="tier1",
            category="baseline_random",
            text=baseline_2,
            description_p1="Seeded baseline with equal counts within top 3.",
            description_p2="Seeded baseline with equal counts within bottom 3.",
        )
    )

    # Tier 1: Small seeded baseline with 2-digit IDs like the example.
    baseline_small = _build_random_baseline(
        _SEED_BASELINE_SMALL,
        distinct_count=12,
        id_low=10,
        id_high=99,
        top_counts=(8, 7, 6),
        bottom_counts=(1, 2, 2),
        mid_low=3,
        mid_high=5,
    )
    cases.extend(
        _make_pair(
            "t1_baseline_small",
            tier="tier1",
            category="baseline_small",
            text=baseline_small,
            description_p1="Small 12-ID 2-digit baseline (Part 1).",
            description_p2="Small 12-ID 2-digit baseline (Part 2).",
        )
    )

    # Tier 2: Exactly 3 distinct IDs (top-3 and bottom-3 are identical).
    exact_three_entries = _expand_and_shuffle(
        [(17, 7), (29, 4), (41, 2)],
        random.Random(_SEED_EXACT_THREE),
    )
    cases.extend(
        _make_pair(
            "t2_exact_three_distinct",
            tier="tier2",
            category="exact_three_distinct",
            text=_format_lines(exact_three_entries),
            description_p1="Exactly 3 distinct IDs where top-3 equals bottom-3.",
            description_p2="Exactly 3 distinct IDs where top-3 equals bottom-3.",
        )
    )

    # Tier 2: Exactly 4 distinct IDs (top-3 and bottom-3 overlap on 2 IDs).
    four_overlap_entries = _expand_and_shuffle(
        [(101, 9), (202, 6), (303, 4), (404, 1)],
        random.Random(_SEED_FOUR_OVERLAP),
    )
    cases.extend(
        _make_pair(
            "t2_four_distinct_overlap",
            tier="tier2",
            category="small_distinct_overlap",
            text=_format_lines(four_overlap_entries),
            description_p1="4 distinct IDs with overlap between top-3 and bottom-3.",
            description_p2="4 distinct IDs with overlap between top-3 and bottom-3.",
        )
    )

    # Tier 2: Large 9-digit IDs (breaks fixed-size ID lookup tables and int64).
    large_ids = _build_random_baseline(
        _SEED_LARGE_IDS,
        distinct_count=200,
        id_low=100_000_000,
        id_high=999_999_999,
        top_counts=(12, 11, 10),
        bottom_counts=(1, 1, 2),
        mid_low=3,
        mid_high=7,
    )
    cases.extend(
        _make_pair(
            "t2_large_ids",
            tier="tier2",
            category="large_ids",
            text=large_ids,
            description_p1="Large 9-digit IDs breaking small lookup arrays.",
            description_p2="Large 9-digit IDs breaking small lookup arrays.",
        )
    )

    # Tier 2: Mixed-width IDs from 1 to 6 digits (breaks fixed-width parsing).
    mixed_width = _build_mixed_width_input(_SEED_MIXED_WIDTH)
    cases.extend(
        _make_pair(
            "t2_mixed_width_ids",
            tier="tier2",
            category="mixed_width_ids",
            text=mixed_width,
            description_p1="Mixed 1- to 6-digit IDs breaking fixed-stride parsers.",
            description_p2="Mixed 1- to 6-digit IDs breaking fixed-stride parsers.",
        )
    )

    # Tier 2: Non-negative ID 0 in top-3 (Part 1) and in bottom-3 (Part 2).
    zero_top = _build_zero_id_input(_SEED_ZERO_ID_P1, zero_in_top=True)
    zero_bottom = _build_zero_id_input(_SEED_ZERO_ID_P2, zero_in_top=False)
    cases.append(
        TestCase(
            case_id="t2_zero_id_top_p1",
            tier="tier2",
            category="zero_id",
            part=1,
            text=zero_top,
            expected=str(oracle_part_one(zero_top)),
            description="ID 0 is among the 3 most common IDs (product is 0).",
        )
    )
    cases.append(
        TestCase(
            case_id="t2_zero_id_bottom_p2",
            tier="tier2",
            category="zero_id",
            part=2,
            text=zero_bottom,
            expected=str(oracle_part_two(zero_bottom)),
            description="ID 0 is among the 3 least common IDs (product is 0).",
        )
    )

    # Tier 2: High minimum frequency (no IDs with count 1 or 2).
    high_min_freq = _build_random_baseline(
        _SEED_HIGH_MIN_FREQ,
        distinct_count=60,
        id_low=100,
        id_high=999,
        top_counts=(95, 88, 82),
        bottom_counts=(20, 22, 24),
        mid_low=35,
        mid_high=60,
    )
    cases.extend(
        _make_pair(
            "t2_high_min_freq",
            tier="tier2",
            category="high_min_freq",
            text=high_min_freq,
            description_p1="All IDs appear >= 20 times (no rare count-1 IDs).",
            description_p2="All IDs appear >= 20 times (no rare count-1 IDs).",
        )
    )

    # Tier 2: Duplicate-heavy skewed list (>20,000 entries).
    duplicate_heavy = _build_random_baseline(
        _SEED_DUPLICATE_HEAVY,
        distinct_count=120,
        id_low=100,
        id_high=999,
        top_counts=(7000, 5000, 3500),
        bottom_counts=(1, 2, 3),
        mid_low=40,
        mid_high=100,
    )
    cases.extend(
        _make_pair(
            "t2_duplicate_heavy",
            tier="tier2",
            category="duplicate_heavy",
            text=duplicate_heavy,
            description_p1="Skewed 20k+ entry list with heavy duplicates.",
            description_p2="Skewed 20k+ entry list with heavy duplicates.",
        )
    )

    # Tier 2: Many distinct IDs (5,000 distinct IDs across 1..50,000).
    many_distinct = _build_random_baseline(
        _SEED_MANY_DISTINCT,
        distinct_count=5000,
        id_low=1,
        id_high=50_000,
        top_counts=(15, 14, 13),
        bottom_counts=(1, 1, 2),
        mid_low=3,
        mid_high=6,
    )
    cases.extend(
        _make_pair(
            "t2_many_distinct",
            tier="tier2",
            category="many_distinct",
            text=many_distinct,
            description_p1="5,000 distinct IDs up to 50,000 (20k+ total lines).",
            description_p2="5,000 distinct IDs up to 50,000 (20k+ total lines).",
        )
    )

    # Tier 2: Extra blank lines, surrounding whitespace, no trailing newline.
    whitespace_text = _build_whitespace_input(_SEED_WHITESPACE)
    cases.extend(
        _make_pair(
            "t2_whitespace_formatting",
            tier="tier2",
            category="whitespace_formatting",
            text=whitespace_text,
            description_p1="Blank lines, spaces/tabs, and no trailing newline.",
            description_p2="Blank lines, spaces/tabs, and no trailing newline.",
        )
    )

    # Tier 2: Contiguous clustered runs ordered by ascending frequency.
    clustered_pairs: list[tuple[int, int]] = [
        (311, 1),
        (523, 2),
        (739, 3),
        (101, 5),
        (211, 5),
        (419, 6),
        (617, 6),
        (821, 7),
        (919, 7),
        (149, 10),
        (257, 12),
        (367, 15),
    ]
    clustered_entries = _expand_and_shuffle(
        clustered_pairs,
        random.Random(0),
        shuffle=False,
    )
    cases.extend(
        _make_pair(
            "t2_clustered_order",
            tier="tier2",
            category="clustered_order",
            text=_format_lines(clustered_entries),
            description_p1="Contiguous runs sorted from lowest to highest count.",
            description_p2="Contiguous runs sorted from lowest to highest count.",
        )
    )

    return cases


def get_spec() -> DayAuditSpec:
    """Return the DayAuditSpec for Advent of Code 2026 Day 1."""
    return DayAuditSpec(
        day=1,
        title="Dusty Shed",
        oracle_part_one=oracle_part_one,
        oracle_part_two=oracle_part_two,
        build_cases=build_cases,
    )
