"""Dynamic discovery for per-day generality audit specifications."""

from __future__ import annotations

import hashlib
import importlib
import importlib.util
import re
import sys
from pathlib import Path
from types import ModuleType

from scripts.generality.spec import DayAuditSpec

DAY_FILENAME_RE = re.compile(r"^day_(\d+)$")


def _load_day_module(
    path: Path,
    module_name: str,
    use_package_import: bool,
) -> ModuleType:
    """Import a day specification module either via package or file path.

    Args:
        path: Path to the day_*.py file.
        module_name: Fully qualified module name to bind.
        use_package_import: Whether to use importlib.import_module directly.

    Returns:
        The loaded module object.

    Raises:
        RuntimeError: If importlib cannot construct a spec or loader.
        ValueError: If importing or executing the day module raises an error.
    """
    if use_package_import:
        try:
            return importlib.import_module(module_name)
        except Exception as exc:
            raise ValueError(
                f"Failed to import day module {path}: {type(exc).__name__}: {exc}"
            ) from exc

    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load module spec from {path}")
    module = importlib.util.module_from_spec(spec)
    # Register before exec so postponed annotations and dataclasses resolve.
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        sys.modules.pop(module_name, None)
        raise ValueError(
            f"Failed to import day module {path}: {type(exc).__name__}: {exc}"
        ) from exc
    except BaseException:
        sys.modules.pop(module_name, None)
        raise
    return module


def discover_days(
    days_dir: Path | None = None,
    package_name: str = "scripts.generality.days",
) -> dict[int, DayAuditSpec]:
    """Discover and validate all day_*.py audit specs in a directory.

    Scans day_*.py files in sorted filename order, imports each module, calls
    get_spec(), checks that spec.day matches the filename number, and rejects
    duplicate day numbers.

    Args:
        days_dir: Directory containing day_*.py modules. Defaults to this
            package's directory.
        package_name: Package prefix used when naming imported modules. When
            a custom days_dir is passed with the default package_name, a
            hashed private namespace is used so real package entries in
            sys.modules are not overwritten.

    Returns:
        Mapping from integer day number to its DayAuditSpec, sorted by day.
        Returns an empty dict when no day_*.py files exist.

    Raises:
        FileNotFoundError: If days_dir does not exist.
        TypeError: If get_spec() is missing/non-callable or returns a
            non-DayAuditSpec object.
        ValueError: If a filename is malformed, importing or executing a day
            module fails, spec.day disagrees with the filename, or a day is
            duplicated.
    """
    default_dir = Path(__file__).resolve().parent
    target_dir = default_dir if days_dir is None else days_dir.resolve()
    if not target_dir.is_dir():
        raise FileNotFoundError(f"Days directory does not exist: {target_dir}")

    use_package_import = target_dir == default_dir and package_name == __name__
    if not use_package_import and package_name == __name__:
        dir_hash = hashlib.sha256(str(target_dir).encode("utf-8")).hexdigest()[:12]
        effective_package = f"_aoc_generality_days_{dir_hash}"
    else:
        effective_package = package_name
    specs: dict[int, DayAuditSpec] = {}

    for path in sorted(target_dir.glob("day_*.py")):
        match = DAY_FILENAME_RE.fullmatch(path.stem)
        if match is None:
            raise ValueError(
                f"Invalid day module filename {path.name!r}; expected day_<number>.py"
            )
        filename_day = int(match.group(1))
        module_name = f"{effective_package}.{path.stem}"
        module = _load_day_module(path, module_name, use_package_import)

        get_spec = getattr(module, "get_spec", None)
        if not callable(get_spec):
            raise TypeError(f"Module {path.name!r} must define callable get_spec()")

        try:
            spec = get_spec()
        except Exception as exc:
            raise ValueError(
                f"Failed to execute get_spec() in {path}: {type(exc).__name__}: {exc}"
            ) from exc
        if not isinstance(spec, DayAuditSpec):
            raise TypeError(
                f"Module {path.name!r} get_spec() returned "
                f"{type(spec).__name__}, expected DayAuditSpec"
            )
        if spec.day != filename_day:
            raise ValueError(
                f"Module {path.name!r} defines spec.day={spec.day}, "
                f"which does not match filename day {filename_day}"
            )
        if spec.day in specs:
            raise ValueError(f"Duplicate day spec for day {spec.day} in {path.name!r}")
        specs[spec.day] = spec

    return dict(sorted(specs.items()))
