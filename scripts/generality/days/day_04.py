"""Generality audit spec for Advent of Code 2026 Day 4: Perilous Pier."""

from __future__ import annotations

import random

from scripts.generality.spec import DayAuditSpec, TestCase, Tier

COLORS = "roygbv"
SEED = 20260404

PART1_EXAMPLE = "rgbrgbrgbr\n?rv\no??v???y\n??bg?v??\n??b?????\n???"

PART2_EXAMPLE = (
    "rro??\n"
    "?g\n"
    "?g???\n"
    "??r?????\n"
    "??g?\n"
    "??\n"
    "yy?v?o\n"
    "???v\n"
    "b?g??\n"
    "?y??v?or\n"
    "????r?o\n"
    "??\n"
    "?????\n"
    "?r??v?r"
)


def _min_period(barcode: str) -> int:
    """Return the shortest repeating instruction length for one barcode.

    A candidate period p is valid when every residue class i % p contains at
    most one distinct known color letter (ignoring '?' wildcards).

    Args:
        barcode: Non-empty string of color letters and '?' wildcards.

    Returns:
        Smallest positive integer period matching all known positions.

    Raises:
        ValueError: If barcode is empty.
    """
    length = len(barcode)
    if length == 0:
        raise ValueError("Barcode must not be empty")

    known = [(idx, ch) for idx, ch in enumerate(barcode) if ch != "?"]
    if not known:
        return 1

    for period in range(1, length + 1):
        seen: dict[int, str] = {}
        for idx, ch in known:
            rem = idx % period
            prev = seen.get(rem)
            if prev is None:
                seen[rem] = ch
            elif prev != ch:
                break
        else:
            return period
    return length


def oracle_part_one(text: str) -> int:
    """Compute Part 1 total minimum instruction lengths across non-empty lines.

    Args:
        text: Raw puzzle input containing one barcode per non-empty line.

    Returns:
        Sum of minimum repeating instruction lengths over all non-empty lines.
    """
    return sum(_min_period(line.strip()) for line in text.splitlines() if line.strip())


def oracle_part_two(text: str) -> int:
    """Compute Part 2 minimum instruction length after stripping whitespace.

    Args:
        text: Raw puzzle input representing one barcode split by whitespace.

    Returns:
        Minimum repeating instruction length of the concatenated barcode.
    """
    combined = "".join(text.split())
    return _min_period(combined)


def _split_into_lines(
    barcode: str,
    rng: random.Random,
    *,
    min_len: int = 2,
    max_len: int = 8,
) -> str:
    """Split a barcode into newline-separated chunks with random lengths.

    Args:
        barcode: Complete barcode string to wrap across lines.
        rng: Seeded random generator.
        min_len: Minimum chunk length (tail chunk may be shorter).
        max_len: Maximum chunk length.

    Returns:
        Newline-delimited text with a trailing newline.
    """
    lines: list[str] = []
    pos = 0
    total = len(barcode)
    while pos < total:
        remaining = total - pos
        if remaining <= max_len:
            lines.append(barcode[pos:])
            break
        upper = min(max_len, remaining - min_len)
        width = rng.randint(min_len, max(min_len, upper))
        lines.append(barcode[pos : pos + width])
        pos += width
    return "\n".join(lines) + "\n"


def _make_damaged_periodic(
    rng: random.Random,
    *,
    total_len: int,
    base_period: int,
    wildcard_prob: float,
) -> str:
    """Generate a damaged barcode from a random repeating base pattern.

    Args:
        rng: Seeded random generator.
        total_len: Total length of the resulting barcode.
        base_period: Length of the underlying repeating color sequence.
        wildcard_prob: Probability of masking each character to '?'.

    Returns:
        Damaged barcode string of length total_len.
    """
    pattern = [rng.choice(COLORS) for _ in range(base_period)]
    chars = [
        "?" if rng.random() < wildcard_prob else pattern[i % base_period]
        for i in range(total_len)
    ]
    return "".join(chars)


def _make_part1_case(
    case_id: str,
    tier: Tier,
    category: str,
    text: str,
    description: str,
) -> TestCase:
    """Build a Part 1 TestCase with oracle-derived expected answer."""
    expected = str(oracle_part_one(text))
    return TestCase(
        case_id=case_id,
        tier=tier,
        category=category,
        part=1,
        text=text,
        expected=expected,
        description=description,
    )


def _make_part2_case(
    case_id: str,
    tier: Tier,
    category: str,
    text: str,
    description: str,
) -> TestCase:
    """Build a Part 2 TestCase with oracle-derived expected answer."""
    expected = str(oracle_part_two(text))
    return TestCase(
        case_id=case_id,
        tier=tier,
        category=category,
        part=2,
        text=text,
        expected=expected,
        description=description,
    )


def build_cases() -> list[TestCase]:
    """Build deterministic Tier 1 and Tier 2 generality test cases for Day 4.

    Returns:
        Ordered list of TestCase instances covering worked examples, seeded
        input-shaped workloads, and valid-spec stress cases.
    """
    rng = random.Random(SEED)
    cases: list[TestCase] = []

    # Tier 1: both worked examples from problem.txt.
    cases.append(
        TestCase(
            case_id="t1_p1_example",
            tier="tier1",
            category="worked_example",
            part=1,
            text=PART1_EXAMPLE + "\n",
            expected="16",
            description="Part 1 worked example from problem.txt.",
        )
    )
    cases.append(
        TestCase(
            case_id="t1_p2_example",
            tier="tier1",
            category="worked_example",
            part=2,
            text=PART2_EXAMPLE + "\n",
            expected="16",
            description="Part 2 worked example from problem.txt.",
        )
    )

    # Tier 1: seeded random damaged barcodes matching input.txt shape
    # (line lengths 2..8, ~67% '?' wildcards, 6 colors).
    for label, total_len, base_period in (
        ("small", 300, 29),
        ("medium", 1500, 79),
        ("large", 4800, 211),
    ):
        raw = _make_damaged_periodic(
            rng, total_len=total_len, base_period=base_period, wildcard_prob=0.67
        )
        doc = _split_into_lines(raw, rng, min_len=2, max_len=8)
        cases.append(
            _make_part1_case(
                f"t1_p1_random_{label}",
                "tier1",
                "random_input_shape",
                doc,
                f"Seeded {label} input-shaped barcodes (lines len 2..8, ~67% '?').",
            )
        )

    for label, total_len, base_period in (
        ("small", 400, 37),
        ("medium", 1800, 197),
        ("large", 5000, 431),
    ):
        raw = _make_damaged_periodic(
            rng, total_len=total_len, base_period=base_period, wildcard_prob=0.67
        )
        doc = _split_into_lines(raw, rng, min_len=2, max_len=8)
        cases.append(
            _make_part2_case(
                f"t1_p2_random_{label}",
                "tier1",
                "random_input_shape",
                doc,
                f"Seeded {label} Part 2 barcode (len={total_len}, base_period={base_period}).",
            )
        )

    # Tier 2: all-'?' barcodes (answer 1 per barcode).
    all_q_p1 = "\n".join(["?", "??", "?????", "?" * 17, "?" * 64]) + "\n"
    cases.append(
        _make_part1_case(
            "t2_p1_all_wildcards",
            "tier2",
            "all_wildcards",
            all_q_p1,
            "Part 1 lines composed entirely of '?' wildcards.",
        )
    )
    all_q_p2 = _split_into_lines("?" * 250, rng, min_len=1, max_len=15)
    cases.append(
        _make_part2_case(
            "t2_p2_all_wildcards",
            "tier2",
            "all_wildcards",
            all_q_p2,
            "Part 2 barcode composed entirely of '?' wildcards (answer 1).",
        )
    )

    # Tier 2: single-character barcodes ('r' and '?').
    cases.append(
        _make_part1_case(
            "t2_p1_single_char_known",
            "tier2",
            "single_char",
            "r\n",
            "Part 1 single one-character known barcode.",
        )
    )
    cases.append(
        _make_part1_case(
            "t2_p1_single_char_wildcard",
            "tier2",
            "single_char",
            "?\n",
            "Part 1 single one-character wildcard barcode.",
        )
    )
    cases.append(
        _make_part1_case(
            "t2_p1_single_char_all_symbols",
            "tier2",
            "single_char",
            "\n".join(list(COLORS) + ["?"]) + "\n",
            "Part 1 list of one-character barcodes covering all 6 colors and '?'.",
        )
    )
    cases.append(
        _make_part2_case(
            "t2_p2_single_char_known",
            "tier2",
            "single_char",
            "r\n",
            "Part 2 single one-character known barcode.",
        )
    )
    cases.append(
        _make_part2_case(
            "t2_p2_single_char_wildcard",
            "tier2",
            "single_char",
            "?\n",
            "Part 2 single one-character wildcard barcode.",
        )
    )

    # Tier 2: single known color scattered among wildcards (minimal period 1).
    const_p1 = (
        "\n".join(
            [
                "??b?????",
                "v" * 25,
                "?" * 10 + "y" + "?" * 15 + "y" + "?" * 9,
            ]
        )
        + "\n"
    )
    cases.append(
        _make_part1_case(
            "t2_p1_constant_color",
            "tier2",
            "constant_color",
            const_p1,
            "Part 1 barcodes whose known letters are all identical (period 1).",
        )
    )
    const_p2_raw = "".join("g" if rng.random() < 0.25 else "?" for _ in range(220))
    const_p2 = _split_into_lines(const_p2_raw, rng, min_len=2, max_len=12)
    cases.append(
        _make_part2_case(
            "t2_p2_constant_color",
            "tier2",
            "constant_color",
            const_p2,
            "Part 2 barcode with only one distinct known color (period 1).",
        )
    )

    # Tier 2: completely intact barcodes with zero '?' characters.
    intact_p1_base = "rogybvrygob"  # Length 11, minimal period 11.
    intact_p1 = (
        "\n".join(
            [
                "oooooo",
                "roygbvroygbv",
                "rgbrgbrgbr",
                "rgbvy" * 3 + "rgb",
                (intact_p1_base * 4)[:41],
            ]
        )
        + "\n"
    )
    cases.append(
        _make_part1_case(
            "t2_p1_no_wildcards",
            "tier2",
            "no_wildcards",
            intact_p1,
            "Part 1 completely intact barcodes with no '?' characters.",
        )
    )
    intact_p2_pattern = "".join(rng.choice(COLORS) for _ in range(31))
    intact_p2_raw = (intact_p2_pattern * 8)[:220]
    intact_p2 = _split_into_lines(intact_p2_raw, rng, min_len=3, max_len=19)
    cases.append(
        _make_part2_case(
            "t2_p2_no_wildcards",
            "tier2",
            "no_wildcards",
            intact_p2,
            "Part 2 completely intact barcode with zero '?' characters.",
        )
    )

    # Tier 2: minimal period equals full barcode length.
    full_p1 = (
        "\n".join(
            [
                "rrrrrrro",
                "orrrrrrrrrrr",
                "ooo???rrr",
                "b" * 20 + "?" * 20 + "v" * 20,
                "y" * 30 + "g",
            ]
        )
        + "\n"
    )
    cases.append(
        _make_part1_case(
            "t2_p1_full_length_period",
            "tier2",
            "full_length_period",
            full_p1,
            "Part 1 barcodes whose minimal period equals their full length.",
        )
    )
    full_p2_intact = _split_into_lines("r" * 250 + "o", rng, min_len=3, max_len=13)
    cases.append(
        _make_part2_case(
            "t2_p2_full_length_period",
            "tier2",
            "full_length_period",
            full_p2_intact,
            "Part 2 intact barcode whose minimal period equals full length (251).",
        )
    )
    full_p2_damaged = _split_into_lines(
        "o" * 60 + "?" * 60 + "r" * 60, rng, min_len=2, max_len=11
    )
    cases.append(
        _make_part2_case(
            "t2_p2_full_length_period_damaged",
            "tier2",
            "full_length_period",
            full_p2_damaged,
            "Part 2 damaged barcode with wildcards whose minimal period equals length (180).",
        )
    )

    # Tier 2: minimal period does not divide barcode length (prime lengths).
    non_div_p1 = (
        "\n".join(
            [
                "rgbrgbr",
                "o??v???y",
                "rogy?rogy?r",
                "r?g?b?r?g?b?r?g?b",
                _make_damaged_periodic(
                    rng, total_len=37, base_period=11, wildcard_prob=0.35
                ),
            ]
        )
        + "\n"
    )
    cases.append(
        _make_part1_case(
            "t2_p1_non_dividing_period",
            "tier2",
            "non_dividing_period",
            non_div_p1,
            "Part 1 barcodes where minimal period does not divide length.",
        )
    )
    non_div_p2_raw = _make_damaged_periodic(
        rng, total_len=257, base_period=37, wildcard_prob=0.45
    )
    non_div_p2 = _split_into_lines(non_div_p2_raw, rng, min_len=3, max_len=14)
    cases.append(
        _make_part2_case(
            "t2_p2_non_dividing_period",
            "tier2",
            "non_dividing_period",
            non_div_p2,
            "Part 2 prime-length (257) barcode where minimal period does not divide length.",
        )
    )

    # Tier 2: minimal period strictly greater than len // 2.
    past_half_p1 = (
        "\n".join(
            [
                "r?o",
                "r?????o",
                "o" + "r" * 11 + "????",
                "v" + "y" * 28 + "?" * 11,
                "g" + "b" * 62 + "?" * 26,
            ]
        )
        + "\n"
    )
    cases.append(
        _make_part1_case(
            "t2_p1_period_past_half",
            "tier2",
            "period_past_half",
            past_half_p1,
            "Part 1 barcodes forcing minimal periods strictly greater than len // 2.",
        )
    )
    cases.append(
        _make_part2_case(
            "t2_p2_period_past_half_two_letters",
            "tier2",
            "period_past_half",
            "r\n?\n?\n?\n?\n?\no\n",
            "Part 2 barcode with two distant known letters forcing period 4 > 7 // 2.",
        )
    )
    past_half_p2_raw = "o" + "r" * 210 + "?" * 90
    past_half_p2 = _split_into_lines(past_half_p2_raw, rng, min_len=4, max_len=17)
    cases.append(
        _make_part2_case(
            "t2_p2_period_past_half_large",
            "tier2",
            "period_past_half",
            past_half_p2,
            "Part 2 barcode of length 301 forcing minimal period 211 > len // 2.",
        )
    )

    # Tier 2: Part 2 whitespace splitting (blank lines and extra spaces).
    ws_base = _make_damaged_periodic(
        rng, total_len=240, base_period=23, wildcard_prob=0.55
    )
    ws_chunks = _split_into_lines(ws_base, rng, min_len=2, max_len=9).splitlines()
    blank_lines_parts: list[str] = [""]
    for idx, chunk in enumerate(ws_chunks):
        blank_lines_parts.append(chunk)
        if idx % 3 == 0:
            blank_lines_parts.append("")
        if idx % 7 == 0:
            blank_lines_parts.append("")
    blank_lines_doc = "\n".join(blank_lines_parts) + "\n\n"
    cases.append(
        _make_part2_case(
            "t2_p2_blank_lines",
            "tier2",
            "whitespace_splitting",
            blank_lines_doc,
            "Part 2 barcode with leading, trailing, and interior blank lines.",
        )
    )

    spaced_lines: list[str] = ["   "]
    for idx, chunk in enumerate(ws_chunks):
        if len(chunk) >= 4:
            split_at = len(chunk) // 2
            line = f"  {chunk[:split_at]}   {chunk[split_at:]}  "
        else:
            line = f" {chunk} "
        spaced_lines.append(line)
        if idx % 4 == 1:
            spaced_lines.append("")
    spaced_doc = "\n".join(spaced_lines) + "\n"
    cases.append(
        _make_part2_case(
            "t2_p2_extra_spaces",
            "tier2",
            "whitespace_splitting",
            spaced_doc,
            "Part 2 barcode with extra spaces and blank lines splitting chunks mid-period.",
        )
    )

    # Tier 2: wildcard-bridged conflicts (only non-adjacent multiples of p
    # conflict, catching solvers that only compare i against i + p).
    bridged_p1 = (
        "\n".join(
            [
                "r" + "?" * 5 + "o",  # Distance 6 forces period 4.
                "r" + "?" * 11 + "o",  # Distance 12 forces period 5.
                "g" + "?" * 59 + "b" + "?" * 5,  # Distance 60 forces period 7.
            ]
        )
        + "\n"
    )
    cases.append(
        _make_part1_case(
            "t2_p1_wildcard_bridged_conflict",
            "tier2",
            "wildcard_bridged_conflict",
            bridged_p1,
            "Part 1 barcodes where conflicts only appear across multiple periods.",
        )
    )
    bridged_p2 = _split_into_lines(
        "y" + "?" * 419 + "v" + "?" * 30, rng, min_len=5, max_len=20
    )
    cases.append(
        _make_part2_case(
            "t2_p2_wildcard_bridged_conflict",
            "tier2",
            "wildcard_bridged_conflict",
            bridged_p2,
            "Part 2 barcode with two known colors 420 apart (period 8 via LCM).",
        )
    )

    # Tier 2: all-6-color stress barcodes.
    six_p1 = (
        "\n".join(
            [
                "roygbv" * 3,
                "roygbvroygb",
                "r?y?b?r?y?b?o?g?v?o?g?v?",
                "roygbv" + "??" + "vbgoyr" + "roygbv" + "??" + "vbgoyr",
                _make_damaged_periodic(
                    rng, total_len=54, base_period=18, wildcard_prob=0.35
                ),
            ]
        )
        + "\n"
    )
    cases.append(
        _make_part1_case(
            "t2_p1_all_six_colors",
            "tier2",
            "all_six_colors",
            six_p1,
            "Part 1 stress barcodes exercising all six colors (r, o, y, g, b, v).",
        )
    )
    # Build a 42-char base guaranteed to contain all 6 colors multiple times.
    six_p2_pattern = list(COLORS * 7)
    rng.shuffle(six_p2_pattern)
    six_p2_raw = "".join(
        "?" if rng.random() < 0.45 else six_p2_pattern[i % 42] for i in range(600)
    )
    six_p2 = _split_into_lines(six_p2_raw, rng, min_len=1, max_len=25)
    cases.append(
        _make_part2_case(
            "t2_p2_all_six_colors",
            "tier2",
            "all_six_colors",
            six_p2,
            "Part 2 stress barcode exercising all six colors across variable line lengths.",
        )
    )

    return cases


def get_spec() -> DayAuditSpec:
    """Return the Day 4 (Perilous Pier) generality audit specification."""
    return DayAuditSpec(
        day=4,
        title="Perilous Pier",
        oracle_part_one=oracle_part_one,
        oracle_part_two=oracle_part_two,
        build_cases=build_cases,
    )
