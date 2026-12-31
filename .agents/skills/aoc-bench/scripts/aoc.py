#!/usr/bin/env python3
"""Fetch, submit, evaluate, and log Advent of Code benchmark runs."""

from __future__ import annotations

import argparse
import inspect
import json
import math
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from zoneinfo import ZoneInfo

DEFAULT_REPO = Path(__file__).resolve().parents[4]
USER_AGENT = "github.com/IsaacCheng9/advent-of-code-evals benchmark-helper"
AOC_TZ = ZoneInfo("America/New_York")
MAX_WRONG_SUBMISSIONS = 2

DEFAULT_EVAL_RUNS = 20
DEFAULT_EVAL_WARMUP = 1

# Repeat, ablation, and cross-model swap refactors never affect the summary.
REPEAT_PHASES = ("refactored_2", "refactored_3")
ABLATION_PHASES = ("maintainable", "maintainable_guarded")
RECORDED_PHASES = ("initial", "refactored", *REPEAT_PHASES, *ABLATION_PHASES)
SWAP_PHASE_PREFIX = "refactored_from_"
SWAP_SOURCE_RE = re.compile(r"^[a-z0-9]+(?:_[a-z0-9]+)*$", re.ASCII)


def model_slug(model: str) -> str:
    """Normalise a canonical model ID into its snake_case directory slug."""
    return re.sub(r"[^a-z0-9]+", "_", model.strip().lower()).strip("_")


def is_swap_phase(phase: str) -> bool:
    """Return True if phase names a cross-model swap refactor."""
    if not phase.startswith(SWAP_PHASE_PREFIX):
        return False
    source = phase.removeprefix(SWAP_PHASE_PREFIX)
    return bool(SWAP_SOURCE_RE.fullmatch(source))


def is_valid_phase(phase: str) -> bool:
    """Return True if phase is accepted by record and retime."""
    return phase in RECORDED_PHASES or is_swap_phase(phase)


def _parse_phase_arg(value: str) -> str:
    """Validate the --phase CLI argument for record."""
    if not is_valid_phase(value):
        allowed = ", ".join((*RECORDED_PHASES, f"{SWAP_PHASE_PREFIX}<source>"))
        raise argparse.ArgumentTypeError(
            f"invalid phase {value!r} (expected one of: {allowed})"
        )
    return value


MODEL_LABELS: dict[str, tuple[str, str]] = {
    "claude-opus-5-5": ("Claude Opus 5.5", "Opus 5.5"),
    "claude-opus-5-6": ("Claude Opus 5.6", "Opus 5.6"),
    "gemini-4-neon": ("Gemini 4 Neon", "Gemini"),
    "gpt-6.3-astra": ("GPT-6.3 Astra", "Astra"),
}
EFFORT_ORDER: dict[str, int] = {
    "low": 0,
    "medium": 1,
    "high": 2,
    "xhigh": 3,
    "max": 4,
}


@dataclass(frozen=True, slots=True)
class BenchmarkConfig:
    """Canonical configuration for a single (model, effort) benchmark run."""

    model: str
    model_dir: str
    effort: str
    provider: str
    option_key: str


BENCHMARK_CONFIGS: tuple[BenchmarkConfig, ...] = (
    BenchmarkConfig(
        model="claude-opus-5-5",
        model_dir="claude_opus_5_5",
        effort="medium",
        provider="claudeAgent",
        option_key="effort",
    ),
    BenchmarkConfig(
        model="claude-opus-5-5",
        model_dir="claude_opus_5_5",
        effort="high",
        provider="claudeAgent",
        option_key="effort",
    ),
    BenchmarkConfig(
        model="claude-opus-5-5",
        model_dir="claude_opus_5_5",
        effort="xhigh",
        provider="claudeAgent",
        option_key="effort",
    ),
    BenchmarkConfig(
        model="claude-opus-5-6",
        model_dir="claude_opus_5_6",
        effort="medium",
        provider="claudeAgent",
        option_key="effort",
    ),
    BenchmarkConfig(
        model="claude-opus-5-6",
        model_dir="claude_opus_5_6",
        effort="high",
        provider="claudeAgent",
        option_key="effort",
    ),
    BenchmarkConfig(
        model="claude-opus-5-6",
        model_dir="claude_opus_5_6",
        effort="xhigh",
        provider="claudeAgent",
        option_key="effort",
    ),
    BenchmarkConfig(
        model="gemini-4-neon",
        model_dir="gemini_4_neon",
        effort="medium",
        provider="antigravity",
        option_key="thought_level",
    ),
    BenchmarkConfig(
        model="gemini-4-neon",
        model_dir="gemini_4_neon",
        effort="high",
        provider="antigravity",
        option_key="thought_level",
    ),
    BenchmarkConfig(
        model="gemini-4-neon",
        model_dir="gemini_4_neon",
        effort="xhigh",
        provider="antigravity",
        option_key="thought_level",
    ),
    BenchmarkConfig(
        model="gpt-6.3-astra",
        model_dir="gpt_6_3_astra",
        effort="medium",
        provider="codex",
        option_key="reasoningEffort",
    ),
    BenchmarkConfig(
        model="gpt-6.3-astra",
        model_dir="gpt_6_3_astra",
        effort="high",
        provider="codex",
        option_key="reasoningEffort",
    ),
    BenchmarkConfig(
        model="gpt-6.3-astra",
        model_dir="gpt_6_3_astra",
        effort="xhigh",
        provider="codex",
        option_key="reasoningEffort",
    ),
)

PART_TWO_HEADER_RE = re.compile(r"(?m)^--- Part Two ---\s*$")


def median_ci95(sorted_values: list[float]) -> list[float] | None:
    """Return an exact distribution-free 95% confidence interval for a median.

    The number of samples below the true median is Binomial(n, 0.5), so the
    order statistics at indices k and n - 1 - k bound the median with coverage
    1 - 2 * P(X <= k). Pick the largest k whose lower tail is at most 0.025,
    checked exactly in integers as 40 * sum(C(n, i) for i <= k) <= 2 ** n.

    Args:
        sorted_values: Samples sorted in ascending order.

    Returns:
        The `[lower, upper]` bounds, or None when fewer than six samples make
        95% coverage unattainable.
    """
    n = len(sorted_values)
    k = -1
    tail = 0
    while k + 1 < n:
        tail += math.comb(n, k + 1)
        if 40 * tail > (1 << n):
            break
        k += 1
    if k < 0:
        return None
    return [sorted_values[k], sorted_values[n - 1 - k]]


# Embed median_ci95 so the subprocess harness stays self-contained while
# sharing one implementation with the unit tests.
EVAL_HARNESS = (
    r"""
import importlib.util
import json
import math
import statistics
import sys
import time
from pathlib import Path
from types import ModuleType

script_path = Path(sys.argv[1])
input_path = Path(sys.argv[2])
part_arg = sys.argv[3]
runs = int(sys.argv[4])
warmup = int(sys.argv[5])

raw_input = input_path.read_text(encoding="utf-8")
MODULE_NAME = "aoc_solution"
# Stop repeating a solution once a single call exceeds this.
SLOW_RUN_MS = 2000.0
# Cap the run count when the first measured call exceeds this.
CAPPED_RUN_MS = 500.0
CAPPED_RUNS = 3


def load_fresh_module() -> ModuleType:
    # Execute the standalone solution script as a fresh module so module-level
    # caches (functools.cache, lru_cache) and globals start cold; imported
    # helper modules are not reloaded. Register in sys.modules before exec so
    # dataclasses (slots=True, ClassVar) with postponed annotations resolve.
    spec = importlib.util.spec_from_file_location(MODULE_NAME, script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load module from {script_path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[MODULE_NAME] = mod
    try:
        spec.loader.exec_module(mod)
    except BaseException:
        sys.modules.pop(MODULE_NAME, None)
        raise
    return mod


def timed_call(fn_name: str) -> tuple[object, float] | None:
    # Reload outside the timed window so each call measures a cold run.
    fn = getattr(load_fresh_module(), fn_name, None)
    if fn is None:
        return None
    t0 = time.perf_counter()
    result = fn(raw_input)
    return result, (time.perf_counter() - t0) * 1000.0


def normalise(result: object) -> str | None:
    return None if result is None else str(result).strip()

"""
    + inspect.getsource(median_ci95)
    + r"""

def run_part(fn_name: str) -> dict:
    missing = {"error": f"Missing function {fn_name}"}
    times_ms = []
    answer = None
    for _ in range(warmup):
        call = timed_call(fn_name)
        if call is None:
            return missing
        result, elapsed_ms = call
        if elapsed_ms > SLOW_RUN_MS:
            # Keep a very slow warmup as the only sample rather than repeat it.
            times_ms.append(elapsed_ms)
            answer = normalise(result)
            break

    target_runs = 0 if times_ms else runs
    while len(times_ms) < target_runs:
        call = timed_call(fn_name)
        if call is None:
            return missing
        result, elapsed_ms = call
        times_ms.append(elapsed_ms)
        if len(times_ms) == 1:
            answer = normalise(result)
            if elapsed_ms > CAPPED_RUN_MS:
                target_runs = min(runs, CAPPED_RUNS)
        if elapsed_ms > SLOW_RUN_MS:
            break

    times_ms.sort()
    ci95 = median_ci95(times_ms)
    return {
        "answer": answer,
        "runtime_ms": round(statistics.median(times_ms), 4),
        "ci95_ms": None if ci95 is None else [round(v, 4) for v in ci95],
        "mean_ms": round(sum(times_ms) / len(times_ms), 4),
        "min_ms": round(times_ms[0], 4),
        "runs": len(times_ms),
    }


output = {}
if part_arg in ("1", "both"):
    output["part_1"] = run_part("part_one")
if part_arg in ("2", "both"):
    output["part_2"] = run_part("part_two")

print(json.dumps(output))
"""
)


class DayPageParser(HTMLParser):
    """Parse problem articles and confirmed answers from an AoC day page."""

    def __init__(self) -> None:
        super().__init__()
        self._in_article = False
        self._in_skip = False
        self._in_pre = False
        self._in_code = False
        self._in_answer_p = False
        self._capture_answer_code = False
        self._current_p_text: list[str] = []
        self._articles: list[list[str]] = []
        self._current_article: list[str] = []
        self.known_answers: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        if tag == "article" and "day-desc" in (attr_map.get("class") or ""):
            self._in_article = True
            self._current_article = []
            return
        if tag in ("style", "script"):
            self._in_skip = True
            return

        if self._in_article and not self._in_skip:
            if tag == "h2":
                self._current_article.append("\n")
            elif tag == "p":
                self._current_article.append("\n\n")
            elif tag == "li":
                self._current_article.append("\n- ")
            elif tag == "br":
                self._current_article.append("\n")
            elif tag == "pre":
                self._in_pre = True
                self._current_article.append("\n\n```\n")
            elif tag == "code":
                self._in_code = True
                if not self._in_pre:
                    self._current_article.append("`")
        elif not self._in_article:
            if tag == "p":
                self._in_answer_p = True
                self._current_p_text = []
            elif (
                tag == "code"
                and self._in_answer_p
                and "Your puzzle answer was" in "".join(self._current_p_text)
            ):
                self._capture_answer_code = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "article" and self._in_article:
            self._in_article = False
            self._articles.append(self._current_article)
            self._current_article = []
            return
        if tag in ("style", "script"):
            self._in_skip = False
            return

        if self._in_article and not self._in_skip:
            if tag == "pre":
                self._in_pre = False
                if self._current_article and not self._current_article[-1].endswith(
                    "\n"
                ):
                    self._current_article.append("\n")
                self._current_article.append("```\n")
            elif tag == "code":
                if not self._in_pre:
                    self._current_article.append("`")
                self._in_code = False
            elif tag == "h2" or tag == "ul":
                self._current_article.append("\n")
        elif not self._in_article:
            if tag == "code" and self._capture_answer_code:
                self._capture_answer_code = False
            elif tag == "p" and self._in_answer_p:
                self._in_answer_p = False
                self._current_p_text = []

    def handle_data(self, data: str) -> None:
        if self._in_skip:
            return
        if self._in_article:
            self._current_article.append(data)
        elif self._in_answer_p:
            if self._capture_answer_code:
                ans = data.strip()
                if ans:
                    self.known_answers.append(ans)
            else:
                self._current_p_text.append(data)

    @property
    def parts_unlocked(self) -> int:
        """Return the number of puzzle parts parsed from the page."""
        return len(self._articles)

    @staticmethod
    def _render_article(parts: list[str]) -> str:
        """Normalise whitespace for a single puzzle article."""
        text = "".join(parts).strip()
        return re.sub(r"\n{3,}", "\n\n", text)

    def render_part_one(self) -> str:
        """Return cleaned plain text for Part 1 only."""
        return self._render_article(self._articles[0]) + "\n"

    def render_text(self) -> str:
        """Return cleaned plain text combining all unlocked puzzle parts."""
        rendered = [self._render_article(parts) for parts in self._articles]
        return "\n\n".join(rendered).strip() + "\n"


class MainTextParser(HTMLParser):
    """Extract plain text inside the main article element."""

    def __init__(self) -> None:
        super().__init__()
        self._in_article = False
        self._chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "article":
            self._in_article = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "article":
            self._in_article = False

    def handle_data(self, data: str) -> None:
        if self._in_article:
            self._chunks.append(data)

    def text(self) -> str:
        """Return whitespace-normalised response text."""
        return " ".join("".join(self._chunks).split())


def default_aoc_date() -> tuple[int, int]:
    """Return the current Advent of Code year and day in Eastern time."""
    now = datetime.now(AOC_TZ)
    return now.year, now.day


def read_cookie(repo: Path) -> str:
    """Read the AoC session cookie from the repository config directory."""
    cookie_path = repo / ".config" / "cookie"
    if not cookie_path.is_file():
        fail("cookie_missing", f"Cookie file not found at {cookie_path}")
    cookie = cookie_path.read_text(encoding="utf-8").strip()
    if not cookie:
        fail("cookie_empty", f"Cookie file is empty at {cookie_path}")
    return cookie


def fail(code: str, message: str) -> None:
    """Emit a JSON error payload to stdout and exit non-zero."""
    print(json.dumps({"error": code, "message": message}, indent=2))
    sys.exit(1)


def aoc_request(
    url: str, cookie: str, data: dict[str, str] | None = None
) -> tuple[int, str]:
    """Perform an authenticated HTTP request against adventofcode.com."""
    encoded = None
    if data is not None:
        encoded = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=encoded,
        headers={
            "Cookie": f"session={cookie}",
            "User-Agent": USER_AGENT,
        },
        method="POST" if encoded is not None else "GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        return exc.code, body
    except urllib.error.URLError as exc:
        fail("network_error", f"Request to {url} failed: {exc}")
        raise AssertionError("unreachable")


def day_dir_path(repo: Path, year: int, day: int) -> Path:
    """Return the directory path for a specific AoC year and day."""
    return repo / str(year) / f"day_{day:02d}"


def load_results(day_dir: Path, year: int, day: int) -> dict:
    """Load or initialise the results.json structure for a day."""
    results_path = day_dir / "results.json"
    if results_path.is_file():
        return json.loads(results_path.read_text(encoding="utf-8"))
    return {
        "year": year,
        "day": day,
        "verified_answers": {},
        "wrong_submissions": {"1": [], "2": []},
        "models": {},
    }


def save_results(day_dir: Path, results: dict) -> None:
    """Write results.json with deterministic formatting."""
    results_path = day_dir / "results.json"
    results_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


def fetch_day(repo: Path, year: int, day: int, refresh: bool = False) -> dict:
    """Fetch and cache the problem statement and puzzle input for a day."""
    cookie = read_cookie(repo)
    day_dir = day_dir_path(repo, year, day)
    problem_url = f"https://adventofcode.com/{year}/day/{day}"
    status, html = aoc_request(problem_url, cookie)
    if status == 404:
        fail(
            "not_released",
            f"Puzzle {year} day {day} returned HTTP 404 (not released yet).",
        )
    if status != 200:
        fail("http_error", f"GET {problem_url} returned HTTP {status}.")

    parser = DayPageParser()
    parser.feed(html)
    if parser.parts_unlocked == 0:
        fail(
            "parse_error",
            f"Could not find problem description on {problem_url}.",
        )

    day_dir.mkdir(parents=True, exist_ok=True)
    problem_part1_path = day_dir / "problem_part1.txt"
    if refresh or not problem_part1_path.is_file():
        problem_part1_path.write_text(parser.render_part_one(), encoding="utf-8")
    problem_path = day_dir / "problem.txt"
    problem_path.write_text(parser.render_text(), encoding="utf-8")

    input_path = day_dir / "input.txt"
    if refresh or not input_path.is_file() or input_path.stat().st_size == 0:
        input_url = f"{problem_url}/input"
        in_status, in_body = aoc_request(input_url, cookie)
        if in_status in (400, 401, 403, 500) or (
            "Puzzle inputs differ by user" in in_body or "Please log in" in in_body
        ):
            fail(
                "auth_required",
                "Session cookie is expired or invalid. Refresh .config/cookie.",
            )
        if in_status != 200:
            fail(
                "http_error",
                f"GET {input_url} returned HTTP {in_status}: {in_body[:200]}",
            )
        input_path.write_text(in_body, encoding="utf-8")

    known_answers = {str(idx + 1): ans for idx, ans in enumerate(parser.known_answers)}
    results = load_results(day_dir, year, day)
    for part_key, ans in known_answers.items():
        results["verified_answers"][part_key] = ans
    save_results(day_dir, results)

    return {
        "year": year,
        "day": day,
        "day_dir": str(day_dir),
        "problem_path": str(problem_path),
        "problem_part1_path": str(problem_part1_path),
        "input_path": str(input_path),
        "parts_unlocked": parser.parts_unlocked,
        "known_answers": results["verified_answers"],
        "input_bytes": input_path.stat().st_size,
    }


def extract_part_one_text(problem_text: str) -> str:
    """Return only the Part 1 statement from a combined problem.txt string.

    Splits before a standalone `--- Part Two ---` header line when present, or
    keeps the whole statement when no Part Two header exists.

    Args:
        problem_text: Raw contents of a cached `problem.txt` file.

    Returns:
        Trimmed Part 1 text terminated with a single trailing newline, or an
        empty string when `problem_text` is blank.
    """
    match = PART_TWO_HEADER_RE.search(problem_text)
    part_one = problem_text[: match.start()] if match is not None else problem_text
    cleaned = part_one.strip()
    return f"{cleaned}\n" if cleaned else ""


def prepare_part1(
    repo: Path,
    year: int,
    day: int | None = None,
    force: bool = False,
) -> dict:
    """Generate problem_part1.txt locally from cached problem.txt files.

    Validates every target `problem.txt` file up front before writing anything.
    Existing `problem_part1.txt` files are left untouched unless `force` is
    True.

    Args:
        repo: Path to the advent-of-code repository.
        year: Puzzle year to prepare.
        day: Single day to prepare, or None for every day in the year.
        force: Overwrite existing `problem_part1.txt` files when True.

    Returns:
        A summary dict listing each day's path, status (`written` or
        `skipped`), and whether a Part Two header was stripped.
    """
    if day is not None:
        day_dir = day_dir_path(repo, year, day)
        if not (day_dir / "problem.txt").is_file():
            fail(
                "problem_missing",
                f"Problem file not found at {day_dir / 'problem.txt'}.",
            )
        targets = [(day, day_dir)]
    else:
        targets = []
        year_dir = repo / str(year)
        if year_dir.is_dir():
            for path in year_dir.glob("day_??"):
                match = re.fullmatch(r"day_(\d{2})", path.name, re.ASCII)
                if (
                    match
                    and path.is_dir()
                    and (
                        (path / "problem.txt").is_file()
                        or (path / "results.json").is_file()
                    )
                ):
                    targets.append((int(match.group(1)), path))
        targets.sort()
        if not targets:
            fail("problem_missing", f"No problem.txt files found for {year}.")

    # Validate every target problem.txt before writing any file.
    day_plans: list[tuple[int, Path, str | None, bool]] = []
    for target_day, day_dir in targets:
        problem_path = day_dir / "problem.txt"
        if not problem_path.is_file():
            fail("problem_missing", f"Problem file not found at {problem_path}.")
        part1_path = day_dir / "problem_part1.txt"
        if part1_path.is_file() and not force:
            day_plans.append((target_day, part1_path, None, False))
            continue
        problem_text = problem_path.read_text(encoding="utf-8")
        part1_text = extract_part_one_text(problem_text)
        if not part1_text:
            fail("problem_empty", f"Problem file is empty at {problem_path}.")
        stripped = PART_TWO_HEADER_RE.search(problem_text) is not None
        day_plans.append((target_day, part1_path, part1_text, stripped))

    summary_days: list[dict[str, object]] = []
    for target_day, part1_path, part1_text, stripped in day_plans:
        if part1_text is None:
            summary_days.append(
                {
                    "day": target_day,
                    "problem_part1_path": str(part1_path),
                    "status": "skipped",
                }
            )
            continue
        part1_path.write_text(part1_text, encoding="utf-8")
        summary_days.append(
            {
                "day": target_day,
                "problem_part1_path": str(part1_path),
                "status": "written",
                "stripped_part_two": stripped,
            }
        )
    return {"year": year, "days": summary_days}


def parse_wait_seconds(text: str) -> int | None:
    """Extract AoC rate-limit wait duration in seconds when present."""
    match = re.search(r"(\d+)m\s*(\d+)s", text)
    if match:
        return int(match.group(1)) * 60 + int(match.group(2))
    match = re.search(r"(\d+)\s+seconds?", text)
    if match:
        return int(match.group(1))
    if "one minute" in text:
        return 60
    match = re.search(r"(\d+)\s+minutes?", text)
    if match:
        return int(match.group(1)) * 60
    return None


def submit_answer(
    repo: Path,
    year: int,
    day: int,
    part: int,
    answer: str,
    force: bool = False,
) -> dict:
    """Submit an answer to AoC with local deduplication and retry caps."""
    part_key = str(part)
    clean_answer = answer.strip()
    day_dir = day_dir_path(repo, year, day)
    results = load_results(day_dir, year, day)

    if part_key in results["verified_answers"]:
        expected = str(results["verified_answers"][part_key]).strip()
        return {
            "status": "verified_locally",
            "part": part,
            "answer": clean_answer,
            "correct": clean_answer == expected,
            "expected": expected,
        }

    wrong_list: list[str] = results.setdefault(
        "wrong_submissions", {"1": [], "2": []}
    ).setdefault(part_key, [])
    if clean_answer in wrong_list:
        return {
            "status": "duplicate_wrong",
            "part": part,
            "answer": clean_answer,
            "correct": False,
            "message": "Answer was already rejected earlier; skipped POST.",
        }
    if not force and len(wrong_list) >= MAX_WRONG_SUBMISSIONS:
        return {
            "status": "retry_cap_reached",
            "part": part,
            "answer": clean_answer,
            "correct": False,
            "message": (
                f"Reached {MAX_WRONG_SUBMISSIONS} wrong submissions for part "
                f"{part}; pass --force to override."
            ),
        }

    cookie = read_cookie(repo)
    url = f"https://adventofcode.com/{year}/day/{day}/answer"
    status, html = aoc_request(
        url, cookie, data={"level": part_key, "answer": clean_answer}
    )
    if status != 200:
        fail("http_error", f"POST {url} returned HTTP {status}.")

    parser = MainTextParser()
    parser.feed(html)
    msg = parser.text()

    if "That's the right answer!" in msg:
        results["verified_answers"][part_key] = clean_answer
        save_results(day_dir, results)
        refreshed = None
        if part == 1:
            refreshed = fetch_day(repo, year, day, refresh=False)
        return {
            "status": "correct",
            "part": part,
            "answer": clean_answer,
            "correct": True,
            "message": msg,
            "refreshed": refreshed,
        }

    if "That's not the right answer" in msg:
        wrong_list.append(clean_answer)
        save_results(day_dir, results)
        hint = None
        if "too high" in msg:
            hint = "too_high"
        elif "too low" in msg:
            hint = "too_low"
        return {
            "status": "wrong",
            "part": part,
            "answer": clean_answer,
            "correct": False,
            "hint": hint,
            "wait_seconds": parse_wait_seconds(msg),
            "message": msg,
        }

    if "You gave an answer too recently" in msg:
        return {
            "status": "rate_limited",
            "part": part,
            "answer": clean_answer,
            "correct": False,
            "wait_seconds": parse_wait_seconds(msg),
            "message": msg,
        }

    if "You don't seem to be solving the right level" in msg:
        refreshed = fetch_day(repo, year, day, refresh=False)
        expected = refreshed["known_answers"].get(part_key)
        return {
            "status": "already_complete",
            "part": part,
            "answer": clean_answer,
            "correct": expected == clean_answer if expected else None,
            "expected": expected,
            "message": msg,
        }

    return {
        "status": "unknown",
        "part": part,
        "answer": clean_answer,
        "correct": None,
        "message": msg,
    }


def count_ruff_issues(script_path: Path) -> int | None:
    """Return the number of ruff check diagnostics for a Python file.

    Prefer the ruff binary next to the running interpreter (for example
    `.venv/bin/ruff`) so the project-pinned version is used even when the
    helper runs via `.venv/bin/python` without an activated environment.
    """
    venv_ruff = Path(sys.executable).with_name("ruff")
    ruff = str(venv_ruff) if venv_ruff.is_file() else "ruff"
    try:
        proc = subprocess.run(
            [ruff, "check", "--output-format", "json", str(script_path)],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except FileNotFoundError, subprocess.TimeoutExpired:
        return None
    try:
        diagnostics = json.loads(proc.stdout)
        return len(diagnostics) if isinstance(diagnostics, list) else None
    except json.JSONDecodeError:
        return None


def eval_script(
    script_path: Path,
    input_path: Path,
    part: str,
    runs: int,
    timeout: int,
    expected_1: str | None = None,
    expected_2: str | None = None,
    warmup: int = DEFAULT_EVAL_WARMUP,
) -> dict:
    """Execute a candidate script in a subprocess and collect metrics.

    Each part runs `warmup` calls (discarded unless one exceeds 2000 ms, in
    which case it becomes the sole sample) followed by up to `runs` timed
    calls against freshly executed modules. Reports the median with an exact
    95% confidence interval, mean, and minimum. Slow solutions are capped at
    3 timed runs when the first timed call exceeds 500 ms and stop immediately
    after any call exceeding 2000 ms.
    """
    if not script_path.is_file():
        fail("script_missing", f"Script not found at {script_path}")
    if not input_path.is_file():
        fail("input_missing", f"Input not found at {input_path}")
    if runs < 1:
        fail("invalid_runs", f"Runs must be at least 1, got {runs}.")
    if warmup < 0:
        fail("invalid_warmup", f"Warmup must be at least 0, got {warmup}.")

    source_lines = script_path.read_text(encoding="utf-8").splitlines()
    non_empty = sum(1 for line in source_lines if line.strip())

    try:
        proc = subprocess.run(
            [
                sys.executable,
                "-c",
                EVAL_HARNESS,
                str(script_path),
                str(input_path),
                part,
                str(runs),
                str(warmup),
            ],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {
            "script": str(script_path),
            "error": f"Timed out after {timeout}s",
            "lines": len(source_lines),
            "non_empty_lines": non_empty,
            "ruff_issues": count_ruff_issues(script_path),
        }

    if proc.returncode != 0:
        return {
            "script": str(script_path),
            "error": proc.stderr.strip() or proc.stdout.strip(),
            "lines": len(source_lines),
            "non_empty_lines": non_empty,
            "ruff_issues": count_ruff_issues(script_path),
        }

    stdout_lines = [line for line in proc.stdout.splitlines() if line.strip()]
    if not stdout_lines:
        return {
            "script": str(script_path),
            "error": "No output produced by harness.",
            "lines": len(source_lines),
            "non_empty_lines": non_empty,
        }

    data = json.loads(stdout_lines[-1])
    total_ms = 0.0
    for key, expected in (("part_1", expected_1), ("part_2", expected_2)):
        if key in data and "runtime_ms" in data[key]:
            total_ms += data[key]["runtime_ms"]
            if expected is not None:
                data[key]["correct"] = data[key].get("answer") == expected.strip()

    return {
        "script": str(script_path),
        **data,
        "total_runtime_ms": round(total_ms, 4),
        "lines": len(source_lines),
        "non_empty_lines": non_empty,
        "ruff_issues": count_ruff_issues(script_path),
    }


def _build_recorded_entry(
    metrics: dict,
    script_path: Path,
    day_dir: Path,
    wall_seconds: float | None = None,
    attempts_p1: int | None = None,
    attempts_p2: int | None = None,
    notes: str | None = None,
) -> dict:
    """Attach script path and run metadata to evaluated script metrics."""
    resolved_script = script_path.resolve()
    resolved_day_dir = day_dir.resolve()
    entry = {
        **metrics,
        "script": str(resolved_script.relative_to(resolved_day_dir))
        if resolved_script.is_relative_to(resolved_day_dir)
        else str(script_path),
    }
    if wall_seconds is not None:
        entry["wall_seconds"] = round(wall_seconds, 2)
    if attempts_p1 is not None:
        entry["attempts_part_1"] = attempts_p1
    if attempts_p2 is not None:
        entry["attempts_part_2"] = attempts_p2
    if notes:
        entry["notes"] = notes
    return entry


def record_phase(
    repo: Path,
    year: int,
    day: int,
    model: str,
    effort: str,
    phase: str,
    script_path: Path,
    runs: int,
    timeout: int,
    provider: str | None = None,
    wall_seconds: float | None = None,
    attempts_p1: int | None = None,
    attempts_p2: int | None = None,
    notes: str | None = None,
    warmup: int = DEFAULT_EVAL_WARMUP,
) -> dict:
    """Evaluate a model/effort script and persist metrics in results.json."""
    clean_effort = effort.strip().lower()
    if not re.fullmatch(r"[a-z0-9_-]+", clean_effort):
        fail(
            "invalid_effort",
            f"Effort must match [a-z0-9_-]+, got {effort!r}.",
        )
    if not is_valid_phase(phase):
        fail("invalid_phase", f"Unsupported phase {phase!r}.")
    day_dir = day_dir_path(repo, year, day)
    results = load_results(day_dir, year, day)
    recorded = results.get("models", {}).get(model, {}).get(clean_effort, {})
    if (phase in REPEAT_PHASES or is_swap_phase(phase)) and (
        "refactored" not in recorded
    ):
        fail(
            "baseline_missing",
            f"Record {model}/{clean_effort} refactored before {phase}.",
        )
    if phase in ABLATION_PHASES and "initial" not in recorded:
        fail(
            "baseline_missing",
            f"Record {model}/{clean_effort} initial before {phase}.",
        )
    if is_swap_phase(phase):
        source_slug = phase.removeprefix(SWAP_PHASE_PREFIX)
        if source_slug == model_slug(model):
            fail(
                "invalid_swap",
                f"Swap source {source_slug!r} must differ from model {model!r}.",
            )
        has_source = any(
            model_slug(candidate) == source_slug
            and "initial" in efforts.get(clean_effort, {})
            for candidate, efforts in results.get("models", {}).items()
        )
        if not has_source:
            fail(
                "source_missing",
                f"No {source_slug}/{clean_effort} initial entry found for {phase}.",
            )
    verified = results.get("verified_answers", {})
    metrics = eval_script(
        script_path=script_path,
        input_path=day_dir / "input.txt",
        part="both",
        runs=runs,
        timeout=timeout,
        expected_1=verified.get("1"),
        expected_2=verified.get("2"),
        warmup=warmup,
    )
    entry = _build_recorded_entry(
        metrics,
        script_path,
        day_dir,
        wall_seconds=wall_seconds,
        attempts_p1=attempts_p1,
        attempts_p2=attempts_p2,
        notes=notes,
    )

    run_entry = (
        results.setdefault("models", {})
        .setdefault(model, {})
        .setdefault(clean_effort, {})
    )
    if provider:
        run_entry["provider"] = provider
    run_entry[phase] = entry
    save_results(day_dir, results)
    return entry


def retime_days(
    repo: Path,
    year: int,
    day: int | None = None,
    runs: int = DEFAULT_EVAL_RUNS,
    warmup: int = DEFAULT_EVAL_WARMUP,
    timeout: int = 60,
) -> dict:
    """Re-benchmark every recorded phase for one day or a whole year.

    Validates all target files up front before mutating any results.json.
    Evaluates each existing (model, effort, phase) entry under the current
    harness while carrying over provider, wall time, attempts, and notes.
    If evaluation fails (timeout, crash, or empty output), the previous
    recorded entry is preserved and the error is reported in the summary.
    Verified answers and wrong submissions are untouched.

    Args:
        repo: Path to the advent-of-code repository.
        year: Puzzle year to retime.
        day: Single day to retime, or None for every recorded day.
        runs: Timed runs per part.
        warmup: Warmup calls per part.
        timeout: Subprocess timeout in seconds per script.

    Returns:
        A summary of refreshed runtimes and correctness per day and entry.
    """
    if runs < 1:
        fail("invalid_runs", f"Runs must be at least 1, got {runs}.")
    if warmup < 0:
        fail("invalid_warmup", f"Warmup must be at least 0, got {warmup}.")

    if day is not None:
        day_dir = day_dir_path(repo, year, day)
        if not (day_dir / "results.json").is_file():
            fail("results_missing", f"No results.json found in {day_dir}.")
        targets = [(day, day_dir)]
    else:
        targets = []
        # Rely on day_dir_path's zero-padded two-digit format (day_01..day_25).
        for path in (repo / str(year)).glob("day_??/results.json"):
            match = re.fullmatch(r"day_(\d{2})", path.parent.name, re.ASCII)
            if match:
                targets.append((int(match.group(1)), path.parent))
        targets.sort()
        if not targets:
            fail("results_missing", f"No results.json files found for {year}.")

    # Validate every day's input and recorded script paths before writing.
    day_plans: list[
        tuple[int, Path, dict, list[tuple[str, str, str, Path, dict, dict]]]
    ] = []
    for target_day, day_dir in targets:
        input_path = day_dir / "input.txt"
        if not input_path.is_file():
            fail("input_missing", f"Input not found at {input_path}")
        results = load_results(day_dir, year, target_day)
        plan_entries: list[tuple[str, str, str, Path, dict, dict]] = []
        for model, efforts in results.get("models", {}).items():
            for effort, run_entry in efforts.items():
                clean_effort = effort.strip().lower()
                if not re.fullmatch(r"[a-z0-9_-]+", clean_effort):
                    fail(
                        "invalid_effort",
                        f"Effort must match [a-z0-9_-]+, got {effort!r}.",
                    )
                phases = (
                    *RECORDED_PHASES,
                    *sorted(p for p in run_entry if is_swap_phase(p)),
                )
                for phase in phases:
                    existing = run_entry.get(phase)
                    if existing is None:
                        continue
                    raw_script = existing.get("script")
                    if not isinstance(raw_script, str) or not raw_script.strip():
                        fail(
                            "script_missing",
                            f"Missing script path for {year} day {target_day} "
                            f"{model}/{effort}/{phase}.",
                        )
                    script = Path(raw_script)
                    script_path = script if script.is_absolute() else day_dir / script
                    if not script_path.is_file():
                        fail("script_missing", f"Script not found at {script_path}")
                    plan_entries.append(
                        (model, effort, phase, script_path, run_entry, existing)
                    )
        day_plans.append((target_day, day_dir, results, plan_entries))

    summary_days = []
    for target_day, day_dir, results, plan_entries in day_plans:
        verified = results.get("verified_answers", {})
        input_path = day_dir / "input.txt"
        entries = []
        dirty = False
        for model, effort, phase, script_path, run_entry, existing in plan_entries:
            metrics = eval_script(
                script_path=script_path,
                input_path=input_path,
                part="both",
                runs=runs,
                timeout=timeout,
                expected_1=verified.get("1"),
                expected_2=verified.get("2"),
                warmup=warmup,
            )
            if "error" in metrics:
                entries.append(
                    {
                        "model": model,
                        "effort": effort,
                        "phase": phase,
                        "total_runtime_ms": None,
                        "part_1_correct": None,
                        "part_2_correct": None,
                        "error": metrics["error"],
                    }
                )
                continue

            entry = _build_recorded_entry(
                metrics,
                script_path,
                day_dir,
                wall_seconds=existing.get("wall_seconds"),
                attempts_p1=existing.get("attempts_part_1"),
                attempts_p2=existing.get("attempts_part_2"),
                notes=existing.get("notes"),
            )
            run_entry[phase] = entry
            dirty = True
            entries.append(
                {
                    "model": model,
                    "effort": effort,
                    "phase": phase,
                    "total_runtime_ms": entry.get("total_runtime_ms"),
                    "part_1_correct": entry.get("part_1", {}).get("correct"),
                    "part_2_correct": entry.get("part_2", {}).get("correct"),
                }
            )
        if dirty:
            save_results(day_dir, results)
        summary_days.append({"day": target_day, "entries": entries})
    return {"year": year, "days": summary_days}


def _model_labels(model: str) -> tuple[str, str]:
    """Return `(full_name, short_name)` display labels for a model ID."""
    if model in MODEL_LABELS:
        return MODEL_LABELS[model]
    pretty = " ".join(part.capitalize() for part in re.split(r"[-_]+", model) if part)
    return (pretty or model, pretty or model)


def _config_sort_key(config: tuple[str, str]) -> tuple[str, int, str]:
    """Sort `(model, effort)` pairs deterministically by model then effort."""
    model, effort = config
    return (model, EFFORT_ORDER.get(effort, 99), effort)


def _format_ms(value: float | None, *, unit: bool = True) -> str:
    """Format a millisecond runtime with adaptive precision."""
    if value is None:
        return "-"
    if value < 0.1:
        text = f"{value:.3f}"
    elif value < 100.0:
        text = f"{value:.2f}"
    else:
        text = f"{value:.1f}"
    return f"{text} ms" if unit else text


def _format_duration_short(seconds: float | None) -> str:
    """Format a per-day wall duration as `45s` or `2m 15s`."""
    if seconds is None:
        return "-"
    whole = round(seconds)
    if whole < 60:
        return f"{whole}s"
    mins, secs = divmod(whole, 60)
    return f"{mins}m {secs:02d}s"


def _format_duration_total(seconds: float) -> str:
    """Format an aggregate wall duration in seconds or tenths of a minute."""
    if seconds < 60.0:
        return f"{round(seconds)}s"
    return f"{seconds / 60.0:.1f}m"


def _format_speedup(initial_ms: float | None, refactored_ms: float | None) -> str:
    """Format the initial-to-refactored speedup multiplier."""
    if (
        initial_ms is None
        or refactored_ms is None
        or initial_ms <= 0.0
        or refactored_ms <= 0.0
    ):
        return "-"
    ratio = initial_ms / refactored_ms
    return f"{ratio:.1f}x" if ratio >= 10.0 else f"{ratio:.2f}x"


def _format_bound_ms(value: float) -> str:
    """Format a CI endpoint with enough precision to preserve narrow intervals."""
    if value < 0.1:
        return f"{value:.4f}"
    if value < 1.0:
        return f"{value:.3f}"
    if value < 100.0:
        return f"{value:.2f}"
    return f"{value:.1f}"


def _expected_parts(results: dict) -> tuple[int, ...]:
    """Return the verified puzzle part numbers for a day (1 only on finale days)."""
    verified = results.get("verified_answers", {})
    if isinstance(verified, dict) and "1" in verified and "2" not in verified:
        return (1,)
    return (1, 2)


def _phase_sum_ci(
    phase: dict | None, parts: tuple[int, ...] = (1, 2)
) -> tuple[float, float] | None:
    """Sum per-part exact 95% median CI endpoints for the expected parts."""
    if not isinstance(phase, dict):
        return None
    lo_sum = 0.0
    hi_sum = 0.0
    for idx in parts:
        ci = phase.get(f"part_{idx}", {}).get("ci95_ms")
        if not (
            isinstance(ci, list)
            and len(ci) == 2
            and all(isinstance(v, (int, float)) for v in ci)
        ):
            return None
        lo_sum += float(ci[0])
        hi_sum += float(ci[1])
    return (lo_sum, hi_sum)


def _format_sum_ci(bounds: tuple[float, float] | None) -> str:
    """Format summed CI endpoints as `[lo, hi]` or `-` when unavailable."""
    if bounds is None:
        return "-"
    return f"[{_format_bound_ms(bounds[0])}, {_format_bound_ms(bounds[1])}]"


def _phase_valid(phase: dict | None, parts: tuple[int, ...] = (1, 2)) -> bool:
    """Return True when every expected part of a recorded phase passed."""
    if not isinstance(phase, dict):
        return False
    return all(phase.get(f"part_{idx}", {}).get("correct") is True for idx in parts)


def _discover_year_results(repo: Path, year: int) -> list[tuple[int, dict]]:
    """Load all recorded `day_??/results.json` files for a year in order."""
    targets: list[tuple[int, Path]] = []
    for path in (repo / str(year)).glob("day_??/results.json"):
        match = re.fullmatch(r"day_(\d{2})", path.parent.name, re.ASCII)
        if match:
            targets.append((int(match.group(1)), path.parent))
    targets.sort()
    if not targets:
        fail("results_missing", f"No results.json files found for {year}.")
    return [(day, load_results(day_dir, year, day)) for day, day_dir in targets]


def _discover_configs(day_results: list[tuple[int, dict]]) -> list[tuple[str, str]]:
    """Return every recorded `(model, effort)` pair in display order."""
    configs = {
        (model, effort)
        for _, results in day_results
        for model, efforts in results.get("models", {}).items()
        for effort in efforts
    }
    return sorted(configs, key=_config_sort_key)


def render_year_summary(repo: Path, year: int) -> tuple[str, int, int]:
    """Render the Markdown `## <YEAR> Summary` leaderboard from results.json.

    Rank configurations by refactored geomean runtime, fastest first, and place
    any configuration without a verified refactored runtime last.

    Args:
        repo: Path to the advent-of-code repository.
        year: Puzzle year to summarise.

    Returns:
        A tuple of `(markdown, day_count, config_count)`.
    """
    day_results = _discover_year_results(repo, year)
    configs = _discover_configs(day_results)

    # Pair each row with its geomean so rows can be ranked once collected.
    ranked_rows: list[tuple[float, str]] = []
    for model, effort in configs:
        full_name, _ = _model_labels(model)
        first_try = 0
        total_parts = 0
        ref_runtimes: list[float] = []
        init_wall_sum = 0.0
        ref_wall_sum = 0.0
        has_init_wall = False
        has_ref_wall = False
        ref_loc_sum = 0
        has_ref_loc = False

        for _, results in day_results:
            parts = _expected_parts(results)
            run_entry = results.get("models", {}).get(model, {}).get(effort)
            if not isinstance(run_entry, dict):
                continue
            initial = run_entry.get("initial")
            refactored = run_entry.get("refactored")
            if isinstance(initial, dict):
                for part_idx in parts:
                    part_data = initial.get(f"part_{part_idx}")
                    if isinstance(part_data, dict):
                        total_parts += 1
                        if (
                            part_data.get("correct") is True
                            and initial.get(f"attempts_part_{part_idx}") == 1
                        ):
                            first_try += 1
                if isinstance(initial.get("wall_seconds"), (int, float)):
                    init_wall_sum += float(initial["wall_seconds"])
                    has_init_wall = True
            if isinstance(refactored, dict):
                if _phase_valid(refactored, parts):
                    rt = refactored.get("total_runtime_ms")
                    if isinstance(rt, (int, float)) and rt > 0:
                        ref_runtimes.append(float(rt))
                if isinstance(refactored.get("wall_seconds"), (int, float)):
                    ref_wall_sum += float(refactored["wall_seconds"])
                    has_ref_wall = True
                if isinstance(refactored.get("lines"), int):
                    ref_loc_sum += refactored["lines"]
                    has_ref_loc = True

        pass_cell = f"{first_try}/{total_parts}" if total_parts else "-"
        if ref_runtimes:
            geomean = math.exp(
                sum(math.log(rt) for rt in ref_runtimes) / len(ref_runtimes)
            )
            geomean_cell = _format_ms(geomean)
            sum_cell = _format_ms(sum(ref_runtimes))
        else:
            geomean = math.inf
            geomean_cell = "-"
            sum_cell = "-"

        init_cell = _format_duration_total(init_wall_sum) if has_init_wall else "-"
        ref_cell = _format_duration_total(ref_wall_sum) if has_ref_wall else "-"
        loc_cell = f"{ref_loc_sum:,}" if has_ref_loc else "-"
        row = (
            f"| {full_name} | `{effort}` | {pass_cell} | {geomean_cell} "
            f"| {sum_cell} | {loc_cell} | {init_cell} | {ref_cell} |"
        )
        ranked_rows.append((geomean, row))

    # Sort on the geomean alone so ties keep the display order of configs.
    ranked_rows.sort(key=lambda ranked: ranked[0])

    lines = [
        f"## {year} Summary",
        "",
        "Ranked by the geometric mean of each day's refactored runtime, fastest first. A day's runtime is its Part 1 and Part 2 medians added together. Solve and refactor times are how long the model spent writing the code across all days.",
        "",
        "| Model | Effort | First-Try Parts | Geomean Runtime | Total Runtime | Lines of Code | Solve Time | Refactor Time |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        *(row for _, row in ranked_rows),
        "",
        f"See [{year} per-day results]({year}/README.md) for every day's runtimes, confidence intervals, line counts, and model time.",
    ]
    return ("\n".join(lines) + "\n", len(day_results), len(configs))


def render_year_details(repo: Path, year: int) -> str:
    """Render the Markdown page of per-day results for a year.

    Produces a pivoted refactored runtime matrix (bolding each day's fastest
    verified run) followed by a table of full initial and refactored metrics.

    Args:
        repo: Path to the advent-of-code repository.
        year: Puzzle year to render.

    Returns:
        The complete Markdown page.
    """
    day_results = _discover_year_results(repo, year)
    configs = _discover_configs(day_results)

    # Build the pivoted per-day refactored runtime matrix.
    matrix_headers = ["Day"] + [f"{_model_labels(m)[1]} `{e}`" for m, e in configs]
    matrix_align = ["---"] + ["---:"] * len(configs)
    matrix_rows: list[str] = []
    for day, results in day_results:
        parts = _expected_parts(results)
        day_runtimes: dict[tuple[str, str], float] = {}
        day_bounds: dict[tuple[str, str], tuple[float, float] | None] = {}
        day_cells: dict[tuple[str, str], str] = {}
        for config in configs:
            model, effort = config
            run_entry = results.get("models", {}).get(model, {}).get(effort)
            ref = run_entry.get("refactored") if isinstance(run_entry, dict) else None
            if not isinstance(ref, dict):
                day_cells[config] = "-"
                continue
            rt = ref.get("total_runtime_ms")
            if not isinstance(rt, (int, float)):
                day_cells[config] = "-"
            elif not _phase_valid(ref, parts):
                day_cells[config] = f"{_format_ms(float(rt))} (fail)"
            else:
                day_runtimes[config] = float(rt)
                day_bounds[config] = _phase_sum_ci(ref, parts)
                day_cells[config] = _format_ms(float(rt))

        fastest = min(day_runtimes.values()) if day_runtimes else None
        fastest_hi: float | None = None
        if fastest is not None:
            leader_his = [
                bounds[1]
                for c, rt in day_runtimes.items()
                if rt == fastest and (bounds := day_bounds[c]) is not None
            ]
            if leader_his:
                fastest_hi = max(leader_his)

        row_cells = [f"{day:02d}"]
        for config in configs:
            cell = day_cells[config]
            if fastest is not None and config in day_runtimes:
                rt = day_runtimes[config]
                bounds = day_bounds[config]
                overlaps_leader = (
                    fastest_hi is not None
                    and bounds is not None
                    and bounds[0] <= fastest_hi
                )
                if rt == fastest or overlaps_leader:
                    cell = f"**{cell}**"
            row_cells.append(cell)
        matrix_rows.append("| " + " | ".join(row_cells) + " |")

    # Check whether any recorded entry had retries or failures to decide if
    # the detailed table needs an Attempts column.
    show_attempts = False
    for _, results in day_results:
        parts = _expected_parts(results)
        for model, effort in configs:
            run_entry = results.get("models", {}).get(model, {}).get(effort)
            if not isinstance(run_entry, dict):
                continue
            ini = run_entry.get("initial")
            ref = run_entry.get("refactored")
            if isinstance(ini, dict) and (
                any(ini.get(f"attempts_part_{idx}") not in (None, 1) for idx in parts)
                or not _phase_valid(ini, parts)
            ):
                show_attempts = True
            if isinstance(ref, dict) and not _phase_valid(ref, parts):
                show_attempts = True

    detail_headers = [
        "Day",
        "Model",
        "Effort",
        "Init (ms)",
        "Ref (ms)",
        "Ref Bounds (ms)",
        "Speedup",
        "LOC (Init -> Ref)",
        "Wall (Init / Ref)",
    ]
    detail_align = ["---", "---", "---", "---:", "---:", "---:", "---:", "---:", "---:"]
    if show_attempts:
        detail_headers.append("Attempts (P1/P2)")
        detail_align.append("---:")

    detail_rows: list[str] = []
    for day, results in day_results:
        parts = _expected_parts(results)
        for model, effort in configs:
            run_entry = results.get("models", {}).get(model, {}).get(effort)
            if not isinstance(run_entry, dict):
                continue
            full_name, _ = _model_labels(model)
            ini = (
                run_entry.get("initial")
                if isinstance(run_entry.get("initial"), dict)
                else {}
            )
            ref = (
                run_entry.get("refactored")
                if isinstance(run_entry.get("refactored"), dict)
                else {}
            )
            ini_ms = (
                ini.get("total_runtime_ms")
                if isinstance(ini.get("total_runtime_ms"), (int, float))
                else None
            )
            ref_ms = (
                ref.get("total_runtime_ms")
                if isinstance(ref.get("total_runtime_ms"), (int, float))
                else None
            )
            ref_bounds = _format_sum_ci(_phase_sum_ci(ref, parts))
            ini_loc = ini.get("lines") if isinstance(ini.get("lines"), int) else None
            ref_loc = ref.get("lines") if isinstance(ref.get("lines"), int) else None
            loc_str = (
                f"{ini_loc if ini_loc is not None else '-'} -> "
                f"{ref_loc if ref_loc is not None else '-'}"
            )
            ini_wall = (
                ini.get("wall_seconds")
                if isinstance(ini.get("wall_seconds"), (int, float))
                else None
            )
            ref_wall = (
                ref.get("wall_seconds")
                if isinstance(ref.get("wall_seconds"), (int, float))
                else None
            )
            wall_str = (
                f"{_format_duration_short(ini_wall)} / "
                f"{_format_duration_short(ref_wall)}"
            )
            cells = [
                f"{day:02d}",
                full_name,
                f"`{effort}`",
                _format_ms(ini_ms, unit=False),
                _format_ms(ref_ms, unit=False),
                ref_bounds,
                _format_speedup(ini_ms, ref_ms),
                loc_str,
                wall_str,
            ]
            if show_attempts:
                a1 = ini.get("attempts_part_1")
                a2 = ini.get("attempts_part_2")
                att_str = (
                    f"{a1 if a1 is not None else '-'} / {a2 if a2 is not None else '-'}"
                )
                cells.append(att_str)
            detail_rows.append("| " + " | ".join(cells) + " |")

    lines = [
        f"# {year} Per-Day Results",
        "",
        "Generated from each day's `results.json` by `aoc.py summary --write`, so do not edit it by hand. See the [main README](../README.md) for the leaderboard and methodology.",
        "",
        "## Refactored Runtime",
        "",
        "Bold marks the fastest verified run on each day and any run whose summed per-part 95% CI bounds overlap it.",
        "",
        "| " + " | ".join(matrix_headers) + " |",
        "| " + " | ".join(matrix_align) + " |",
        *matrix_rows,
        "",
        "## Detailed Metrics",
        "",
        "`Init` is `initial.py` and `Ref` is `refactored.py`. `Ref Bounds` sums each part's exact 95% median CI endpoints, a conservative bound on Part 1 + Part 2. `Wall` is the time the model took to write the script.",
        "",
        "| " + " | ".join(detail_headers) + " |",
        "| " + " | ".join(detail_align) + " |",
        *detail_rows,
    ]
    return "\n".join(lines) + "\n"


def update_readme_summary(repo: Path, year: int) -> dict:
    """Refresh the README leaderboard and the year's per-day results page.

    Replace or append the `## <YEAR> Summary` section in the README, then
    overwrite `<YEAR>/README.md` beside it.

    Args:
        repo: Path to the advent-of-code repository.
        year: Puzzle year to summarise.

    Returns:
        Summary metadata about the updated files.
    """
    target = repo / "README.md"
    if not target.is_file():
        fail("readme_missing", f"README not found at {target}")
    section, day_count, config_count = render_year_summary(repo, year)
    existing = target.read_text(encoding="utf-8")
    pattern = re.compile(rf"(?ms)^## {year} Summary[^\S\n]*(?:\n.*?)?(?=^## |\Z)")
    match = pattern.search(existing)
    if match is not None:
        trailing = "\n" if match.end() < len(existing) else ""
        updated = (
            existing[: match.start()] + section + trailing + existing[match.end() :]
        )
    else:
        sep = "\n\n" if existing.strip() else ""
        updated = existing.rstrip() + sep + section
    details_path = repo / str(year) / "README.md"
    details = render_year_details(repo, year)
    details_path.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(updated, encoding="utf-8")
    details_path.write_text(details, encoding="utf-8")
    return {
        "readme": str(target),
        "details": str(details_path),
        "year": year,
        "days": day_count,
        "configs": config_count,
    }


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    default_year, default_day = default_aoc_date()
    parser = argparse.ArgumentParser(
        description="Advent of Code fetch, submit, and benchmark helper."
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=DEFAULT_REPO,
        help="Path to the advent-of-code repository.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_fetch = sub.add_parser("fetch", help="Fetch problem and input.")
    p_fetch.add_argument("--year", type=int, default=default_year)
    p_fetch.add_argument("--day", type=int, default=default_day)
    p_fetch.add_argument(
        "--refresh",
        action="store_true",
        help="Re-download input.txt even if already cached.",
    )

    p_prep = sub.add_parser(
        "prepare-part1",
        help="Generate problem_part1.txt locally from cached problem.txt.",
    )
    p_prep.add_argument("--year", type=int, default=default_year)
    p_prep.add_argument(
        "--day",
        type=int,
        default=None,
        help="Prepare a single day (default: every day in the year).",
    )
    p_prep.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing problem_part1.txt files.",
    )

    p_sub = sub.add_parser("submit", help="Submit an answer to AoC.")
    p_sub.add_argument("--year", type=int, default=default_year)
    p_sub.add_argument("--day", type=int, default=default_day)
    p_sub.add_argument("--part", type=int, choices=(1, 2), required=True)
    p_sub.add_argument("--answer", type=str, required=True)
    p_sub.add_argument(
        "--force",
        action="store_true",
        help="Override the wrong-submission cap.",
    )

    p_eval = sub.add_parser("eval", help="Run and time a solution script.")
    p_eval.add_argument("--script", type=Path, required=True)
    p_eval.add_argument("--input", type=Path, required=True)
    p_eval.add_argument("--part", choices=("1", "2", "both"), default="both")
    p_eval.add_argument("--runs", type=int, default=DEFAULT_EVAL_RUNS)
    p_eval.add_argument("--warmup", type=int, default=DEFAULT_EVAL_WARMUP)
    p_eval.add_argument("--timeout", type=int, default=60)
    p_eval.add_argument("--expected-1", type=str, default=None)
    p_eval.add_argument("--expected-2", type=str, default=None)

    p_rec = sub.add_parser(
        "record", help="Evaluate a script and save metrics to results.json."
    )
    p_rec.add_argument("--year", type=int, default=default_year)
    p_rec.add_argument("--day", type=int, default=default_day)
    p_rec.add_argument("--model", type=str, required=True)
    p_rec.add_argument("--effort", type=str, required=True)
    p_rec.add_argument("--phase", type=_parse_phase_arg, required=True)
    p_rec.add_argument("--script", type=Path, required=True)
    p_rec.add_argument("--provider", type=str, default=None)
    p_rec.add_argument("--runs", type=int, default=DEFAULT_EVAL_RUNS)
    p_rec.add_argument("--warmup", type=int, default=DEFAULT_EVAL_WARMUP)
    p_rec.add_argument("--timeout", type=int, default=60)
    p_rec.add_argument("--wall-seconds", type=float, default=None)
    p_rec.add_argument("--attempts-p1", type=int, default=None)
    p_rec.add_argument("--attempts-p2", type=int, default=None)
    p_rec.add_argument("--notes", type=str, default=None)

    p_retime = sub.add_parser(
        "retime", help="Re-benchmark recorded scripts and refresh results.json."
    )
    p_retime.add_argument("--year", type=int, default=default_year)
    p_retime.add_argument(
        "--day",
        type=int,
        default=None,
        help="Retime a single day (default: every recorded day in the year).",
    )
    p_retime.add_argument("--runs", type=int, default=DEFAULT_EVAL_RUNS)
    p_retime.add_argument("--warmup", type=int, default=DEFAULT_EVAL_WARMUP)
    p_retime.add_argument("--timeout", type=int, default=60)

    p_summary = sub.add_parser(
        "summary",
        help="Render or update the leaderboard and per-day results for a year.",
    )
    p_summary.add_argument("--year", type=int, default=default_year)
    p_summary.add_argument(
        "--write",
        action="store_true",
        help="Update the README leaderboard and <YEAR>/README.md in place.",
    )

    return parser


def main() -> None:
    """Parse CLI arguments and dispatch the requested subcommand."""
    args = build_parser().parse_args()
    if args.command == "fetch":
        out = fetch_day(args.repo, args.year, args.day, refresh=args.refresh)
    elif args.command == "prepare-part1":
        out = prepare_part1(args.repo, args.year, day=args.day, force=args.force)
    elif args.command == "submit":
        out = submit_answer(
            args.repo,
            args.year,
            args.day,
            args.part,
            args.answer,
            force=args.force,
        )
    elif args.command == "eval":
        out = eval_script(
            args.script,
            args.input,
            args.part,
            args.runs,
            args.timeout,
            expected_1=args.expected_1,
            expected_2=args.expected_2,
            warmup=args.warmup,
        )
    elif args.command == "record":
        out = record_phase(
            args.repo,
            args.year,
            args.day,
            args.model,
            args.effort,
            args.phase,
            args.script,
            runs=args.runs,
            timeout=args.timeout,
            provider=args.provider,
            wall_seconds=args.wall_seconds,
            attempts_p1=args.attempts_p1,
            attempts_p2=args.attempts_p2,
            notes=args.notes,
            warmup=args.warmup,
        )
    elif args.command == "retime":
        out = retime_days(
            args.repo,
            args.year,
            day=args.day,
            runs=args.runs,
            warmup=args.warmup,
            timeout=args.timeout,
        )
    elif args.command == "summary":
        if args.write:
            out = update_readme_summary(args.repo, args.year)
        else:
            markdown, _, _ = render_year_summary(args.repo, args.year)
            print(markdown, render_year_details(args.repo, args.year), sep="\n", end="")
            return
    else:
        fail("unknown_command", f"Unsupported command: {args.command}")
        return
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
