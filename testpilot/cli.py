"""Command-line interface for testpilot.

Why: Three subcommands map the pipeline: analyze (AST only, no LLM),
generate (LLM produces test code), run (generate + execute + report).
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime
from typing import List, Optional

from . import __version__
from .analyzer import ModuleInfo, analyze_file
from .config import Config
from .generator import generate_tests
from .llm import LLMError
from .reporter import build_report, format_report_markdown
from .runner import run_pytest_inline


def _console():
    from rich.console import Console
    return Console()


# ------------------------------------------------------------------ analyze


def _handle_analyze(args: argparse.Namespace, cfg: Config) -> None:
    console = _console()
    filepath = os.path.abspath(args.file)

    if not os.path.isfile(filepath):
        console.print(f"[red]Error:[/red] file not found: {filepath}")
        sys.exit(1)

    console.print(f"[dim]Analyzing {filepath} ...[/dim]")
    info = analyze_file(filepath)

    from rich.panel import Panel
    from rich.table import Table

    console.print(Panel(
        f"[bold]{info.filepath}[/bold] — {info.total_lines} lines",
        title="Module Analysis",
    ))

    # Imports
    if info.imports:
        console.print("\n[bold]Imports:[/bold]")
        for imp in info.imports[:10]:
            console.print(f"  [dim]{imp}[/dim]")

    # Functions
    if info.functions:
        table = Table(title="Top-Level Functions")
        table.add_column("Name", style="cyan")
        table.add_column("Args", style="dim")
        table.add_column("Branches", style="yellow")
        table.add_column("Lines", style="dim")
        for f in info.functions:
            table.add_row(
                f.name,
                ", ".join(f.args),
                str(f.branch_count),
                f"{f.line_start}-{f.line_end}",
            )
        console.print(table)

    # Classes
    for cls in info.classes:
        table = Table(title=f"Class: {cls.name}")
        table.add_column("Method", style="cyan")
        table.add_column("Args", style="dim")
        table.add_column("Branches", style="yellow")
        for m in cls.methods:
            table.add_row(m.name, ", ".join(m.args), str(m.branch_count))
        console.print(table)

    all_funcs = len(info.functions) + sum(len(c.methods) for c in info.classes)
    console.print(f"\n[dim]{all_funcs} testable functions found.[/dim]")


# ------------------------------------------------------------------ generate


def _handle_generate(args: argparse.Namespace, cfg: Config) -> None:
    console = _console()
    filepath = os.path.abspath(args.file)

    if not os.path.isfile(filepath):
        console.print(f"[red]Error:[/red] file not found: {filepath}")
        sys.exit(1)

    if args.provider:
        cfg.llm_provider = args.provider

    for w in cfg.warnings():
        console.print(f"[yellow]Warning:[/yellow] {w}")

    console.print(f"[dim]Analyzing {filepath} ...[/dim]")
    info = analyze_file(filepath)

    console.print(f"[dim]Generating tests with {cfg.llm_provider} ...[/dim]")
    try:
        test_code = generate_tests(info, cfg)
    except (LLMError, ValueError) as exc:
        console.print(f"[red]Generation failed:[/red] {exc}")
        sys.exit(1)

    # Write to output file
    out_dir = args.output_dir or cfg.output_dir
    os.makedirs(out_dir, exist_ok=True)

    base = os.path.splitext(os.path.basename(filepath))[0]
    out_path = os.path.join(out_dir, f"test_{base}.py")

    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(test_code)

    console.print(f"[green]Generated:[/green] {out_path}")
    console.print(f"[dim]{len(test_code)} chars, {test_code.count(chr(10)) + 1} lines[/dim]")

    # Show preview
    if not args.quiet:
        from rich.syntax import Syntax
        console.print()
        preview = test_code[:1500]
        if len(test_code) > 1500:
            preview += "\n\n# ... truncated"
        console.print(Syntax(preview, "python", theme="monokai", line_numbers=True))


# ------------------------------------------------------------------ run


def _handle_run(args: argparse.Namespace, cfg: Config) -> None:
    console = _console()
    filepath = os.path.abspath(args.file)

    if not os.path.isfile(filepath):
        console.print(f"[red]Error:[/red] file not found: {filepath}")
        sys.exit(1)

    if args.provider:
        cfg.llm_provider = args.provider

    for w in cfg.warnings():
        console.print(f"[yellow]Warning:[/yellow] {w}")

    # Analyze
    console.print(f"[dim]Analyzing {filepath} ...[/dim]")
    info = analyze_file(filepath)

    # Generate
    console.print(f"[dim]Generating tests with {cfg.llm_provider} ...[/dim]")
    try:
        test_code = generate_tests(info, cfg)
    except (LLMError, ValueError) as exc:
        console.print(f"[red]Generation failed:[/red] {exc}")
        sys.exit(1)

    # Save
    out_dir = args.output_dir or cfg.output_dir
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.splitext(os.path.basename(filepath))[0]
    out_path = os.path.join(out_dir, f"test_{base}.py")
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(test_code)
    console.print(f"[green]Saved:[/green] {out_path}")

    # Run
    console.print(f"[dim]Running pytest ...[/dim]")
    result = run_pytest_inline(test_code, verbose=args.verbose, timeout=args.timeout)

    # Display results
    from rich.panel import Panel

    color = "green" if result.failed == 0 and result.errors == 0 else "red"
    console.print(Panel(
        f"Passed: [bold green]{result.passed}[/bold green]  "
        f"Failed: [bold red]{result.failed}[/bold red]  "
        f"Errors: [bold red]{result.errors}[/bold red]  "
        f"Duration: {result.duration_seconds:.2f}s  "
        f"Success: {result.success_rate:.1%}",
        title=f"Test Results — {result.total} total",
        border_style=color,
    ))

    if result.failures:
        console.print("\n[bold red]Failures:[/bold red]")
        for f in result.failures[:5]:
            console.print(f"  [red]FAILED[/red] [cyan]{f['test']}[/cyan]")
            console.print(f"  [dim]{f['message'][:200]}[/dim]")

    # Build coverage report
    report = build_report(info, test_code, result)
    console.print(f"\n[bold]Coverage:[/bold] {report.coverage_pct:.1f}% "
                  f"({report.tested_functions}/{report.total_functions} functions)")

    if report.uncovered:
        console.print("[yellow]Uncovered:[/yellow]")
        for f in report.uncovered:
            console.print(f"  [dim]- {f.name}({', '.join(f.args)})[/dim]")

    # Save report
    if args.report:
        report_md = format_report_markdown(report)
        report_path = out_path.replace(".py", "_report.md")
        with open(report_path, "w", encoding="utf-8") as fh:
            fh.write(report_md)
        console.print(f"[dim]Report saved: {report_path}[/dim]")


# ------------------------------------------------------------------ main


def main(argv: Optional[List[str]] = None) -> None:
    parser = argparse.ArgumentParser(
        prog="testpilot",
        description="AI-powered pytest test case generator.",
    )
    parser.add_argument(
        "--version", action="version", version=f"testpilot {__version__}"
    )
    sub = parser.add_subparsers(dest="command", title="commands")

    # ---- analyze ----
    p_analyze = sub.add_parser("analyze", help="Analyze a Python file (AST only, no LLM)")
    p_analyze.add_argument("file", help="Path to Python file")

    # ---- generate ----
    p_gen = sub.add_parser("generate", help="Generate pytest test cases for a Python file")
    p_gen.add_argument("file", help="Path to Python file")
    p_gen.add_argument("-o", "--output-dir", help="Output directory (default: tests/)")
    p_gen.add_argument("-q", "--quiet", action="store_true", help="Skip preview")
    p_gen.add_argument(
        "-p", "--provider", choices=["anthropic", "openai", "mimo"],
        help="Override LLM provider",
    )

    # ---- run ----
    p_run = sub.add_parser("run", help="Generate + execute tests + coverage report")
    p_run.add_argument("file", help="Path to Python file")
    p_run.add_argument("-o", "--output-dir", help="Output directory")
    p_run.add_argument("--report", action="store_true", default=True,
                       help="Save coverage report as markdown")
    p_run.add_argument("--timeout", type=int, default=60, help="pytest timeout (seconds)")
    p_run.add_argument("--verbose", action="store_true", default=True)
    p_run.add_argument(
        "-p", "--provider", choices=["anthropic", "openai", "mimo"],
        help="Override LLM provider",
    )

    args = parser.parse_args(argv if argv is not None else sys.argv[1:])

    if args.command is None:
        parser.print_help()
        return

    cfg = Config()

    if args.command == "analyze":
        _handle_analyze(args, cfg)
    elif args.command == "generate":
        _handle_generate(args, cfg)
    elif args.command == "run":
        _handle_run(args, cfg)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
