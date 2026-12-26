"""Generality audit specification for Advent of Code 2026 Day 8: Word Pass."""

from __future__ import annotations

import math
import random
import string

from scripts.generality.spec import DayAuditSpec, Part, TestCase, Tier

PART_TWO_OFFSET = 100_000_000_000_000
RNG_SEED = 20260801
LOWERCASE_ALPHABET = string.ascii_lowercase

# Worked example verbatim from 2026/day_08/problem.txt.
_WORKED_EXAMPLE = """\
Seed: abcde
Password start: 60
Password length: 8
"""


def _parse_input(text: str) -> tuple[str, int, int]:
    """Parse the seed, 1-based password start, and password length.

    Args:
        text: Raw puzzle input with Seed, Password start, and Password length
            lines.

    Returns:
        Tuple of (seed, password_start, password_length).

    Raises:
        ValueError: If any required field is missing, malformed, or out of
            range.
    """
    fields: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"Malformed input line without colon: {raw_line!r}")
        fields[key.strip().lower()] = value.strip()

    try:
        seed = fields["seed"]
        start = int(fields["password start"])
        length = int(fields["password length"])
    except KeyError as exc:
        raise ValueError(f"Missing required field: {exc}") from exc

    if not seed or not seed.isalpha():
        raise ValueError(f"Seed must be a non-empty string of letters: {seed!r}")
    if start < 1:
        raise ValueError(f"Password start must be at least 1, got {start}")
    if length < 1:
        raise ValueError(f"Password length must be at least 1, got {length}")
    return seed, start, length


def _format_input(seed: str, start: int, length: int) -> str:
    """Format seed, start, and length into standard Day 8 puzzle input text."""
    return f"Seed: {seed}\nPassword start: {start}\nPassword length: {length}\n"


def _triangular(n: int) -> int:
    """Return the nth triangular number n * (n + 1) // 2."""
    return n * (n + 1) // 2


def char_at(seed: str, pos_0based: int) -> str:
    """Return the character at a 0-based position in the extended string.

    Uses exact arbitrary-precision integer arithmetic (math.isqrt, no floats)
    to backtrack from appended reversal blocks back into the seed.

    For len(seed) >= 2, step n (1-based) copies 0-based indices [n - 1, 2n - 2]
    in reverse to destination indices [L + n*(n-1)//2, L + n*(n+1)//2 - 1].
    Since L + n*(n-1)//2 >= 2n - 1 for all n >= 1 whenever L >= 2, every step
    is strictly well-defined and the index strictly decreases to O(sqrt(pos)).

    For len(seed) == 1, step 1 produces a 2-character string and step 2 would
    need 2 characters starting at the 2nd character, so only pos_0based in
    (0, 1) is well-defined; any larger position raises ValueError.

    Args:
        seed: Non-empty starting string of letters.
        pos_0based: Non-negative 0-based index into the extended string.

    Returns:
        Single character at pos_0based.

    Raises:
        ValueError: If seed is empty, pos_0based is negative, or len(seed) == 1
            with pos_0based >= 2.
    """
    if not seed:
        raise ValueError("Seed must not be empty")
    if pos_0based < 0:
        raise ValueError(f"pos_0based must be non-negative, got {pos_0based}")

    base = len(seed)
    if base == 1 and pos_0based >= 2:
        raise ValueError(
            f"Position {pos_0based} is undefined for a length-1 seed "
            "(only 0-based positions 0 and 1 are valid)"
        )

    pos = pos_0based
    while pos >= base:
        dist = pos - base
        # Solve n*(n-1)//2 <= dist < n*(n+1)//2 exactly in integers:
        # (2n - 1)^2 <= 8*dist + 1 < (2n + 1)^2, so n = (isqrt(...) + 1) // 2.
        step = (math.isqrt(8 * dist + 1) + 1) // 2
        offset = dist - step * (step - 1) // 2
        pos = 2 * step - 2 - offset
    return seed[pos]


def _extract_password(seed: str, start_1based: int, length: int) -> str:
    """Extract length characters starting at a 1-based position."""
    first = start_1based - 1
    return "".join(char_at(seed, first + i) for i in range(length))


def oracle_part_one(text: str) -> str:
    """Compute the Part 1 password from raw Day 8 puzzle input.

    Args:
        text: Raw puzzle input text.

    Returns:
        Extracted password string.
    """
    seed, start, length = _parse_input(text)
    return _extract_password(seed, start, length)


def oracle_part_two(text: str) -> str:
    """Compute the Part 2 password after adding PART_TWO_OFFSET to start.

    Args:
        text: Raw puzzle input text.

    Returns:
        Extracted password string for Part 2.
    """
    seed, start, length = _parse_input(text)
    return _extract_password(seed, start + PART_TWO_OFFSET, length)


def _deep_chain_pos(seed_len: int, hops: int, target_index: int = 0) -> int:
    """Construct a 0-based position requiring exactly hops backtracking steps.

    Inverts the reversal mapping greedily using offset 0 (for even indices) or
    offset 1 (for odd indices), producing positions at or next to the start of
    a block whose backtracking chain descends through hops nested reversals to
    target_index.

    Args:
        seed_len: Length of the seed (must be at least 2).
        hops: Number of backtracking hops to construct (must be at least 1).
        target_index: Final 0-based seed index reached after hops steps.

    Returns:
        0-based index whose backtracking path takes exactly hops steps.

    Raises:
        ValueError: If arguments are outside their valid ranges.
    """
    if seed_len < 2:
        raise ValueError(f"seed_len must be at least 2, got {seed_len}")
    if hops < 1:
        raise ValueError(f"hops must be at least 1, got {hops}")
    if not (0 <= target_index < seed_len):
        raise ValueError(
            f"target_index {target_index} out of range for seed_len {seed_len}"
        )

    pos = target_index
    for _ in range(hops):
        if pos % 2 == 0:
            offset = 0
            step = (pos + 2) // 2
        else:
            offset = 1
            step = (pos + 3) // 2
        pos = seed_len + step * (step - 1) // 2 + offset
    return pos


def _random_seed(rng: random.Random, length: int) -> str:
    """Generate a deterministic lowercase letter seed of the given length."""
    return "".join(rng.choice(LOWERCASE_ALPHABET) for _ in range(length))


def _append_case(
    cases: list[TestCase],
    *,
    case_id: str,
    tier: Tier,
    category: str,
    part: Part,
    text: str,
    description: str,
    expected: str | None = None,
) -> None:
    """Append one TestCase, deriving expected from the oracle if omitted."""
    if expected is None:
        oracle = oracle_part_one if part == 1 else oracle_part_two
        expected = oracle(text)
    cases.append(
        TestCase(
            case_id=case_id,
            tier=tier,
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
    tier: Tier,
    category: str,
    text: str,
    description: str,
    p2_description: str | None = None,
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
        description=f"{p2_description or description} (Part 2).",
    )


def build_cases() -> list[TestCase]:
    """Build deterministic Tier 1 and Tier 2 generality cases for Day 8.

    Returns:
        Ordered list of TestCase instances covering both worked examples from
        problem.txt, seeded input-shaped cases, and Tier 2 spec stress cases.
    """
    rng = random.Random(RNG_SEED)
    cases: list[TestCase] = []

    # Tier 1: both worked examples from 2026/day_08/problem.txt.
    _append_case(
        cases,
        case_id="t1_example_p1",
        tier="tier1",
        category="worked_example",
        part=1,
        text=_WORKED_EXAMPLE,
        expected="dceacbed",
        description="Part 1 worked example from problem.txt.",
    )
    _append_case(
        cases,
        case_id="t1_example_p2",
        tier="tier1",
        category="worked_example",
        part=2,
        text=_WORKED_EXAMPLE,
        expected="edebcaac",
        description="Part 2 worked example from problem.txt.",
    )

    # Tier 1: seeded standard inputs matching input.txt shape (seed len 6-10,
    # moderate starts, password lengths 8-20).
    standard_specs = (
        ("t1_std_len6_short", 6, 420, 8),
        ("t1_std_len8_input_shape", 8, 1267, 16),
        ("t1_std_len9_mid", 9, 3141, 14),
        ("t1_std_len10_long", 10, 4890, 20),
    )
    for prefix, seed_len, start, pw_len in standard_specs:
        seed = _random_seed(rng, seed_len)
        _append_both_parts(
            cases,
            prefix=prefix,
            tier="tier1",
            category="standard_seeded",
            text=_format_input(seed, start, pw_len),
            description=(
                f"Seeded input-shaped case (seed len {seed_len}, "
                f"start {start}, length {pw_len})"
            ),
        )

    # Tier 2: Password start = 1 (reading right from the first seed letter).
    _append_both_parts(
        cases,
        prefix="t2_start_one_exact_seed",
        tier="tier2",
        category="start_at_one",
        text=_format_input("abcdefgh", 1, 8),
        description="Start at 1 reading the exact seed length",
        p2_description=(
            "Same start=1, length=8 input shifted by +10**14 into block 14_142_136"
        ),
    )
    _append_both_parts(
        cases,
        prefix="t2_start_one_past_seed",
        tier="tier2",
        category="start_at_one",
        text=_format_input("abcde", 1, 15),
        description="Start at 1 spanning past seed into multiple blocks",
        p2_description=(
            "Same start=1, length=15 input shifted by +10**14 into block 14_142_136"
        ),
    )

    # Tier 2: start inside seed spanning across the seed-to-block-1 boundary.
    _append_both_parts(
        cases,
        prefix="t2_inside_seed_spanning_boundary",
        tier="tier2",
        category="seed_boundary_span",
        text=_format_input("qwertyui", 5, 10),
        description="Start inside seed spanning across seed-to-block-1 boundary",
        p2_description=(
            "Same start=5, length=10 input shifted by +10**14 into block 14_142_136"
        ),
    )
    _append_both_parts(
        cases,
        prefix="t2_last_seed_char_spanning",
        tier="tier2",
        category="seed_boundary_span",
        text=_format_input("mnopqrst", 8, 9),
        description="Start on last seed char spanning into blocks 1 through 4",
        p2_description=(
            "Same start=8, length=9 input shifted by +10**14 into block 14_142_136"
        ),
    )

    # Tier 2: spanning multiple appended block boundaries (k -> k+1).
    # For seed len 8: block 4 ends at 8+10=18, block 5 ends at 23, block 6 at
    # 29, block 7 at 36.
    _append_both_parts(
        cases,
        prefix="t2_multi_block_small_k",
        tier="tier2",
        category="block_boundary_span",
        text=_format_input("abcdefgh", 18, 20),
        description="Spans block boundaries 4->5, 5->6, 6->7, and 7->8",
        p2_description=(
            "Same start=18, length=20 input shifted by +10**14 into block 14_142_136"
        ),
    )
    # Block 100 ends at 8 + 100*101//2 = 5058.
    _append_both_parts(
        cases,
        prefix="t2_block_100_to_101",
        tier="tier2",
        category="block_boundary_span",
        text=_format_input("hxkqvzpm", 5055, 12),
        description="Straddles exact k=100 to k=101 triangular boundary",
        p2_description=(
            "Same start=5055, length=12 input shifted by +10**14 into block 14_142_136"
        ),
    )
    # Part 2 exact triangular boundary: for L=8, k=14_142_136 has
    # T(k) = 100_000_012_392_316, so 1-based end of block k is L + T(k).
    k_p2 = 14_142_136
    p2_boundary_start = 8 + _triangular(k_p2) - PART_TWO_OFFSET - 4
    _append_case(
        cases,
        case_id="t2_p2_exact_triangular_boundary_p2",
        tier="tier2",
        category="block_boundary_span",
        part=2,
        text=_format_input("swbchgpd", p2_boundary_start, 10),
        description="Part 2 straddles exact k=14142136 to k=14142137 block boundary.",
    )

    # Tier 2: password length strictly larger than len(seed).
    _append_both_parts(
        cases,
        prefix="t2_long_pw_len5_pw40",
        tier="tier2",
        category="length_exceeds_seed",
        text=_format_input("abcde", 10, 40),
        description="Password length 40 strictly exceeding seed length 5",
    )
    _append_both_parts(
        cases,
        prefix="t2_long_pw_len3_pw60",
        tier="tier2",
        category="length_exceeds_seed",
        text=_format_input("xyz", 200, 60),
        description="Password length 60 strictly exceeding seed length 3",
    )

    # Tier 2: password length = 1 at exact boundary indices.
    # Last seed char (index 6, 1-based).
    _append_both_parts(
        cases,
        prefix="t2_len1_last_seed_char",
        tier="tier2",
        category="single_char_boundary",
        text=_format_input("abcdef", 6, 1),
        description="Single-char extraction at exact last seed character",
        p2_description=(
            "Same single-char start=6 input shifted by +10**14 into block 14_142_136"
        ),
    )
    # Exact first char (offset=0) of block 50 for seed len 6: 6 + T(49) + 1.
    _append_both_parts(
        cases,
        prefix="t2_len1_block50_first",
        tier="tier2",
        category="single_char_boundary",
        text=_format_input("abcdef", 6 + _triangular(49) + 1, 1),
        description="Single-char extraction at exact first char of block 50",
        p2_description=(
            "Same single-char start=1232 input shifted by +10**14 into block 14_142_136"
        ),
    )
    # Exact last char (offset=49) of block 50 for seed len 6: 6 + T(50).
    _append_both_parts(
        cases,
        prefix="t2_len1_block50_last",
        tier="tier2",
        category="single_char_boundary",
        text=_format_input("abcdef", 6 + _triangular(50), 1),
        description="Single-char extraction at exact last char of block 50",
        p2_description=(
            "Same single-char start=1281 input shifted by +10**14 into block 14_142_136"
        ),
    )
    # Part 2 single-char exact offset=0 and offset=k-1 at k=14_142_136/137.
    _append_case(
        cases,
        case_id="t2_len1_p2_block_last_p2",
        tier="tier2",
        category="single_char_boundary",
        part=2,
        text=_format_input("abcdef", 6 + _triangular(k_p2) - PART_TWO_OFFSET, 1),
        description="Part 2 single char at exact last index of block 14142136.",
    )
    _append_case(
        cases,
        case_id="t2_len1_p2_block_first_p2",
        tier="tier2",
        category="single_char_boundary",
        part=2,
        text=_format_input("abcdef", 6 + _triangular(k_p2) + 1 - PART_TWO_OFFSET, 1),
        description="Part 2 single char at exact first index of block 14142137.",
    )

    # Tier 2: very small seeds (len=1, len=2) and long seed (len=26).
    # For len=1, step 1 produces length 2; step 2 would ask for 2 letters from
    # the 2nd letter of a 2-letter string, so only positions 1..2 are valid
    # under problem.txt (Part 1 only).
    _append_case(
        cases,
        case_id="t2_seed_len1_pos1_p1",
        tier="tier2",
        category="extreme_seed_length",
        part=1,
        text=_format_input("z", 1, 1),
        description="Length-1 seed reading position 1 (0 extension steps).",
    )
    _append_case(
        cases,
        case_id="t2_seed_len1_span2_p1",
        tier="tier2",
        category="extreme_seed_length",
        part=1,
        text=_format_input("z", 1, 2),
        description="Length-1 seed reading positions 1..2 (1 extension step).",
    )
    _append_case(
        cases,
        case_id="t2_seed_len1_pos2_p1",
        tier="tier2",
        category="extreme_seed_length",
        part=1,
        text=_format_input("z", 2, 1),
        description="Length-1 seed reading position 2 (1 extension step).",
    )
    _append_both_parts(
        cases,
        prefix="t2_seed_len2_small",
        tier="tier2",
        category="extreme_seed_length",
        text=_format_input("ab", 1, 20),
        description="Length-2 seed starting at 1 with length 20",
    )
    _append_both_parts(
        cases,
        prefix="t2_seed_len2_mid",
        tier="tier2",
        category="extreme_seed_length",
        text=_format_input("xy", 1000, 16),
        description="Length-2 seed at moderate start 1000",
    )
    _append_both_parts(
        cases,
        prefix="t2_seed_len26_alpha",
        tier="tier2",
        category="extreme_seed_length",
        text=_format_input(LOWERCASE_ALPHABET, 1000, 26),
        description="Length-26 full-alphabet seed at start 1000",
    )
    _append_both_parts(
        cases,
        prefix="t2_seed_len26_boundary",
        tier="tier2",
        category="extreme_seed_length",
        text=_format_input(LOWERCASE_ALPHABET[::-1], 20, 30),
        description="Length-26 reversed-alphabet seed spanning seed boundary",
        p2_description=(
            "Same length-26 reversed-alphabet start=20, length=30 input "
            "shifted by +10**14 into block 14_142_136"
        ),
    )

    # Tier 2: huge Password start past 2**53 and 2**64.
    _append_both_parts(
        cases,
        prefix="t2_huge_start_1e18",
        tier="tier2",
        category="huge_start",
        text=_format_input("abcdefgh", 10**18 + 7, 12),
        description="Huge start 10**18 + 7 (past 2**53 float64 precision)",
    )
    # Exact triangular boundary past 2**53: k = 10**9 -> T(k) ~ 5e17, where
    # float(8*(T(k)-1) + 1) rounds up and math.sqrt gives k+1 instead of k.
    k_float_trap = 10**9
    float_trap_p1_start = 8 + _triangular(k_float_trap) - 2
    _append_case(
        cases,
        case_id="t2_huge_float_sqrt_trap_p1",
        tier="tier2",
        category="huge_start",
        part=1,
        text=_format_input("abcdefgh", float_trap_p1_start, 6),
        description=(
            "Part 1 straddling k=10**9 triangular boundary (float64 sqrt trap)."
        ),
    )
    _append_case(
        cases,
        case_id="t2_huge_float_sqrt_trap_p2",
        tier="tier2",
        category="huge_start",
        part=2,
        text=_format_input("abcdefgh", float_trap_p1_start - PART_TWO_OFFSET, 6),
        description=(
            "Part 2 straddling k=10**9 triangular boundary (float64 sqrt trap)."
        ),
    )
    _append_both_parts(
        cases,
        prefix="t2_huge_start_2p64",
        tier="tier2",
        category="huge_start",
        text=_format_input("jklmnopq", 2**64 + 12345, 12),
        description="Huge start 2**64 + 12345 (past 64-bit unsigned integer)",
    )
    _append_both_parts(
        cases,
        prefix="t2_huge_start_1e30",
        tier="tier2",
        category="huge_start",
        text=_format_input("rstuvwxy", 10**30 + 12345, 16),
        description="Huge start 10**30 + 12345 (arbitrary-precision stress)",
    )

    # Tier 2: deep nested reversal chains hitting positions at or next to the
    # start of a block on every hop.
    # For seed len 2: 9 hops -> 0-based 93530 (moderate start, fits simulation
    # too); 11 hops -> 0-based 149_469_421_231_123_503 (past 2**53).
    chain_len2_9 = _deep_chain_pos(2, 9, target_index=0) + 1
    _append_case(
        cases,
        case_id="t2_deep_chain_len2_9hops_p1",
        tier="tier2",
        category="deep_reversal_chain",
        part=1,
        text=_format_input("ab", chain_len2_9 - 1, 5),
        description="9-hop nested reversal chain on length-2 seed (Part 1).",
    )
    chain_len2_11 = _deep_chain_pos(2, 11, target_index=0) + 1
    _append_case(
        cases,
        case_id="t2_deep_chain_len2_11hops_p1",
        tier="tier2",
        category="deep_reversal_chain",
        part=1,
        text=_format_input("ab", chain_len2_11 - 1, 5),
        description="11-hop nested reversal chain on length-2 seed (Part 1).",
    )
    _append_case(
        cases,
        case_id="t2_deep_chain_len2_11hops_p2",
        tier="tier2",
        category="deep_reversal_chain",
        part=2,
        text=_format_input("ab", chain_len2_11 - PART_TWO_OFFSET - 1, 5),
        description="11-hop nested reversal chain on length-2 seed (Part 2).",
    )
    # For seed len 8: 7 hops -> 0-based 250_538_102_163_555 (~2.5e14).
    chain_len8_7 = _deep_chain_pos(8, 7, target_index=0) + 1
    _append_case(
        cases,
        case_id="t2_deep_chain_len8_7hops_p2",
        tier="tier2",
        category="deep_reversal_chain",
        part=2,
        text=_format_input("abcdefgh", chain_len8_7 - PART_TWO_OFFSET - 1, 5),
        description="7-hop nested reversal chain on length-8 seed (Part 2).",
    )

    return cases


def get_spec() -> DayAuditSpec:
    """Return the Day 8 generality audit specification."""
    return DayAuditSpec(
        day=8,
        title="Word Pass",
        oracle_part_one=oracle_part_one,
        oracle_part_two=oracle_part_two,
        build_cases=build_cases,
    )
