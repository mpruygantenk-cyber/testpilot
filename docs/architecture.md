# testpilot Architecture

## Data Flow

```
User
 │
 ├── testpilot analyze mymodule.py
 │    │
 │    ▼
 │  ┌──────────────┐
 │  │  analyzer.py │──▶ rich Table (functions, classes, branches)
 │  │  AST parse   │
 │  └──────────────┘
 │
 ├── testpilot generate mymodule.py
 │    │
 │    ▼
 │  ┌──────────────┐     ┌──────────────┐     ┌───────────┐
 │  │  analyzer.py │────▶│ generator.py │────▶│ test_*.py │
 │  │  AST→info    │     │ LLM→pytest   │     │ written   │
 │  └──────────────┘     └──────────────┘     └───────────┘
 │                              │
 │                              │ LLM (Anthropic/OpenAI/MiMo)
 │
 └── testpilot run mymodule.py
      │
      ▼
  ┌──────────────┐     ┌──────────────┐     ┌───────────┐
  │  analyzer.py │────▶│ generator.py │────▶│ runner.py │
  │  AST→info    │     │ LLM→code     │     │ pytest    │
  └──────────────┘     └──────────────┘     └───────────┘
                                                  │
                                                  │ TestResult
                                                  ▼
                                            ┌──────────────┐
                                            │ reporter.py  │
                                            │ coverage gap │
                                            │ markdown     │
                                            └──────────────┘
```

## Module Map

```
testpilot/
  cli.py           Entry point, argparse + rich (analyze/generate/run)
  config.py        Dataclass wiring env vars → app settings
  llm.py           LLM ABC + 3 backends (Anthropic, OpenAI, MiMo)
  analyzer.py      AST parser → ModuleInfo (functions, classes, branches)
  generator.py     LLM prompt builder → pytest code string
  runner.py        Subprocess pytest executor → TestResult
  reporter.py      Coverage gap analysis → markdown report
```

## Trade-offs

| Decision | Choice | Rationale | Alternative |
|----------|--------|-----------|-------------|
| Source analysis | AST (stdlib) | Zero dependencies, safe (no exec) | inspect module, type hints |
| Test generation | LLM few-shot | Handles arbitrary code patterns | Template-based, mutation testing |
| Test execution | Subprocess | Isolated, real pytest output | pytest.main() in-process |
| Branch counting | AST visitor | Accurate, language-aware | Regex heuristic |
| Coverage model | Function-name matching | Simple, fast, no imports needed | trace, coverage.py |
| LLM interface | Same ABC as other projects | Consistent mental model | — |
| Output format | pytest (unittest-compatible) | Ubiquitous, CI-friendly | Custom test harness |

## Prompt Strategy

The system prompt (`generator.py:_SYSTEM_PROMPT`) instructs the LLM to:

1. **Output only code** — no markdown, no explanations
2. **Use pytest patterns** — fixtures, parametrize, raises
3. **Cover branches** — for every if/else/try the function contains
4. **Test edge cases** — None, empty, boundary values
5. **Mock externals** — use unittest.mock for I/O

The user message includes structured function descriptions (not raw source)
to keep the prompt compact and focused on what matters for testing.
