"""LLM-powered pytest test case generation.

Why: The LLM reads structured AST analysis (not raw source) and produces
focused pytest functions. Few-shot examples steer it toward idiomatic
patterns: fixtures, parametrize, edge cases, and exception testing.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional

from .analyzer import FunctionInfo, ModuleInfo
from .config import Config
from .llm import LLM, LLMError, build_llm

_SYSTEM_PROMPT = """\
You are a pytest test generator. Generate thorough test cases for the Python
function described below.

Rules:
- Output ONLY valid Python code. No markdown, no explanations.
- Use pytest. Import pytest and the module under test.
- For each function, write a class named Test<FunctionName>.
- Include tests for: happy path, edge cases, None/empty inputs, type errors,
  and any branches (if/else/try) the function contains.
- Use @pytest.mark.parametrize when testing multiple inputs.
- Use pytest.raises() for expected exceptions.
- Mock external dependencies (APIs, file I/O) with unittest.mock.
- Every test method must have a short descriptive name.

Example output format:

import pytest
from mymodule import add

class TestAdd:
    def test_positive_numbers(self):
        assert add(2, 3) == 5

    def test_negative_numbers(self):
        assert add(-1, -2) == -3

    @pytest.mark.parametrize("a,b,expected", [(0,0,0), (0,5,5), (-1,1,0)])
    def test_edge_cases(self, a, b, expected):
        assert add(a, b) == expected

    def test_none_input_raises(self):
        with pytest.raises(TypeError):
            add(None, 5)
"""

_CODE_RE = re.compile(r"```(?:python)?\s*(.*?)\s*```", re.DOTALL)


def _build_function_prompt(func: FunctionInfo, module_name: str) -> str:
    """Describe one function for the LLM."""
    parts: List[str] = []
    parts.append(f"Module: {module_name}")
    parts.append(f"Function: {func.name}")
    parts.append(f"Args: ({', '.join(func.args)})")
    if func.returns:
        parts.append(f"Returns: {func.returns}")
    if func.docstring:
        parts.append(f"Docstring: {func.docstring}")
    if func.decorators:
        parts.append(f"Decorators: {', '.join(func.decorators)}")
    parts.append(f"Async: {'yes' if func.is_async else 'no'}")
    parts.append(f"Method: {'yes' if func.is_method else 'no'}")
    parts.append(f"Branches: {func.branch_count} (if/else/try/loop paths)")
    return "\n".join(parts)


def generate_tests(
    module_info: ModuleInfo,
    cfg: Config,
    llm: Optional[LLM] = None,
) -> str:
    """Generate pytest code for all functions and methods in *module_info*.

    Returns the complete test file content as a string.
    """
    if llm is None:
        llm = build_llm(cfg)

    module_name = module_info.filepath.rstrip(".py").replace("/", ".").replace("\\", ".")

    # Collect all testable functions
    all_funcs: List[FunctionInfo] = list(module_info.functions)
    for cls in module_info.classes:
        all_funcs.extend(cls.methods)

    if not all_funcs:
        return (
            "# No testable functions found in the module.\n"
            "# Add functions or classes to generate tests.\n"
        )

    # Limit to avoid huge prompts
    funcs_to_test = all_funcs[:10]

    prompt_parts: List[str] = []
    for func in funcs_to_test:
        prompt_parts.append(_build_function_prompt(func, module_name))

    user_msg = (
        "Generate pytest tests for these functions:\n\n"
        + "\n\n".join(prompt_parts)
        + "\n\nInclude proper imports. Use the module path: "
        + module_info.filepath
    )

    messages: List[Dict[str, str]] = [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user", "content": user_msg},
    ]

    try:
        raw = llm.chat(messages).strip()
    except LLMError as exc:
        return f"# LLM generation failed: {exc}\n"

    # Tolerant parsing: extract code from markdown fences if present
    m = _CODE_RE.search(raw)
    if m:
        return m.group(1).strip()

    # If no fences, use as-is (but strip trailing markdown)
    cleaned = raw.replace("```python", "").replace("```", "").strip()
    return cleaned
