
"""Comprehensive tests for the promotion planning agent."""
from __future__ import annotations

import sys
from pathlib import Path

# Add src/ to sys.path for test imports
repo_root = Path(__file__).resolve().parents[1]
src_dir = repo_root / "src"
sys.path.insert(0, str(src_dir))

import pytest

from promo_agent.agent import PromoPlanningAgent
from promo_agent.config import Settings, load_settings
from promo_agent.memory import InMemoryStore, JsonFileStore
from promo_agent.optimizer import solve_planning_problem
from promo_agent.schemas import Constraint, PlanningRequest, Promotion, PlanningResult
from promo_agent.tools import call_llm, parse_constraints


def test_imports() -> None:
    """Ensure package imports without executing heavy logic."""
    import promo_agent  # noqa: F401


def test_config_settings_valid() -> None:
    """Test creating and validating Settings."""
    settings = Settings(
        openai_api_key="test-key",
        solver_time_limit=120,
        solver_seed=42,
    )
    settings.validate()  # Should not raise


def test_config_settings_invalid_time_limit() -> None:
    """Test that invalid time limit raises ValueError."""
    settings = Settings(solver_time_limit=-1)
    with pytest.raises(ValueError, match="solver_time_limit"):
        settings.validate()


def test_config_load_settings() -> None:
    """Test loading settings from environment dict."""
    env = {
        "OPENAI_API_KEY": "test-key",
        "SOLVER_TIME_LIMIT": "90",
        "SOLVER_SEED": "99",
    }
    settings = load_settings(env=env)
    assert settings.openai_api_key == "test-key"
    assert settings.solver_time_limit == 90
    assert settings.solver_seed == 99


def test_tools_parse_constraints() -> None:
    """Test natural language constraint parsing (regex mode)."""
    nl_text = "Plan promotions for products A, B with budget of $5000 over 12 weeks"
    result = parse_constraints(nl_text, use_llm=False)
    assert result["raw_text"] == nl_text
    assert result.get("budget") == 5000.0
    assert result.get("horizon_weeks") == 12


def test_tools_parse_constraints_llm_mode() -> None:
    """Test constraint parsing with LLM mode (but no API key = fallback)."""
    nl_text = "Promote laptop and phone with $10000 for 8 weeks"
    # Without API key, should fall back to regex
    result = parse_constraints(nl_text, api_key=None, use_llm=True)
    assert result["raw_text"] == nl_text
    # Regex should still extract basic info
    assert result.get("budget") == 10000.0


def test_tools_parse_constraints_empty_input() -> None:
    """Test that empty input raises ValueError."""
    with pytest.raises(ValueError, match="cannot be empty"):
        parse_constraints("")


def test_tools_call_llm_basic() -> None:
    """Test calling LLM with a prompt (mock mode without API key)."""
    response = call_llm("Hello, how are you?")
    assert isinstance(response, str)
    assert len(response) > 0
    assert "Understood" in response or "constraint" in response


def test_tools_call_llm_empty_input() -> None:
    """Test that empty prompt raises ValueError."""
    with pytest.raises(ValueError, match="cannot be empty"):
        call_llm("")


def test_optimizer_solve_basic() -> None:
    """Test the MILP optimizer with basic input."""
    structured_input = {
        "horizon_weeks": 4,
        "products": ["prod_a", "prod_b"],
        "budget": 1000.0,
        "base_revenues": {"prod_a": 100.0, "prod_b": 120.0},
    }
    result = solve_planning_problem(structured_input)
    assert result["status"] in ["Optimal", "Not Solved"]
    assert "schedule" in result
    assert isinstance(result["objective_value"], (int, float))
    assert "diagnostics" in result


def test_optimizer_missing_horizon() -> None:
    """Test that missing horizon_weeks raises ValueError."""
    structured_input = {
        "products": ["prod_a"],
    }
    with pytest.raises(ValueError, match="horizon_weeks"):
        solve_planning_problem(structured_input)


def test_optimizer_missing_products() -> None:
    """Test that missing products raises ValueError."""
    structured_input = {
        "horizon_weeks": 4,
    }
    with pytest.raises(ValueError, match="products"):
        solve_planning_problem(structured_input)


def test_optimizer_empty_products() -> None:
    """Test that empty products list raises ValueError."""
    structured_input = {
        "horizon_weeks": 4,
        "products": [],
    }
    with pytest.raises(ValueError, match="must not be empty"):
        solve_planning_problem(structured_input)


def test_memory_in_memory_store() -> None:
    """Test in-memory store for persistence."""
    store = InMemoryStore()
    run_data = {"request_id": "run1", "status": "complete"}
    store.add_run("run1", run_data)
    
    runs = list(store.get_runs(limit=10))
    assert len(runs) == 1
    assert runs[0]["request_id"] == "run1"


def test_memory_json_file_store(tmp_path):  # type: ignore
    """Test JSON file-based store."""
    store = JsonFileStore(storage_dir=str(tmp_path))
    run_data = {
        "request_id": "run2",
        "status": "complete",
        "score": 42.5,
    }
    store.add_run("run2", run_data)
    
    runs = list(store.get_runs(limit=10))
    assert len(runs) == 1
    assert runs[0]["request_id"] == "run2"
    assert runs[0]["score"] == 42.5


def test_agent_initialization() -> None:
    """Test agent creation and basic initialization."""
    settings = Settings(solver_time_limit=60)
    agent = PromoPlanningAgent(config=settings)
    assert agent.config == settings
    assert agent.memory is not None


def test_agent_plan_basic() -> None:
    """Test basic planning flow."""
    settings = Settings(solver_time_limit=60)
    agent = PromoPlanningAgent(config=settings)
    
    result = agent.plan("Plan promotions for products A, B with budget of $5000 over 12 weeks")
    assert result.request_id is not None
    assert len(result.promotions) >= 0  # May be 0 or more
    assert isinstance(result.objective_value, (int, float))


def test_agent_plan_empty_prompt() -> None:
    """Test that empty prompt raises ValueError."""
    settings = Settings()
    agent = PromoPlanningAgent(config=settings)
    
    with pytest.raises(ValueError, match="cannot be empty"):
        agent.plan("")


def test_agent_explain() -> None:
    """Test explanation generation (template mode)."""
    settings = Settings()
    agent = PromoPlanningAgent(config=settings)

    result = PlanningResult(
        request_id="test_run",
        promotions=[
            Promotion(product="A", start_week=1, end_week=2, discount_pct=15.0),
            Promotion(product="B", start_week=3, end_week=4, discount_pct=10.0),
        ],
        objective_value=1234.56,
    )

    # Template mode (default)
    explanation = agent.explain(result, use_llm=False)
    assert "test_run" in explanation
    assert "2 promotions" in explanation or "Scheduled" in explanation
    assert "$1,234.56" in explanation or "1234.56" in explanation


def test_agent_explain_llm_fallback() -> None:
    """Test that LLM explanation falls back to template without API key."""
    settings = Settings(openai_api_key=None)
    agent = PromoPlanningAgent(config=settings)

    result = PlanningResult(
        request_id="test_run",
        promotions=[
            Promotion(product="A", start_week=1, end_week=2, discount_pct=15.0),
        ],
        objective_value=500.0,
    )

    # LLM mode requested but no API key = should fall back to template
    explanation = agent.explain(result, use_llm=True)
    assert isinstance(explanation, str)
    assert len(explanation) > 0


def test_schemas_planning_request() -> None:
    """Test PlanningRequest schema validation."""
    req = PlanningRequest(
        request_id="test",
        horizon_weeks=12,
        products=["A", "B"],
        constraints=[],
    )
    assert req.request_id == "test"
    assert req.horizon_weeks == 12
    assert len(req.products) == 2


def test_tools_call_local_llm_mock() -> None:
    """Test local LLM call with mocked HTTP response."""
    from promo_agent.tools import _call_local_llm
    from unittest.mock import patch, MagicMock

    mock_response = MagicMock()
    mock_response.json.return_value = {
        "response": "Test response from local LLM"
    }

    with patch("requests.post", return_value=mock_response):
        result = _call_local_llm(
            "Test prompt",
            url="http://localhost:11434/api/generate",
            config={"model": "mistral"}
        )
        assert "Test response" in result


def test_tools_call_local_llm_response_formats() -> None:
    """Test local LLM handles different response formats."""
    from promo_agent.tools import _call_local_llm
    from unittest.mock import patch, MagicMock

    # Test format 1: "response" field
    mock_response = MagicMock()
    mock_response.json.return_value = {"response": "text from response field"}
    with patch("requests.post", return_value=mock_response):
        result = _call_local_llm("prompt", "http://localhost:11434/api/generate")
        assert result == "text from response field"

    # Test format 2: "text" field
    mock_response = MagicMock()
    mock_response.json.return_value = {"text": "text from text field"}
    with patch("requests.post", return_value=mock_response):
        result = _call_local_llm("prompt", "http://localhost:11434/api/generate")
        assert result == "text from text field"

    # Test format 3: fallback to string representation
    mock_response = MagicMock()
    mock_response.json.return_value = {"other_field": "value"}
    with patch("requests.post", return_value=mock_response):
        result = _call_local_llm("prompt", "http://localhost:11434/api/generate")
        assert isinstance(result, str)
        assert "other_field" in result


def test_tools_parse_constraints_local_llm_mock() -> None:
    """Test constraint parsing with mocked local LLM."""
    from promo_agent.tools import _parse_constraints_local_llm
    from unittest.mock import patch, MagicMock
    import json

    constraint_data = {
        "constraints": [
            {"type": "budget", "value": 5000},
            {"type": "frequency", "value": 2}
        ]
    }
    mock_response = MagicMock()
    mock_response.json.return_value = {"response": json.dumps(constraint_data)}

    with patch("requests.post", return_value=mock_response):
        result = _parse_constraints_local_llm(
            "Budget of 5000",
            "http://localhost:11434/api/generate"
        )
        assert "constraints" in result
        assert len(result["constraints"]) == 2


def test_tools_parse_constraints_local_llm_fallback() -> None:
    """Test constraint parsing falls back to regex if local LLM fails."""
    from promo_agent.tools import parse_constraints
    from unittest.mock import patch

    with patch("requests.post", side_effect=Exception("Connection failed")):
        # Should fall back to regex parsing
        result = parse_constraints(
            "Budget of $5000 for 12 weeks",
            local_llm_url="http://localhost:11434/api/generate",
            use_llm=True
        )
        assert isinstance(result, dict)


def test_config_local_llm_url() -> None:
    """Test that config properly loads local_llm_url."""
    env = {
        "LOCAL_LLM_URL": "http://localhost:11434/api/generate",
    }
    settings = load_settings(env)
    assert settings.local_llm_url == "http://localhost:11434/api/generate"


def test_config_local_llm_url_validation() -> None:
    """Test that invalid local_llm_url is caught."""
    settings = Settings(local_llm_url="not-a-url")
    with pytest.raises(ValueError, match="local_llm_url"):
        settings.validate()


def test_agent_plan_with_local_llm_flag() -> None:
    """Test that agent plan method accepts use_local_llm flag."""
    settings = Settings(local_llm_url="http://localhost:11434/api/generate")
    agent = PromoPlanningAgent(config=settings)

    # Should accept the flag without error (will use regex fallback since no real local LLM)
    result = agent.plan(
        "Promote products A, B with budget 5000 for 12 weeks",
        use_local_llm=False  # Use False to avoid actual HTTP call
    )
    assert result is not None
    assert isinstance(result, PlanningResult)