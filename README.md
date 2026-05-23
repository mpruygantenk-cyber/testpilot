# testpilot

**AI-powered pytest test case generator.**

Point testpilot at any Python file. It analyzes the AST to find functions,
classes, and branches, then uses an LLM to generate thorough pytest test
cases — with parametrize, exception testing, and edge case coverage.
Optionally runs the generated tests and produces a coverage gap report.

Built with Claude Code.

## Features

- **AST analysis** — extracts functions, methods, args, return types, branch counts
- **LLM test generation** — produces idiomatic pytest with fixtures, parametrize, mocks
- **Auto-execution** — runs generated tests in a subprocess and parses results
- **Coverage gap report** — identifies functions still missing tests (markdown output)
- **Multi-provider LLM** — Anthropic Claude, OpenAI GPT, or Xiaomi MiMo
- **Zero-execution analysis** — `analyze` command works without LLM or API key
- **Rich terminal UI** — syntax-highlighted previews, structured result tables

## Installation

```bash
git clone https://github.com/mpruygantenk-cyber/testpilot.git
cd testpilot
pip install -e .
```

## Quickstart

```bash
# 1. Analyze a file (no API key needed)
testpilot analyze examples/sample_module.py

# 2. Generate tests
export ANTHROPIC_API_KEY="sk-ant-..."
testpilot generate examples/sample_module.py -o tests/

# 3. Generate + run + report (all-in-one)
testpilot run examples/sample_module.py --report
```

## Commands

### `testpilot analyze <file>`

Parse the AST and display functions, methods, branch counts, and imports.
No LLM call — works offline.

```
$ testpilot analyze examples/sample_module.py

    Module Analysis
╭──────────────────────────────────────────────────╮
│ examples/sample_module.py — 76 lines             │
╰──────────────────────────────────────────────────╯

           Top-Level Functions
┌────────────┬──────────────────┬──────────┬───────┐
│ Name       │ Args             │ Branches │ Lines │
├────────────┼──────────────────┼──────────┼───────┤
│ add        │ a, b             │ 0        │ 1-3   │
│ divide     │ a, b             │ 1        │ 6-9   │
│ categorize │ value            │ 3        │ 12-18 │
│ fetch_user │ user_id          │ 2        │ 21-28 │
└────────────┴──────────────────┴──────────┴───────┘

        Class: Calculator
┌──────────┬──────────┬──────────┐
│ Method   │ Args     │ Branches │
├──────────┼──────────┼──────────┤
│ __init__ │ self, .. │ 0        │
│ add      │ self, .. │ 0        │
│ subtract │ self, .. │ 0        │
│ reset    │ self     │ 0        │
└──────────┴──────────┴──────────┘

10 testable functions found.
```

### `testpilot generate <file>`

Generate pytest test cases and write them to a file.

```
$ testpilot generate examples/sample_module.py -o tests/
Analyzing examples/sample_module.py ...
Generating tests with anthropic ...
Generated: tests/test_sample_module.py
2450 chars, 92 lines

[Syntax-highlighted preview of generated test code]
```

### `testpilot run <file>`

Full pipeline: analyze → generate → execute → report.

```
$ testpilot run examples/sample_module.py --report
Analyzing examples/sample_module.py ...
Generating tests with anthropic ...
Saved: tests/test_sample_module.py
Running pytest ...

        Test Results — 28 total
╭──────────────────────────────────────────╮
│ Passed: 25  Failed: 2  Errors: 1         │
│ Duration: 1.23s  Success: 89.3%          │
╰──────────────────────────────────────────╯

Coverage: 90.0% (9/10 functions)

Uncovered:
  - reset(self)

Report saved: tests/test_sample_module_report.md
```

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `TESTPILOT_LLM_PROVIDER` | `anthropic` | LLM backend |
| `ANTHROPIC_API_KEY` | — | Anthropic API key |
| `OPENAI_API_KEY` | — | OpenAI API key |
| `MIMO_API_KEY` | — | MiMo API key |
| `MIMO_BASE_URL` | `https://100t.xiaomimimo.com/v1` | MiMo endpoint |
| `TESTPILOT_OUTPUT_DIR` | `tests` | Where to write generated tests |
| `TESTPILOT_MAX_TESTS` | `5` | Max test functions per source function |

## Roadmap

- [ ] Branch coverage via coverage.py integration (real line coverage)
- [ ] Incremental generation — only generate tests for changed functions
- [ ] Test quality scoring — flag flaky or trivial generated tests
- [ ] Multi-file context — understand imports when generating tests
- [ ] IDE integration (VS Code extension)
- [ ] Watch mode — re-run on file changes
- [ ] Mutation testing integration — verify test quality

## License

MIT License

Copyright (c) 2026 mpruygantenk-cyber

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
