"""Pytest runner and result parser.

Why: After generating tests, users want to run them immediately and see
what passed. Subprocess-based invocation keeps pytest isolated from the
testpilot process.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class TestResult:
    """Aggregated pytest run results."""

    total: int = 0
    passed: int = 0
    failed: int = 0
    errors: int = 0
    skipped: int = 0
    duration_seconds: float = 0.0
    failures: List[Dict[str, str]] = field(default_factory=list)

    @property
    def success_rate(self) -> float:
        if self.total == 0:
            return 0.0
        return self.passed / self.total


def run_pytest(
    test_file: str,
    verbose: bool = True,
    timeout: int = 60,
) -> TestResult:
    """Run pytest on *test_file* and return structured results.

    Writes test code to a temp file, runs pytest, parses the output,
    and returns a TestResult. The temp file is NOT cleaned up so the
    user can inspect it.
    """
    if not os.path.isfile(test_file):
        return TestResult(errors=1, failures=[{
            "test": "n/a",
            "message": f"Test file not found: {test_file}",
        }])

    args = [
        sys.executable, "-m", "pytest", test_file,
        "--tb=short",
    ]
    if verbose:
        args.append("-v")

    try:
        proc = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return TestResult(errors=1, failures=[{
            "test": "n/a",
            "message": f"pytest timed out after {timeout}s",
        }])

    return _parse_pytest_output(proc.stdout, proc.returncode)


def run_pytest_inline(
    test_code: str,
    verbose: bool = True,
    timeout: int = 60,
) -> TestResult:
    """Write *test_code* to a temp file and run pytest on it."""
    tmp = tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", delete=False, encoding="utf-8"
    )
    try:
        tmp.write(test_code)
        tmp.close()
        return run_pytest(tmp.name, verbose=verbose, timeout=timeout)
    finally:
        try:
            os.unlink(tmp.name)
        except OSError:
            pass


def _parse_pytest_output(stdout: str, returncode: int) -> TestResult:
    """Extract test counts and failure details from pytest stdout."""
    result = TestResult()

    # Parse the summary line: "= N passed, M failed in X.XXs =="
    import re
    summary_re = re.compile(
        r"(\d+)\s+passed[,]?\s*"
        r"(?:(\d+)\s+failed[,]?\s*)?"
        r"(?:(\d+)\s+errors?[,]?\s*)?"
        r"(?:(\d+)\s+skipped[,]?\s*)?"
        r"in\s+([\d.]+)s"
    )
    m = summary_re.search(stdout)
    if m:
        result.passed = int(m.group(1))
        result.failed = int(m.group(2) or 0)
        # errors may appear as part of "failed" or separately
        err_str = m.group(3)
        result.errors = int(err_str) if err_str else 0
        result.skipped = int(m.group(4) or 0)
        result.duration_seconds = float(m.group(5))

    result.total = result.passed + result.failed + result.errors + result.skipped

    # Parse individual failure details
    fail_re = re.compile(r"FAILED\s+(\S+)\s+-\s+(.+?)(?=\n=|\n_|\Z)", re.DOTALL)
    for fm in fail_re.finditer(stdout):
        result.failures.append({
            "test": fm.group(1),
            "message": fm.group(2).strip()[:300],
        })

    return result
