"""High-level agent orchestration for promotion planning.

This module orchestrates LLM reasoning, tool calls, optimization, and explanation
generation.
"""
from __future__ import annotations

import os
import uuid
from typing import Any, Dict

from . import tools
from .config import Settings
from .logging_util import get_logger
from .memory import MemoryStore, InMemoryStore
from .optimizer import solve_planning_problem
from .schemas import Constraint, PlanningRequest, PlanningResult, Promotion

logger = get_logger(__name__)


class PromoPlanningAgent:
    """Orchestrates the full promotion planning flow.

    Responsibilities:
    - parse natural-language constraints into a PlanningRequest
    - call tools (LLM, parsers)
    - call the optimizer
    - produce explanations and persist memory
    """

    def __init__(
        self,
        config: Settings,
        memory: MemoryStore | None = None,
    ) -> None:
        """Create a new agent instance.

        Args:
            config: runtime configuration (Settings instance).
            memory: optional MemoryStore for persistence (defaults to InMemoryStore).
        """
        self.config = config
        self.memory = memory or InMemoryStore()
        logger.info("Initialized PromoPlanningAgent")

    def plan(self, nl_prompt: str, use_local_llm: bool = False) -> PlanningResult:
        """Run a planning job from a natural-language prompt and return a PlanningResult.

        Flow:
        1. Parse natural-language prompt into constraints (optionally using LLM)
        2. Build a PlanningRequest
        3. Call the optimizer
        4. Convert results to PlanningResult
        5. Persist to memory

        Args:
            nl_prompt: natural-language constraint prompt from user.
            use_local_llm: if True, try to use local LLM (Ollama) for parsing.

        Returns:
            A PlanningResult with the optimized promotion schedule.

        Raises:
            ValueError: if the prompt cannot be parsed or optimization fails.
        """
        if not nl_prompt or not nl_prompt.strip():
            raise ValueError("nl_prompt cannot be empty")

        run_id = str(uuid.uuid4())
        logger.info("Starting planning run: %s", run_id)

        # Step 1: Parse natural-language constraints
        # Priority: local LLM > OpenAI LLM > regex
        local_llm_url = os.environ.get("LOCAL_LLM_URL")
        use_openai_llm = self.config.openai_api_key is not None

        parsed = tools.parse_constraints(
            nl_prompt,
            api_key=self.config.openai_api_key if use_openai_llm else None,
            use_llm=use_openai_llm,
            local_llm_url=local_llm_url if use_local_llm else None,
        )
        logger.debug("Parsed constraints: %s", parsed)

        # Step 2: Build structured request
        horizon_weeks = parsed.get("horizon_weeks", 12)
        products = parsed.get("products", ["product_a", "product_b", "product_c"])
        budget = parsed.get("budget", 5000.0)

        constraints = [Constraint(raw_text=nl_prompt, structured=parsed)]
        request = PlanningRequest(
            request_id=run_id,
            horizon_weeks=horizon_weeks,
            products=products,
            constraints=constraints,
        )
        logger.info(
            "Built PlanningRequest: %d products, %d weeks",
            len(request.products),
            request.horizon_weeks,
        )

        # Step 3: Call optimizer
        opt_input = {
            "horizon_weeks": request.horizon_weeks,
            "products": request.products,
            "budget": budget,
            "base_revenues": {prod: 150.0 for prod in request.products},
        }
        opt_output = solve_planning_problem(opt_input, seed=self.config.solver_seed)
        logger.info(
            "Optimization complete: status=%s, objective=%.2f",
            opt_output["status"],
            opt_output["objective_value"],
        )

        # Step 4: Convert optimizer output to PlanningResult
        promotions = []
        for (prod, week), value in opt_output["schedule"].items():
            if value > 0.5:  # Binary var should be 0 or 1
                # Group consecutive weeks into promotion windows
                promotions.append(
                    Promotion(
                        product=prod,
                        start_week=week,
                        end_week=week,
                        discount_pct=15.0,
                    )
                )

        result = PlanningResult(
            request_id=run_id,
            promotions=promotions,
            objective_value=opt_output["objective_value"],
            diagnostics=opt_output["diagnostics"],
        )
        logger.info(
            "PlanningResult: %d promotions scheduled",
            len(result.promotions),
        )

        # Step 5: Persist to memory
        result_dict = result.model_dump()
        result_dict["input_prompt"] = nl_prompt
        self.memory.add_run(run_id, result_dict)
        logger.info("Persisted planning run %s to memory", run_id)

        return result

    def explain(self, result: PlanningResult, use_llm: bool = False) -> str:
        """Generate a human-friendly explanation of a PlanningResult.

        Two modes:
        1. Template-based (default): simple formatted explanation
        2. LLM-based (if use_llm=True): more natural explanation via LLM

        Args:
            result: the result to explain.
            use_llm: if True and API key available, use LLM for explanation.

        Returns:
            A formatted explanation string suitable for executive-level communication.
        """
        if use_llm and self.config.openai_api_key:
            return self._explain_llm(result)
        else:
            return self._explain_template(result)

    def _explain_template(self, result: PlanningResult) -> str:
        """Generate a template-based explanation."""
        if not result.promotions:
            explanation = (
                f"Run {result.request_id}: No promotions scheduled. "
                f"Check constraints and budget."
            )
        else:
            promo_summary = []
            for promo in result.promotions:
                promo_summary.append(
                    f"  - {promo.product}: weeks {promo.start_week}-{promo.end_week} "
                    f"({promo.discount_pct}% discount)"
                )

            explanation = (
                f"Promotion Plan (Run {result.request_id}):\n"
                f"Scheduled {len(result.promotions)} promotions.\n"
                f"Total Expected Revenue: ${result.objective_value:,.2f}\n"
                f"Schedule:\n"
                + "\n".join(promo_summary)
            )

        logger.debug("Generated template explanation: %s", explanation)
        return explanation

    def _explain_llm(self, result: PlanningResult) -> str:
        """Generate an LLM-based explanation.

        Uses the LLM to create a more natural, executive-friendly explanation.
        """
        promos_str = "\n".join(
            f"- {p.product}: weeks {p.start_week}-{p.end_week} ({p.discount_pct}% off)"
            for p in result.promotions
        )

        prompt = f"""You are an executive business analyst. Create a brief, professional 
summary of this promotion plan for stakeholders:

Promotions scheduled:
{promos_str}

Expected revenue impact: ${result.objective_value:,.2f}

Keep it concise (2-3 sentences) and highlight the business value."""

        try:
            explanation = tools.call_llm(
                prompt,
                api_key=self.config.openai_api_key,
                config={"temperature": 0.5, "max_tokens": 200},
            )
            logger.debug("Generated LLM explanation: %s", explanation)
            return explanation
        except RuntimeError as e:
            logger.warning("LLM explanation failed, falling back to template: %s", e)
            return self._explain_template(result)
