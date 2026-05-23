"""Configuration from environment variables with sensible defaults.

Why: Centralise LLM settings and output paths so every module reads
the same configuration surface.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Config:
    """All user-facing settings sourced from environment variables."""

    llm_provider: str = field(
        default_factory=lambda: os.getenv("TESTPILOT_LLM_PROVIDER", "anthropic")
    )

    # Anthropic
    anthropic_api_key: Optional[str] = field(
        default_factory=lambda: os.getenv("ANTHROPIC_API_KEY")
    )
    anthropic_model: str = field(
        default_factory=lambda: os.getenv("TESTPILOT_ANTHROPIC_MODEL", "claude-sonnet-4-6")
    )

    # OpenAI
    openai_api_key: Optional[str] = field(
        default_factory=lambda: os.getenv("OPENAI_API_KEY")
    )
    openai_model: str = field(
        default_factory=lambda: os.getenv("TESTPILOT_OPENAI_MODEL", "gpt-4o")
    )

    # MiMo
    mimo_api_key: Optional[str] = field(
        default_factory=lambda: os.getenv("MIMO_API_KEY")
    )
    mimo_base_url: str = field(
        default_factory=lambda: os.getenv("MIMO_BASE_URL", "https://100t.xiaomimimo.com/v1")
    )
    mimo_model: str = field(
        default_factory=lambda: os.getenv("MIMO_MODEL", "mimo")
    )

    # Output
    output_dir: str = field(
        default_factory=lambda: os.getenv("TESTPILOT_OUTPUT_DIR", "tests")
    )
    max_tests_per_function: int = field(
        default_factory=lambda: int(os.getenv("TESTPILOT_MAX_TESTS", "5"))
    )

    def warnings(self) -> List[str]:
        issues: List[str] = []
        if self.llm_provider == "anthropic" and not self.anthropic_api_key:
            issues.append("ANTHROPIC_API_KEY not set — generation will fail")
        if self.llm_provider == "openai" and not self.openai_api_key:
            issues.append("OPENAI_API_KEY not set — generation will fail")
        return issues
