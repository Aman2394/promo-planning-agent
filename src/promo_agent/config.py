"""Configuration helpers and defaults."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Dict


@dataclass
class Settings:
    """Runtime configuration for the agent.

    Use from environment variables or a configuration file.

    Attributes:
        openai_api_key: API key for OpenAI LLM calls (optional).
        local_llm_url: URL for local LLM endpoint (e.g., Ollama).
        solver_time_limit: Time limit in seconds for the MILP solver.
        solver_seed: Random seed for deterministic solver behavior.
    """

    openai_api_key: str | None = None
    local_llm_url: str | None = None
    solver_time_limit: int = 60
    solver_seed: int = 42

    def validate(self) -> None:
        """Validate settings and raise ValueError if invalid.

        Raises:
            ValueError: if any setting is invalid.
        """
        if self.solver_time_limit <= 0:
            raise ValueError("solver_time_limit must be > 0")
        if self.solver_seed < 0:
            raise ValueError("solver_seed must be >= 0")
        if self.local_llm_url and not self.local_llm_url.startswith(("http://", "https://")):
            raise ValueError("local_llm_url must be a valid HTTP(S) URL")


def load_settings(env: Dict[str, str] | None = None) -> Settings:
    """Load Settings from the provided environment mapping or os.environ.

    Priority:
    1. Provided env dict
    2. os.environ (if env is None)

    Args:
        env: optional mapping (e.g., os.environ) to load values from.
             If None, uses os.environ.

    Returns:
        Configured Settings instance.

    Raises:
        ValueError: if settings fail validation.
    """
    if env is None:
        env = os.environ

    openai_api_key = env.get("OPENAI_API_KEY")
    local_llm_url = env.get("LOCAL_LLM_URL")
    solver_time_limit = int(env.get("SOLVER_TIME_LIMIT", "60"))
    solver_seed = int(env.get("SOLVER_SEED", "42"))

    settings = Settings(
        openai_api_key=openai_api_key,
        local_llm_url=local_llm_url,
        solver_time_limit=solver_time_limit,
        solver_seed=solver_seed,
    )
    settings.validate()
    return settings
