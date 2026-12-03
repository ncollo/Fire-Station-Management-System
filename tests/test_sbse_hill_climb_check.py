"""Checks whether SBSE (Search-Based Software Engineering) Hill Climbing is implemented.

This file does NOT modify the codebase. It inspects the existing source and test
files to check if a Hill Climbing algorithm (fitness function + neighbor search
loop / local search) exists anywhere in the current project.

Run directly for simple terminal PASS/FAIL output:
    python tests/test_sbse_hill_climb_check.py

Or run with pytest:
    pytest -s tests/test_sbse_hill_climb_check.py
"""

from __future__ import annotations

import ast
import inspect
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Directories/files representing the actual application source code
APP_SOURCE_FILES = [
    PROJECT_ROOT / "app.py",
    PROJECT_ROOT / "models.py",
    PROJECT_ROOT / "store.py",
    *(PROJECT_ROOT / "routes").glob("*.py"),
    *(PROJECT_ROOT / "services").glob("*.py"),
]

# Keywords that typically indicate a Hill Climbing / SBSE implementation
HILL_CLIMB_KEYWORDS = [
    "hill_climb",
    "hillclimb",
    "hill climb",
    "steepest_ascent",
    "local_search",
    "sbse",
]

SBSE_COMPONENT_PATTERNS = {
    "fitness_or_objective": re.compile(r"\b(fitness|objective_score|evaluate_candidate)\b", re.IGNORECASE),
    "neighbor_or_mutation": re.compile(r"\b(neighbor|neighbour|mutate|get_neighbors|generate_neighbors)\b", re.IGNORECASE),
}


def _existing_py_files(paths: list[Path]) -> list[Path]:
    """Filter to unique existing Python source files, excluding __init__.py."""
    return sorted({p for p in paths if p.exists() and p.is_file() and p.name != "__init__.py"})


def _scan_files_for_keywords(files: list[Path], keywords: list[str]) -> list[tuple[str, str]]:
    """Search each file case-insensitively for any Hill Climbing / SBSE keyword."""
    matches: list[tuple[str, str]] = []
    for path in files:
        content = path.read_text(encoding="utf-8", errors="ignore").lower()
        for kw in keywords:
            if kw in content:
                matches.append((str(path.relative_to(PROJECT_ROOT)), kw))
    return matches


def _scan_files_for_sbse_components(files: list[Path]) -> dict[str, list[str]]:
    """Search files for core SBSE building blocks (fitness/objective and neighbor/mutation)."""
    found: dict[str, list[str]] = {name: [] for name in SBSE_COMPONENT_PATTERNS}
    for path in files:
        content = path.read_text(encoding="utf-8", errors="ignore")
        for name, pattern in SBSE_COMPONENT_PATTERNS.items():
            if pattern.search(content):
                found[name].append(str(path.relative_to(PROJECT_ROOT)))
    return found


class TestApplicationHillClimbCheck:
    """Checks whether Hill Climbing is implemented in the application backend code."""

    def test_hill_climb_keywords_present_in_app_source(self):
        """TC-SBSE-01: Check whether any backend source file mentions Hill Climbing or SBSE.

        Input: Source text of app.py, models.py, store.py, routes/*.py, and services/*.py.
        Expected: At least one Hill Climbing / SBSE keyword match if implemented.
        """
        files = _existing_py_files(APP_SOURCE_FILES)
        matches = _scan_files_for_keywords(files, HILL_CLIMB_KEYWORDS)
        assert matches, (
            "No Hill Climbing / SBSE references found in application source files "
            f"({[str(f.relative_to(PROJECT_ROOT)) for f in files]})"
        )

    def test_fitness_and_neighbor_functions_present_in_app_source(self):
        """TC-SBSE-02: Check whether backend source defines both fitness and neighbor/mutation logic.

        Input: Backend Python source files scanned for fitness/objective and neighbor/mutation identifiers.
        Expected: Both SBSE building blocks exist if Hill Climbing is implemented in app source.
        """
        files = _existing_py_files(APP_SOURCE_FILES)
        components = _scan_files_for_sbse_components(files)
        has_both = bool(components["fitness_or_objective"] and components["neighbor_or_mutation"])
        assert has_both, (
            f"Missing SBSE components in app source: fitness={components['fitness_or_objective']}, "
            f"neighbors/mutation={components['neighbor_or_mutation']}"
        )

    def test_dispatch_service_algorithm_inspection(self):
        """TC-SBSE-03: Inspect services/dispatch_service.py AST for Hill Climbing vs deterministic sorting.

        Input: AST and source text of services/dispatch_service.py.
        Expected: A Hill Climbing function exists if dispatch optimization uses Hill Climbing
        (currently uses deterministic sorted() nearest-neighbor selection instead).
        """
        dispatch_path = PROJECT_ROOT / "services" / "dispatch_service.py"
        source = dispatch_path.read_text(encoding="utf-8")
        tree = ast.parse(source)

        func_names = [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
        uses_sorted = "sorted(" in source
        has_hill_climb_fn = any("hill" in name.lower() or "climb" in name.lower() for name in func_names)

        assert has_hill_climb_fn, (
            f"dispatch_service.py does NOT use Hill Climbing "
            f"(uses deterministic sorted()={uses_sorted}; functions={func_names})"
        )


class TestTestSuiteHillClimbCheck:
    """Checks whether an SBSE Hill-Climbing test generator exists in tests/."""

    def test_sbse_hill_climb_test_generator_exists_in_tests(self):
        """TC-SBSE-04: Check whether another test file implements an SBSE Hill Climbing test generator.

        Input: All other *.py files in tests/ (excluding this check script).
        Expected: At least one test file contains Hill Climbing keywords or fitness + neighbor logic.
        """
        other_test_files = [
            p
            for p in (PROJECT_ROOT / "tests").glob("*.py")
            if p.name != Path(__file__).name
        ]
        matches = _scan_files_for_keywords(other_test_files, HILL_CLIMB_KEYWORDS)
        components = _scan_files_for_sbse_components(other_test_files)
        has_sbse_tests = bool(
            matches or (components["fitness_or_objective"] and components["neighbor_or_mutation"])
        )
        assert has_sbse_tests, (
            "No SBSE Hill Climbing test generator found in tests/ "
            f"(checked {[p.name for p in other_test_files]})"
        )


def run_with_terminal_report() -> int:
    """Run all SBSE / Hill Climb checks and print clear PASS/FAIL results."""
    test_classes = [
        TestApplicationHillClimbCheck,
        TestTestSuiteHillClimbCheck,
    ]

    passed = 0
    failed = 0

    print("=== SBSE HILL CLIMB IMPLEMENTATION CHECK ===")
    for cls in test_classes:
        print(f"\n[{cls.__name__}]")
        instance = cls()
        for name, method in inspect.getmembers(instance, predicate=inspect.ismethod):
            if not name.startswith("test_"):
                continue
            try:
                method()
                passed += 1
                print(f"  [PASS] {name}")
            except AssertionError as exc:
                failed += 1
                print(f"  [FAIL] {name} -> {exc}")

    print(f"\nSUMMARY: {passed} passed, {failed} failed (total {passed + failed})")
    if failed > 0:
        print("VERDICT: SBSE Hill Climbing is NOT implemented in the current system yet.")
    else:
        print("VERDICT: SBSE Hill Climbing implementation detected.")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(run_with_terminal_report())
