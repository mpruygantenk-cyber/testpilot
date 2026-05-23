"""Coverage gap analysis and markdown report generation.

Why: After generating and running tests, users need to know what's
still untested. The reporter cross-references AST analysis with test
results to highlight uncovered functions and branches.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional

from .analyzer import FunctionInfo, ModuleInfo
from .runner import TestResult


@dataclass
class CoverageReport:
    """Gap analysis: which functions have tests vs which don't."""

    filepath: str
    total_functions: int
    tested_functions: int
    uncovered: List[FunctionInfo]
    test_result: TestResult
    generated_at: str = field(
        default_factory=lambda: datetime.now().isoformat()
    )

    @property
    def coverage_pct(self) -> float:
        if self.total_functions == 0:
            return 100.0
        return (self.tested_functions / self.total_functions) * 100


def build_report(
    module_info: ModuleInfo,
    test_code: str,
    test_result: TestResult,
) -> CoverageReport:
    """Cross-reference *module_info* with *test_code* to find uncovered functions.

    Strategy: search the generated test code for each function/method name.
    A function is "tested" if its name appears in the test code.
    """
    all_funcs: List[FunctionInfo] = list(module_info.functions)
    for cls in module_info.classes:
        all_funcs.extend(cls.methods)

    uncovered: List[FunctionInfo] = []
    tested_count = 0

    for func in all_funcs:
        if func.name in test_code:
            tested_count += 1
        else:
            uncovered.append(func)

    return CoverageReport(
        filepath=module_info.filepath,
        total_functions=len(all_funcs),
        tested_functions=tested_count,
        uncovered=uncovered,
        test_result=test_result,
    )


def format_report_markdown(report: CoverageReport) -> str:
    """Render a CoverageReport as a Markdown string."""
    lines: List[str] = []
    lines.append(f"# TestPilot Report — {report.filepath}")
    lines.append(f"Generated: {report.generated_at}")
    lines.append("")

    lines.append("## Summary")
    lines.append(f"- **Functions analyzed:** {report.total_functions}")
    lines.append(f"- **Functions tested:** {report.tested_functions}")
    lines.append(f"- **Coverage:** {report.coverage_pct:.1f}%")
    lines.append("")

    tr = report.test_result
    lines.append("## Test Results")
    lines.append(f"- **Total:** {tr.total}")
    lines.append(f"- **Passed:** {tr.passed}")
    lines.append(f"- **Failed:** {tr.failed}")
    lines.append(f"- **Errors:** {tr.errors}")
    lines.append(f"- **Duration:** {tr.duration_seconds:.2f}s")
    lines.append(f"- **Success rate:** {tr.success_rate:.1%}")
    lines.append("")

    if report.uncovered:
        lines.append("## Uncovered Functions")
        lines.append("These functions have no generated tests:")
        lines.append("")
        for func in report.uncovered:
            lines.append(f"- `{func.name}({', '.join(func.args)})` "
                         f"({func.branch_count} branches)")
        lines.append("")

    if tr.failures:
        lines.append("## Test Failures")
        for f in tr.failures:
            lines.append(f"### `{f['test']}`")
            lines.append("```")
            lines.append(f["message"])
            lines.append("```")
            lines.append("")

    return "\n".join(lines)
