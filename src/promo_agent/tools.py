"""Tool primitives used by the agent.

This module defines thin adapters around external services (LLMs, parsers, data fetchers).
Keep these small and testable.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Optional

from .logging_util import get_logger

logger = get_logger(__name__)


def call_llm(
    prompt: str,
    config: Dict[str, Any] | None = None,
    api_key: Optional[str] = None,
    local_llm_url: Optional[str] = None,
) -> str:
    """Call an LLM with a prompt and return the text response.

    Supports multiple LLM providers:
    1. Local LLM (Ollama) via HTTP
    2. OpenAI GPT API
    3. Mock fallback

    Args:
        prompt: the prompt to send to the model.
        config: optional model configuration (e.g., temperature, max_tokens, model).
        api_key: OpenAI API key (if None, uses mock or local LLM).
        local_llm_url: local LLM endpoint URL (e.g., http://localhost:11434/api/generate).

    Returns:
        The LLM response text.

    Raises:
        ValueError: if prompt is empty.
        RuntimeError: if LLM call fails.
    """
    if not prompt or not prompt.strip():
        raise ValueError("prompt cannot be empty")

    logger.debug("Calling LLM with prompt: %s...", prompt[:100])

    # Try local LLM first if URL provided
    if local_llm_url:
        return _call_local_llm(prompt, local_llm_url, config)

    # Try OpenAI if API key provided
    if api_key:
        return _call_openai_llm(prompt, api_key, config)

    # Fallback to mock
    logger.warning("No LLM provider configured; using mock response")
    response = f"Understood. User constraint: {prompt}"
    logger.debug("LLM response (mock): %s...", response[:100])
    return response


def _call_local_llm(
    prompt: str,
    url: str,
    config: Dict[str, Any] | None = None,
) -> str:
    """Call a local LLM via HTTP (e.g., Ollama).

    Supports Ollama API format and compatible endpoints.

    Args:
        prompt: the prompt to send.
        url: local LLM endpoint URL (e.g., http://localhost:11434/api/generate).
        config: optional configuration (model, temperature, etc.).

    Returns:
        The LLM response text.

    Raises:
        RuntimeError: if the call fails.
    """
    try:
        import requests
    except ImportError:
        logger.error("requests library not installed; cannot call local LLM")
        raise RuntimeError(
            "Local LLM requires 'requests' package. Install with: pip install requests"
        )

    model = config.get("model", "mistral") if config else "mistral"
    temperature = config.get("temperature", 0.3) if config else 0.3

    logger.info("Calling local LLM at %s (model=%s)", url, model)

    try:
        payload = {
            "model": model,
            "prompt": prompt,
            "temperature": temperature,
            "stream": False,
        }

        response = requests.post(url, json=payload, timeout=60)
        response.raise_for_status()

        response_json = response.json()
        
        # Ollama format
        if "response" in response_json:
            response_text = response_json["response"]
        # Alternative format
        elif "text" in response_json:
            response_text = response_json["text"]
        else:
            logger.warning("Unexpected response format from local LLM: %s", response_json)
            response_text = str(response_json)

        logger.debug("Local LLM response: %s...", response_text[:100])
        return response_text

    except ImportError as e:
        logger.error("requests library not available: %s", e)
        raise RuntimeError("Local LLM requires requests library") from e
    except (OSError, TimeoutError) as e:
        logger.error("Local LLM connection failed: %s", e)
        raise RuntimeError(f"Cannot connect to local LLM at {url}: {e}") from e
    except (KeyError, ValueError) as e:
        logger.error("Local LLM response parsing failed: %s", e)
        raise RuntimeError(f"Invalid response from local LLM: {e}") from e


def _call_openai_llm(
    prompt: str,
    api_key: str,
    config: Dict[str, Any] | None = None,
) -> str:
    """Call OpenAI GPT API.

    Args:
        prompt: the prompt to send.
        api_key: OpenAI API key.
        config: optional model configuration.

    Returns:
        The LLM response text.

    Raises:
        RuntimeError: if the call fails.
    """
    try:
        import openai

        # Configure OpenAI client
        openai.api_key = api_key
        model = config.get("model", "gpt-3.5-turbo") if config else "gpt-3.5-turbo"
        temperature = config.get("temperature", 0.3) if config else 0.3
        max_tokens = config.get("max_tokens", 500) if config else 500

        logger.info("Calling OpenAI API (model=%s)", model)

        # Call OpenAI Chat Completion API
        response_obj = openai.ChatCompletion.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
        )

        response_text = response_obj["choices"][0]["message"]["content"]
        logger.debug("OpenAI response: %s...", response_text[:100])
        return response_text

    except ImportError:
        logger.warning("OpenAI package not available; falling back to mock")
        return f"Understood. User constraint: {prompt}"
    except (KeyError, ValueError) as e:
        logger.error("OpenAI API call failed: %s", e)
        raise RuntimeError(f"OpenAI call failed: {e}") from e


def parse_constraints(
    nl_text: str,
    api_key: Optional[str] = None,
    use_llm: bool = False,
    local_llm_url: Optional[str] = None,
) -> Dict[str, Any]:
    """Parse natural-language constraints into structured data.

    Three modes:
    1. Regex-based (default): fast extraction of common patterns
    2. Local LLM (if local_llm_url provided): via Ollama or compatible endpoint
    3. OpenAI LLM (if api_key provided and use_llm=True): via OpenAI API

    Args:
        nl_text: natural-language constraint text.
        api_key: OpenAI API key (required if use_llm=True and no local_llm_url).
        use_llm: if True, use LLM for parsing; otherwise use regex fallback.
        local_llm_url: local LLM endpoint URL (e.g., http://localhost:11434/api/generate).

    Returns:
        A mapping suitable for constructing a PlanningRequest, with keys like
        'budget', 'products', 'time_horizon', 'raw_text'.

    Raises:
        ValueError: if nl_text is empty.
        RuntimeError: if use_llm=True but neither api_key nor local_llm_url provided.
    """
    if not nl_text or not nl_text.strip():
        raise ValueError("nl_text cannot be empty")

    logger.debug("Parsing constraints from: %s...", nl_text[:100])

    # Try local LLM first if URL provided
    if local_llm_url:
        return _parse_constraints_local_llm(nl_text, local_llm_url)

    # Try OpenAI LLM if API key and use_llm=True
    if use_llm and api_key:
        return _parse_constraints_openai_llm(nl_text, api_key)

    # Default to regex
    return _parse_constraints_regex(nl_text)


def _parse_constraints_local_llm(
    nl_text: str,
    local_llm_url: str,
) -> Dict[str, Any]:
    """Parse constraints using local LLM (e.g., Ollama).

    Args:
        nl_text: constraint text.
        local_llm_url: local LLM endpoint URL.

    Returns:
        Parsed constraint dict.

    Raises:
        RuntimeError: if LLM call fails.
    """
    llm_prompt = f"""Parse the following promotion planning constraints and extract:
1. Budget (if mentioned, as a number)
2. Time horizon in weeks (if mentioned)
3. List of products mentioned
4. Any other relevant constraints

Constraints: {nl_text}

Return a JSON object with keys: budget, horizon_weeks, products, other_constraints.
Use null for missing values."""

    logger.info("Using local LLM to parse constraints from %s", local_llm_url)
    try:
        response = call_llm(llm_prompt, local_llm_url=local_llm_url)
    except Exception as e:
        logger.warning("Local LLM call failed: %s. Falling back to regex parsing.", e)
        return _parse_constraints_regex(nl_text)

    # Try to extract JSON from response
    try:
        import json

        # Find JSON in the response (it may be wrapped in markdown code blocks)
        json_start = response.find("{")
        json_end = response.rfind("}") + 1
        if json_start >= 0 and json_end > json_start:
            json_str = response[json_start:json_end]
            parsed = json.loads(json_str)
            logger.debug("Local LLM parsed constraints: %s", parsed)
            parsed["raw_text"] = nl_text
            return parsed
    except (ValueError, KeyError) as e:
        logger.warning("Failed to parse local LLM response as JSON: %s", e)

    # Fall back to regex if JSON parsing fails
    logger.warning("Local LLM JSON parsing failed; falling back to regex")
    return _parse_constraints_regex(nl_text)


def _parse_constraints_openai_llm(nl_text: str, api_key: str) -> Dict[str, Any]:
    """Parse constraints using OpenAI LLM.

    Args:
        nl_text: constraint text.
        api_key: OpenAI API key.

    Returns:
        Parsed constraint dict.

    Raises:
        RuntimeError: if LLM call fails.
    """
    llm_prompt = f"""Parse the following promotion planning constraints and extract:
1. Budget (if mentioned, as a number)
2. Time horizon in weeks (if mentioned)
3. List of products mentioned
4. Any other relevant constraints

Constraints: {nl_text}

Return a JSON object with keys: budget, horizon_weeks, products, other_constraints.
Use null for missing values."""

    logger.info("Using OpenAI LLM to parse constraints")
    response = call_llm(llm_prompt, api_key=api_key)

    # Try to extract JSON from response
    try:
        import json

        # Find JSON in the response (it may be wrapped in markdown code blocks)
        json_start = response.find("{")
        json_end = response.rfind("}") + 1
        if json_start >= 0 and json_end > json_start:
            json_str = response[json_start:json_end]
            parsed = json.loads(json_str)
            logger.debug("OpenAI LLM parsed constraints: %s", parsed)
            parsed["raw_text"] = nl_text
            return parsed
    except (ValueError, KeyError) as e:
        logger.warning("Failed to parse OpenAI response as JSON: %s", e)

    # Fall back to regex if JSON parsing fails
    logger.warning("OpenAI JSON parsing failed; falling back to regex")
    return _parse_constraints_regex(nl_text)


def _parse_constraints_regex(nl_text: str) -> Dict[str, Any]:
    """Parse constraints using regex patterns.

    Fast extraction of common constraint patterns (budget, time, products).

    Args:
        nl_text: constraint text.

    Returns:
        Parsed constraint dict.
    """
    result: Dict[str, Any] = {"raw_text": nl_text.strip()}

    # Budget: "budget of $X" or "budget: $X" or "$X budget"
    budget_match = re.search(r"\$(\d+(?:,\d{3})*(?:\.\d{2})?)", nl_text)
    if budget_match:
        budget_str = budget_match.group(1).replace(",", "")
        result["budget"] = float(budget_str)
        logger.debug("Extracted budget: %s", result["budget"])

    # Time horizon: "X weeks" or "X week" or "horizon of X weeks"
    time_match = re.search(r"(\d+)\s*weeks?", nl_text, re.IGNORECASE)
    if time_match:
        result["horizon_weeks"] = int(time_match.group(1))
        logger.debug("Extracted horizon: %d weeks", result["horizon_weeks"])

    # Products: look for "for X, Y, Z" or "products X, Y, Z"
    if "for " in nl_text.lower():
        parts = nl_text.lower().split("for ", 1)
        if len(parts) > 1:
            product_str = parts[1].split(".")[0]  # up to next period
            products = [p.strip() for p in product_str.split(",")]
            result["products"] = products
            logger.debug("Extracted products: %s", products)

    return result

