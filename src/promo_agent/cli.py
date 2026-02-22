"""Command-line interface for the promotion planning agent.

This module provides a thin CLI wrapper to invoke the agent from the command line.
"""
from __future__ import annotations

import sys
from typing import Optional

from .agent import PromoPlanningAgent
from .config import load_settings
from .logging_util import get_logger
from .memory import JsonFileStore

logger = get_logger(__name__)


def main(prompt: Optional[str] = None, use_local_llm: bool = False) -> None:
    """Run the promotion planning agent with an optional natural language prompt.

    If no prompt is provided, reads from stdin.

    Args:
        prompt: Optional user prompt containing natural-language constraints.
                If None, reads from stdin.
        use_local_llm: if True, attempt to use local LLM for parsing.
    """
    logger.info("Starting Promo Planning Agent CLI")

    try:
        # Load configuration from environment
        settings = load_settings()
        logger.debug("Loaded settings: solver_time_limit=%d, seed=%d",
                     settings.solver_time_limit, settings.solver_seed)

        if settings.local_llm_url:
            logger.info("Local LLM configured at: %s", settings.local_llm_url)
        if settings.openai_api_key:
            logger.info("OpenAI API key configured")

        # Initialize agent with file-based memory
        memory = JsonFileStore(storage_dir=".promo_agent_runs")
        agent = PromoPlanningAgent(config=settings, memory=memory)

        # Get prompt from argument or stdin
        if prompt is None:
            print("Enter promotion planning constraints (end with EOF):")
            prompt = sys.stdin.read().strip()

        if not prompt:
            print("Error: No prompt provided.")
            sys.exit(1)

        logger.info("Processing prompt: %s", prompt[:100])

        # Run planning with local LLM if requested
        result = agent.plan(prompt, use_local_llm=use_local_llm)

        # Generate and print explanation
        explanation = agent.explain(result)
        print("\n" + "=" * 60)
        print(explanation)
        print("=" * 60)
        print(f"\nRun ID: {result.request_id}")
        print(f"Diagnostics: {result.diagnostics}")

        logger.info("Planning complete. Run ID: %s", result.request_id)

    except (ValueError, OSError, RuntimeError) as e:
        logger.error("Fatal error: %s", e, exc_info=True)
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Promotion Planning AI Agent"
    )
    parser.add_argument(
        "prompt",
        nargs="?",
        default=None,
        help="Natural-language planning constraints (optional, reads stdin if omitted)",
    )
    parser.add_argument(
        "--local-llm",
        action="store_true",
        help="Use local LLM (Ollama) for constraint parsing if available",
    )
    args = parser.parse_args()
    main(prompt=args.prompt, use_local_llm=args.local_llm)
