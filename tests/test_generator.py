"""Tests for LLM-powered test generation with StubLLM."""
from __future__ import annotations

from typing import Dict, List

import pytest

from testpilot.analyzer import FunctionInfo, ModuleInfo
from testpilot.config import Config
from testpilot.generator import _build_function_prompt, generate_tests
from testpilot.llm import LLM


class StubLLM(LLM):
    def __init__(self, response: str = "") -> None:
        self._response = response
        self.calls: List[List[Dict[str, str]]] = []

    def chat(self, messages: List[Dict[str, str]]) -> str:
        self.calls.append(messages)
        return self._response


STUB_CODE = """import pytest
from mymodule import greet

class TestGreet:
    def test_returns_hello(self):
        assert greet("World") == "Hello, World"

    def test_empty_string(self):
        assert greet("") == "Hello, "
"""


def _make_func(name="greet", args=None, branches=0) -> FunctionInfo:
    return FunctionInfo(
        name=name,
        args=args or ["name"],
        returns="str",
        docstring="Say hello.",
        decorators=[],
        is_async=False,
        is_method=False,
        line_start=1,
        line_end=3,
        branch_count=branches,
    )


def _make_module(funcs=None) -> ModuleInfo:
    if funcs is None:
        funcs = [_make_func()]
    return ModuleInfo(
        filepath="/src/mymodule.py",
        imports=["import os"],
        functions=funcs,
        classes=[],
        top_level_code=False,
        total_lines=20,
    )


class TestBuildFunctionPrompt:
    def test_includes_name_and_args(self) -> None:
        func = _make_func()
        text = _build_function_prompt(func, "mymodule")
        assert "greet" in text
        assert "name" in text
        assert "Say hello" in text

    def test_includes_branch_count(self) -> None:
        func = _make_func(branches=4)
        text = _build_function_prompt(func, "mymodule")
        assert "Branches: 4" in text


class TestGenerateTests:
    def test_returns_string(self) -> None:
        cfg = Config()
        llm = StubLLM(STUB_CODE)
        info = _make_module()
        result = generate_tests(info, cfg, llm=llm)
        assert isinstance(result, str)
        assert "TestGreet" in result

    def test_strips_markdown_fences(self) -> None:
        cfg = Config()
        llm = StubLLM("```python\nimport pytest\n\ndef test_x():\n    pass\n```")
        info = _make_module()
        result = generate_tests(info, cfg, llm=llm)
        assert "```" not in result
        assert "def test_x" in result

    def test_no_functions_returns_placeholder(self) -> None:
        cfg = Config()
        llm = StubLLM()
        info = _make_module(funcs=[])
        result = generate_tests(info, cfg, llm=llm)
        assert "No testable functions" in result

    def test_sends_module_info_to_llm(self) -> None:
        cfg = Config()
        llm = StubLLM("import pytest\n\ndef test_greet():\n    assert True")
        info = _make_module()
        generate_tests(info, cfg, llm=llm)
        # Verify the prompt contains function info
        user_msg = llm.calls[0][1]["content"]
        assert "greet" in user_msg
        assert "name" in user_msg
