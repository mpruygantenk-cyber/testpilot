"""AST-based source code analysis for test generation.

Why: Before generating tests the LLM needs to know what to test.
Parsing the AST gives us function signatures, class structures,
branch points, and import context — all without executing anything.
"""
from __future__ import annotations

import ast
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class FunctionInfo:
    """Summary of one function or method extracted from the AST."""

    name: str
    args: List[str]
    returns: Optional[str]
    docstring: Optional[str]
    decorators: List[str]
    is_async: bool
    is_method: bool
    line_start: int
    line_end: int
    branch_count: int  # if/elif/else/try/for/while


@dataclass
class ClassInfo:
    """Summary of one class."""

    name: str
    methods: List[FunctionInfo]
    base_classes: List[str]
    line_start: int
    line_end: int


@dataclass
class ModuleInfo:
    """Full analysis of a Python source file."""

    filepath: str
    imports: List[str]
    functions: List[FunctionInfo]
    classes: List[ClassInfo]
    top_level_code: bool
    total_lines: int


class BranchCounter(ast.NodeVisitor):
    """Count branch points in a function body."""

    def __init__(self) -> None:
        self.count = 0

    def visit_If(self, node: ast.If) -> None:
        self.count += 1 + len(node.orelse)  # if + elif branches
        self.generic_visit(node)

    def visit_Try(self, node: ast.Try) -> None:
        self.count += 1 + len(node.handlers)
        self.generic_visit(node)

    def visit_For(self, node: ast.For) -> None:
        self.count += 1
        self.generic_visit(node)

    def visit_While(self, node: ast.While) -> None:
        self.count += 1
        self.generic_visit(node)


def _count_branches(node: ast.AST) -> int:
    counter = BranchCounter()
    counter.visit(node)
    return counter.count


def _extract_docstring(node: ast.AST) -> Optional[str]:
    return ast.get_docstring(node)


def _extract_function(func: ast.FunctionDef, is_method: bool = False) -> FunctionInfo:
    args: List[str] = []
    for arg in func.args.args:
        args.append(arg.arg)
    if func.args.vararg:
        args.append(f"*{func.args.vararg.arg}")
    if func.args.kwarg:
        args.append(f"**{func.args.kwarg.arg}")

    returns: Optional[str] = None
    if func.returns:
        returns = ast.unparse(func.returns) if hasattr(ast, "unparse") else str(func.returns)

    decorators: List[str] = []
    for dec in func.decorator_list:
        if isinstance(dec, ast.Name):
            decorators.append(dec.id)
        elif isinstance(dec, ast.Attribute):
            decorators.append(ast.unparse(dec) if hasattr(ast, "unparse") else str(dec))

    return FunctionInfo(
        name=func.name,
        args=args,
        returns=returns,
        docstring=_extract_docstring(func),
        decorators=decorators,
        is_async=isinstance(func, ast.AsyncFunctionDef),
        is_method=is_method,
        line_start=func.lineno,
        line_end=func.end_lineno or func.lineno,
        branch_count=_count_branches(func),
    )


def analyze_file(filepath: str) -> ModuleInfo:
    """Parse a Python file and return structured analysis for the LLM."""
    with open(filepath, encoding="utf-8") as fh:
        source = fh.read()
        total_lines = source.count("\n") + 1

    tree = ast.parse(source)

    imports: List[str] = []
    functions: List[FunctionInfo] = []
    classes: List[ClassInfo] = []
    top_level_code = False

    for node in ast.iter_child_nodes(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            imports.append(ast.unparse(node) if hasattr(ast, "unparse") else "...")
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(_extract_function(node))
        elif isinstance(node, ast.ClassDef):
            methods: List[FunctionInfo] = []
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    methods.append(_extract_function(item, is_method=True))
            bases = [ast.unparse(b) if hasattr(ast, "unparse") else str(b)
                     for b in node.bases]
            classes.append(ClassInfo(
                name=node.name,
                methods=methods,
                base_classes=bases,
                line_start=node.lineno,
                line_end=node.end_lineno or node.lineno,
            ))
        elif isinstance(node, ast.Expr):
            pass  # docstring / standalone expressions are fine
        else:
            top_level_code = True

    return ModuleInfo(
        filepath=filepath,
        imports=imports,
        functions=functions,
        classes=classes,
        top_level_code=top_level_code,
        total_lines=total_lines,
    )
