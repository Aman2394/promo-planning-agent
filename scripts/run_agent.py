"""Development runner for the promotion planning agent.

Example usage:
    python scripts/run_agent.py "plan promotions for products A, B, C with budget of $5000"
"""
from __future__ import annotations

import sys
from pathlib import Path

# Add src/ to path for imports
src_dir = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(src_dir))

from promo_agent import cli


def main() -> None:
    """Run the agent CLI."""
    cli.main()


if __name__ == "__main__":
    main()
