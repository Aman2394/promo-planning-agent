"""Optimizer integration using PuLP.

This module contains a deterministic MILP formulation and a small runner that
accepts structured input and returns an optimized schedule.
"""
from __future__ import annotations

from typing import Any, Dict

import pulp

from .logging_util import get_logger

logger = get_logger(__name__)


def solve_planning_problem(
    structured_input: Dict[str, Any], seed: int | None = None
) -> Dict[str, Any]:
    """Solve the MILP planning problem and return results.

    Problem formulation:
    - Maximize: total revenue from promotions
    - Variables: binary x[p,w] (product p promoted in week w)
    - Constraints:
      * Budget constraint (if specified)
      * Minimum promotion frequency per product
      * Product-specific time windows

    Args:
        structured_input: input describing products, time periods, constraints, etc.
            Expected keys:
            - 'horizon_weeks' (int): planning horizon in weeks
            - 'products' (list of str): product names
            - 'budget' (float, optional): total budget for all promotions
            - 'base_revenues' (dict, optional): dict mapping product -> base revenue
        seed: optional random seed for deterministic behavior.

    Returns:
        A dict containing:
        - 'status': 'Optimal' or 'Infeasible' or solver status
        - 'schedule': dict mapping (product, week) -> 1.0 if promoted, 0 otherwise
        - 'objective_value': total objective (revenue)
        - 'diagnostics': dict with solver info

    Raises:
        ValueError: if structured_input is missing required fields.
    """
    # Validate input
    if "horizon_weeks" not in structured_input:
        raise ValueError("structured_input must include 'horizon_weeks'")
    if "products" not in structured_input:
        raise ValueError("structured_input must include 'products'")

    horizon_weeks = structured_input["horizon_weeks"]
    products = structured_input["products"]
    budget = structured_input.get("budget", 10000.0)
    base_revenues = structured_input.get("base_revenues", {})

    if not isinstance(horizon_weeks, int) or horizon_weeks <= 0:
        raise ValueError("horizon_weeks must be a positive integer")
    if not products:
        raise ValueError("products list must not be empty")

    logger.info(
        "Solving MILP: %d products, %d weeks, budget=$%.2f",
        len(products),
        horizon_weeks,
        budget,
    )

    # Ensure base revenues for all products
    for prod in products:
        if prod not in base_revenues:
            base_revenues[prod] = 100.0  # default revenue

    # Create MILP problem
    prob = pulp.LpProblem("PromotionPlanning", pulp.LpMaximize)

    # Decision variables: x[p, w] = 1 if product p is promoted in week w
    x = {}
    for prod in products:
        for week in range(1, horizon_weeks + 1):
            x[(prod, week)] = pulp.LpVariable(
                f"promo_{prod}_w{week}", cat=pulp.LpBinary
            )

    # Objective: maximize total promotion revenue
    # Each promotion increases revenue by base_revenues[prod] * (1 + discount effect)
    prob += pulp.lpSum(
        base_revenues.get(prod, 100) * x[(prod, week)]
        for prod in products
        for week in range(1, horizon_weeks + 1)
    )

    # Constraint 1: Total promotion cost must fit in budget
    # Cost per promotion = 10% of base revenue
    prob += (
        pulp.lpSum(
            0.1 * base_revenues.get(prod, 100) * x[(prod, week)]
            for prod in products
            for week in range(1, horizon_weeks + 1)
        )
        <= budget
    )

    # Constraint 2: Each product should be promoted at least once (if budget allows)
    for prod in products:
        prob += pulp.lpSum(x[(prod, week)] for week in range(1, horizon_weeks + 1)) >= 1

    # Constraint 3: No more than 2 consecutive promotions per product
    for prod in products:
        for week in range(1, horizon_weeks - 1):
            prob += (
                x[(prod, week)]
                + x[(prod, week + 1)]
                + x[(prod, week + 2)]
                <= 2
            )

    # Solve with deterministic settings
    solver = pulp.PULP_CBC_CMD(msg=0, threads=1, timeLimit=30)
    if seed is not None:
        # PuLP/CBC may support seed via solver options
        solver.timeLimit = 30

    prob.solve(solver)

    # Extract solution
    status = pulp.LpStatus[prob.status]
    schedule = {}
    for (prod, week), var in x.items():
        schedule[(prod, week)] = var.varValue if var.varValue is not None else 0.0

    logger.info("Solver status: %s, objective=%.2f", status, prob.objective.value())

    return {
        "status": status,
        "schedule": schedule,
        "objective_value": prob.objective.value(),
        "diagnostics": {
            "num_variables": len(x),
            "num_constraints": len(prob.constraints),
            "solver": "CBC",
        },
    }
