"""Generality audit spec for Advent of Code 2026 Day 5: Rhythmic Factory."""

from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass
from typing import Literal

from scripts.generality.spec import (
    DayAuditSpec,
    Part,
    TestCase,
    Tier,
    normalize_answer,
)

# Worked example verbatim from 2026/day_05/problem.txt.
_EX_WORKED = "[9] [*9] [/2] [1->9] [oct] [bksp]\n"

MAX_DISPLAY = 9999
PART_ONE_MAX_PRESSES = 3

_ButtonKind = Literal["append", "mul", "div", "replace", "oct", "bksp"]


@dataclass(frozen=True, slots=True)
class _Button:
    """Parsed representation of one fancy microwave button."""

    kind: _ButtonKind
    int_arg: int = 0
    src: str = ""
    dst: str = ""


def _parse_non_negative_digits(raw: str, token: str) -> str:
    """Validate that raw is a non-empty ASCII decimal digit string.

    Args:
        raw: Substring extracted from a button token.
        token: Full original button token for error reporting.

    Returns:
        The validated digit string.

    Raises:
        ValueError: If raw is empty or contains non-ASCII-digit characters.
    """
    if not raw or not (raw.isascii() and raw.isdigit()):
        raise ValueError(f"Invalid numeric operand {raw!r} in button {token!r}")
    return raw


def _parse_buttons(text: str) -> tuple[_Button, ...]:
    """Parse whitespace-separated microwave button tokens from puzzle input.

    Args:
        text: Raw puzzle input containing bracketed button tokens.

    Returns:
        Tuple of parsed _Button descriptors in input order.

    Raises:
        ValueError: If the input contains no buttons or any malformed token.
    """
    tokens = text.split()
    if not tokens:
        raise ValueError("Day 5 button list must not be empty")

    buttons: list[_Button] = []
    for token in tokens:
        if len(token) < 3 or not (token.startswith("[") and token.endswith("]")):
            raise ValueError(f"Malformed button token: {token!r}")
        inner = token[1:-1]
        if inner == "oct":
            buttons.append(_Button(kind="oct"))
        elif inner == "bksp":
            buttons.append(_Button(kind="bksp"))
        elif inner.startswith("*"):
            digits = _parse_non_negative_digits(inner[1:], token)
            buttons.append(_Button(kind="mul", int_arg=int(digits)))
        elif inner.startswith("/"):
            digits = _parse_non_negative_digits(inner[1:], token)
            divisor = int(digits)
            if divisor <= 0:
                raise ValueError(f"Division by zero in button {token!r}")
            buttons.append(_Button(kind="div", int_arg=divisor))
        elif "->" in inner:
            parts = inner.split("->")
            if len(parts) != 2:
                raise ValueError(f"Malformed replacement button: {token!r}")
            src = _parse_non_negative_digits(parts[0], token)
            dst = _parse_non_negative_digits(parts[1], token)
            buttons.append(_Button(kind="replace", src=src, dst=dst))
        else:
            digits = _parse_non_negative_digits(inner, token)
            buttons.append(_Button(kind="append", dst=digits))
    return tuple(buttons)


def _apply_button(value: int, button: _Button, max_display: int | None) -> int:
    """Apply one button press to the current screen value.

    Implements every button type verbatim per 2026/day_05/problem.txt. When
    max_display is set and the resulting value exceeds max_display, the button
    does nothing and the current value is returned unchanged.

    Args:
        value: Current non-negative integer shown on the microwave screen.
        button: Parsed button to press.
        max_display: Optional inclusive upper bound on displayable values.

    Returns:
        Resulting screen value after pressing button.
    """
    if button.kind == "append":
        next_value = int(button.dst) if value == 0 else int(f"{value}{button.dst}")
    elif button.kind == "mul":
        next_value = value * button.int_arg
    elif button.kind == "div":
        next_value = value // button.int_arg
    elif button.kind == "replace":
        next_value = int(str(value).replace(button.src, button.dst))
    elif button.kind == "oct":
        next_value = int(f"{value:o}")
    else:
        next_value = value // 10

    if max_display is not None and next_value > max_display:
        return value
    return next_value


def _reachable_sum(
    text: str,
    *,
    max_presses: int | None,
    max_display: int | None,
) -> int:
    """Compute the sum of distinct screen values reachable by BFS from 0.

    Args:
        text: Raw puzzle input containing bracketed button tokens.
        max_presses: Maximum number of button presses allowed, or None for
            unbounded exploration.
        max_display: Inclusive display upper bound (9999 for 4-digit screen),
            or None if uncapped.

    Returns:
        Sum of all distinct reachable non-negative integers.

    Raises:
        ValueError: If text contains no buttons or any malformed button token.
    """
    buttons = _parse_buttons(text)
    seen: set[int] = {0}
    queue: deque[tuple[int, int]] = deque([(0, 0)])

    while queue:
        current, depth = queue.popleft()
        if max_presses is not None and depth >= max_presses:
            continue
        for button in buttons:
            next_value = _apply_button(current, button, max_display)
            if next_value not in seen:
                seen.add(next_value)
                queue.append((next_value, depth + 1))

    return sum(seen)


def oracle_part_one(text: str) -> int:
    """Sum every distinct number reachable in at most three button presses.

    Starts from 0 and performs direct BFS up to depth 3. Part 1 of
    problem.txt specifies no display digit limit; the 4-digit cap is
    introduced in Part 2.

    Args:
        text: Raw puzzle input containing bracketed button tokens.

    Returns:
        Sum of every distinct reachable screen value within 3 button presses.

    Raises:
        ValueError: If text contains no buttons or any malformed button token.
    """
    return _reachable_sum(
        text,
        max_presses=PART_ONE_MAX_PRESSES,
        max_display=None,
    )


def oracle_part_two(text: str) -> int:
    """Sum every distinct number reachable in any number of button presses.

    Starts from 0 and explores all states reachable under the 4-digit
    (0..9999) screen safety limit via unbounded BFS.

    Args:
        text: Raw puzzle input containing bracketed button tokens.

    Returns:
        Sum of every distinct reachable screen value in 0..9999.

    Raises:
        ValueError: If text contains no buttons or any malformed button token.
    """
    return _reachable_sum(
        text,
        max_presses=None,
        max_display=MAX_DISPLAY,
    )


def _baseline_button_set(seed: int) -> str:
    """Generate a deterministic button set matching input.txt's shape.

    Mirrors input.txt (2 appends in 1..9, 2 multipliers in 2..9, 1 divisor
    in 2..9, 2 single-digit replacements including one from 0, [oct], and
    [bksp]) in a deterministically shuffled order.

    Args:
        seed: Seed for random.Random.

    Returns:
        Newline-terminated space-separated button specification string.
    """
    rng = random.Random(seed)
    appends = rng.sample(range(1, 10), 2)
    multipliers = rng.sample(range(2, 10), 2)
    divisor = rng.randint(2, 9)
    zero_target = rng.randint(1, 9)
    rep_src, rep_dst = rng.sample(range(1, 10), 2)

    tokens = [
        f"[{appends[0]}]",
        f"[{appends[1]}]",
        f"[*{multipliers[0]}]",
        f"[*{multipliers[1]}]",
        f"[/{divisor}]",
        f"[0->{zero_target}]",
        f"[{rep_src}->{rep_dst}]",
        "[oct]",
        "[bksp]",
    ]
    rng.shuffle(tokens)
    return " ".join(tokens) + "\n"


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
    """Build one TestCase, deriving expected from the oracle if omitted."""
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
    """Create paired Part 1 and Part 2 TestCase entries for one button set."""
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
    """Build deterministic Tier 1 and Tier 2 generality test cases for Day 5.

    Returns:
        Ordered list of TestCase objects covering the problem.txt worked
        example, seeded input-shaped baselines, and valid-spec stress cases.
    """
    cases: list[TestCase] = []

    # Tier 1: Worked example from 2026/day_05/problem.txt.
    cases.extend(
        _both_parts_cases(
            case_prefix="t1_example_worked",
            tier="tier1",
            category="worked_example",
            text=_EX_WORKED,
            description="Worked example from problem.txt",
            expected_p1="4268",
            expected_p2="35332647",
        )
    )

    # Tier 1: Seeded baseline button sets matching input.txt shape.
    for idx, seed in enumerate((20260501, 20260502, 20260503), start=1):
        cases.extend(
            _both_parts_cases(
                case_prefix=f"t1_baseline_s{idx}",
                tier="tier1",
                category="baseline_input_shape",
                text=_baseline_button_set(seed),
                description=f"Seeded input-shaped button set (seed {seed})",
            )
        )

    # Tier 2: Multi-digit append buttons ([12], [99], [9999]).
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_multi_digit_append_12",
            tier="tier2",
            category="multi_digit_append",
            text="[12] [*3] [/2] [bksp]\n",
            description="Multi-digit append [12] with multiply, divide, bksp",
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_multi_digit_append_99",
            tier="tier2",
            category="multi_digit_append",
            text="[99] [/3] [bksp]\n",
            description="Multi-digit append [99], hitting the 9999 cap in part 2",
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_multi_digit_append_9999",
            tier="tier2",
            category="multi_digit_append",
            text="[9999] [/3] [bksp]\n",
            description=(
                "Four-digit append [9999], hitting the 9999 cap on first"
                " press in part 2"
            ),
        )
    )

    # Tier 2: Zero append button ([0]) both standalone and with other digits.
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_zero_append",
            tier="tier2",
            category="zero_append",
            text="[3] [0] [*7] [/2] [bksp]\n",
            description="Append [0] button on zero and non-zero displays",
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_single_zero_append",
            tier="tier2",
            category="zero_append",
            text="[0]\n",
            description="Single [0] append button staying at 0",
            expected_p1="0",
            expected_p2="0",
        )
    )

    # Tier 2: Identity divisor ([/1]).
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_div_by_one",
            tier="tier2",
            category="div_by_one",
            text="[7] [/1] [*3] [bksp]\n",
            description="Identity floor-division [/1] button",
        )
    )

    # Tier 2: Multi-digit digit replacement ([12->3], [0->99], [1->10],
    # plus leading-zero collapse [1->0]).
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_replace_12_to_3",
            tier="tier2",
            category="multi_digit_replace",
            text="[1] [2] [12->3] [*5] [bksp]\n",
            description="Multi-digit replacement [12->3] shrinking value",
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_replace_0_to_99",
            tier="tier2",
            category="multi_digit_replace",
            text="[0->99] [0] [/5] [bksp]\n",
            description="Multi-digit replacement [0->99] expanding from zero",
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_replace_1_to_10",
            tier="tier2",
            category="multi_digit_replace",
            text="[1] [1->10] [*3] [bksp]\n",
            description="Multi-digit replacement [1->10] growing digit count",
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_replace_leading_zero",
            tier="tier2",
            category="multi_digit_replace",
            text="[12] [1->0] [*7]\n",
            description="Digit replacement [1->0] collapsing leading zeros",
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_replace_12_to_345",
            tier="tier2",
            category="multi_digit_replace",
            text="[1] [2] [12->345] [bksp]\n",
            description="Multi-digit to multi-digit replacement [12->345]",
        )
    )

    # Tier 2: Duplicate buttons (exact duplication of worked example).
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_duplicate_buttons",
            tier="tier2",
            category="duplicate_buttons",
            text=(
                "[9] [9] [*9] [*9] [/2] [/2] [1->9] [1->9] [oct] [oct] [bksp] [bksp]\n"
            ),
            description="Duplicate buttons matching worked example reachability",
            expected_p1="4268",
            expected_p2="35332647",
        )
    )

    # Tier 2: 9999 cap boundary cases (hitting 9999 exactly vs 10000 overflow).
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_cap_boundary_9999",
            tier="tier2",
            category="cap_boundary_9999",
            text="[1] [5] [0] [9] [*2]\n",
            description=(
                "Buttons [1] [5] [0] [9] [*2], hitting 9999 and blocking"
                " 10000 in part 2"
            ),
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_cap_boundary_mul_9999",
            tier="tier2",
            category="cap_boundary_9999",
            text="[1] [5] [*9999] [*2000] [bksp]\n",
            description="Boundary hitting 9999 and 10000 via multi-digit mul",
        )
    )

    # Tier 2: Minimal single-button sets ([bksp], [7], [oct]).
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_single_bksp",
            tier="tier2",
            category="minimal_single_button",
            text="[bksp]\n",
            description="Single [bksp] button staying at 0",
            expected_p1="0",
            expected_p2="0",
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_single_append_7",
            tier="tier2",
            category="minimal_single_button",
            text="[7]\n",
            description="Single [7] button reaching 7, 77, 777, and 7777",
            expected_p1="861",
            expected_p2="8638",
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_single_oct",
            tier="tier2",
            category="minimal_single_button",
            text="[oct]\n",
            description="Single [oct] button staying at 0",
            expected_p1="0",
            expected_p2="0",
        )
    )

    # Tier 2: Octal boundary cases (512->1000, 4095->7777 vs 4096->10000).
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_oct_powers_of_two",
            tier="tier2",
            category="oct_boundary",
            text="[1] [*2] [oct]\n",
            description=(
                "Octal on powers of two, with 512->1000 allowed vs"
                " 4096->10000 blocked in part 2"
            ),
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_oct_4095_vs_4096",
            tier="tier2",
            category="oct_boundary",
            text="[4] [0] [9] [5] [6] [oct]\n",
            description=(
                "Octal threshold, with 4095->7777 allowed vs 4096->10000"
                " blocked in part 2"
            ),
        )
    )

    # Tier 2: Non-divisible floor division truncation (matching 118/7->16->2).
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_non_divisible_truncation",
            tier="tier2",
            category="non_divisible_truncation",
            text="[1] [8] [/7] [/3]\n",
            description=(
                "Non-divisible floor division (/7 and /3, including 118->16->2)"
            ),
        )
    )

    # Tier 2: Multi-digit multiplier from problem.txt prose ([*11]), [*0],
    # and operands >= 10000 with [oct] and replacement.
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_multi_digit_mul_11",
            tier="tier2",
            category="multi_digit_mul",
            text="[1] [2] [3] [*11] [bksp]\n",
            description="Multi-digit multiplier [*11] (123->1353)",
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_mul_by_zero",
            tier="tier2",
            category="mul_by_zero",
            text="[7] [*0] [*3] [bksp]\n",
            description="Zero multiplier [*0] resetting display to 0",
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_large_operands_oct_replace",
            tier="tier2",
            category="large_operands",
            text="[123] [*100] [1->9] [oct]\n",
            description="Large operands reaching >9999 before [oct] and [1->9]",
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_operands_over_cap",
            tier="tier2",
            category="large_operands",
            text="[7] [*10000] [/10000] [bksp]\n",
            description="Multiplier and divisor exceeding 9999 screen cap",
        )
    )

    # Tier 2: Full state-space reachability across all 1000 / 10000 displays.
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_all_digits_dense",
            tier="tier2",
            category="full_state_space",
            text="[0] [1] [2] [3] [4] [5] [6] [7] [8] [9]\n",
            description="All ten digits reaching every value 0..999 and 0..9999",
            expected_p1="499500",
            expected_p2="49995000",
        )
    )

    return cases


def get_spec() -> DayAuditSpec:
    """Return the DayAuditSpec for Advent of Code 2026 Day 5."""
    return DayAuditSpec(
        day=5,
        title="Rhythmic Factory",
        oracle_part_one=oracle_part_one,
        oracle_part_two=oracle_part_two,
        build_cases=build_cases,
    )
