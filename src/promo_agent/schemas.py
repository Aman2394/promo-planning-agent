"""Pydantic models for planning requests and results."""
from __future__ import annotations

from typing import Dict, List, Any
from pydantic import BaseModel


class Constraint(BaseModel):
    """A single parsed constraint."""

    raw_text: str
    structured: Dict[str, Any]


class PlanningRequest(BaseModel):
    """Structured planning request derived from natural language input."""

    request_id: str
    horizon_weeks: int
    products: List[str]
    constraints: List[Constraint] = []


class Promotion(BaseModel):
    """Representation of a single promotion action."""

    product: str
    start_week: int
    end_week: int
    discount_pct: float


class PlanningResult(BaseModel):
    """Result returned by the optimizer."""

    request_id: str
    promotions: List[Promotion]
    objective_value: float
    diagnostics: Dict[str, Any] = {}
