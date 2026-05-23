"""Tests for AST-based Python code analyzer."""
from __future__ import annotations

import os
import tempfile

import pytest

from testpilot.analyzer import (
    ClassInfo,
    FunctionInfo,
    ModuleInfo,
    _count_branches,
    _extract_function,
    analyze_file,
)

SAMPLE_CODE = '''"""A test module."""

import os
from typing import List, Optional


def greet(name: str) -> str:
    """Say hello."""
    return f"Hello, {name}"


def process(items: List[int], threshold: int = 10) -> List[int]:
    result = []
    for item in items:
        if item > threshold:
            result.append(item)
        elif item < 0:
            pass
        else:
            result.append(item * 2)
    return result


class Counter:
    """A simple counter."""

    def __init__(self, start: int = 0) -> None:
        self._count = start

    def increment(self) -> int:
        self._count += 1
        return self._count

    def reset(self) -> None:
        self._count = 0
'''


@pytest.fixture
def sample_file():
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", delete=False, encoding="utf-8"
    ) as f:
        f.write(SAMPLE_CODE)
        path = f.name
    yield path
    os.unlink(path)


class TestAnalyzeFile:
    def test_returns_module_info(self, sample_file) -> None:
        info = analyze_file(sample_file)
        assert isinstance(info, ModuleInfo)
        assert info.filepath == sample_file

    def test_detects_functions(self, sample_file) -> None:
        info = analyze_file(sample_file)
        func_names = [f.name for f in info.functions]
        assert "greet" in func_names
        assert "process" in func_names

    def test_extracts_function_args(self, sample_file) -> None:
        info = analyze_file(sample_file)
        greet_fn = [f for f in info.functions if f.name == "greet"][0]
        assert greet_fn.args == ["name"]
        assert greet_fn.returns == "str"
        assert greet_fn.docstring == "Say hello."

    def test_detects_classes_and_methods(self, sample_file) -> None:
        info = analyze_file(sample_file)
        assert len(info.classes) == 1
        cls = info.classes[0]
        assert cls.name == "Counter"
        method_names = [m.name for m in cls.methods]
        assert "__init__" in method_names
        assert "increment" in method_names
        assert "reset" in method_names

    def test_marks_methods(self, sample_file) -> None:
        info = analyze_file(sample_file)
        cls = info.classes[0]
        init_method = [m for m in cls.methods if m.name == "__init__"][0]
        assert init_method.is_method is True

    def test_counts_branches(self, sample_file) -> None:
        info = analyze_file(sample_file)
        process_fn = [f for f in info.functions if f.name == "process"][0]
        # for loop (1) + if (1) + elif (1) + else (1) = 4
        assert process_fn.branch_count >= 2

    def test_extracts_imports(self, sample_file) -> None:
        info = analyze_file(sample_file)
        assert len(info.imports) >= 2

    def test_nonexistent_file_raises(self) -> None:
        with pytest.raises(FileNotFoundError):
            analyze_file("/no/such/file.py")


class TestBranchCounter:
    def test_simple_function_zero_branches(self) -> None:
        import ast
        tree = ast.parse("def f(): return 1")
        assert _count_branches(tree.body[0]) == 0

    def test_if_else_counts_branches(self) -> None:
        import ast
        tree = ast.parse("def f(x):\n  if x: return 1\n  else: return 2")
        assert _count_branches(tree.body[0]) == 2  # if + else (orelse)

    def test_try_except_counts(self) -> None:
        import ast
        tree = ast.parse("def f():\n  try: pass\n  except ValueError: pass")
        assert _count_branches(tree.body[0]) >= 1
