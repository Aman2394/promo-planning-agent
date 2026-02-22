# LLM Integration Guide

This document describes how the Promotion Planning Agent uses Large Language Models (LLMs) for constraint parsing and explanation generation.

## Overview

The agent supports multiple LLM providers:

1. **OpenAI's GPT API** (cloud-based, highest quality)
2. **Local LLMs** via Ollama or similar HTTP endpoints (privacy-focused, offline)
3. **Regex Fallback** (no API key needed, deterministic)

Supported LLM features:
- **Constraint Parsing**: Convert natural language to structured business constraints
- **Explanation Generation**: Create executive-level summaries of optimization results
- **Graceful Fallback**: Automatically falls back to regex if LLM unavailable

## Quick Start

### OpenAI (Cloud)
```bash
export OPENAI_API_KEY="sk-..."
python scripts/run_agent.py "Promote products A, B with budget \$5000"
```

### Local LLM (Ollama)
```bash
ollama pull mistral
ollama serve  # In one terminal
export LOCAL_LLM_URL="http://localhost:11434/api/generate"
python scripts/run_agent.py --local-llm "Promote products A, B with budget \$5000"
```

### No API Key (Regex)
```bash
python scripts/run_agent.py "Promote products A, B with budget \$5000"
```

## Setting Up OpenAI Integration

### 1. Create an OpenAI API Key

- Visit [OpenAI API dashboard](https://platform.openai.com/account/api-keys)
- Create a new API key
- Copy the key (starts with `sk-`)

### 2. Configure Environment

```bash
# Copy the example env file
cp .env.example .env

# Edit .env and add your API key
OPENAI_API_KEY=sk-your-api-key-here
```

### 3. Verify Installation

```bash
python -c "from promo_agent.config import load_settings; s = load_settings(); print('API Key configured!' if s.openai_api_key else 'No API key')"
```

## Setting Up Local LLM Integration

For privacy-focused or offline deployments, use local LLMs via Ollama or similar providers.

### 1. Install Ollama

**macOS/Linux/Windows:**
- Download from https://ollama.ai
- Or use: `brew install ollama` (macOS)

### 2. Start Ollama Server

```bash
ollama serve
# Server runs on http://localhost:11434
```

### 3. Download a Model

```bash
# In another terminal
ollama pull mistral  # Fast 7B model
# Or: ollama pull neural-chat, llama2, openchat, etc.
```

### 4. Configure Agent

```bash
# Set environment variable
export LOCAL_LLM_URL=http://localhost:11434/api/generate

# Or in .env file
LOCAL_LLM_URL=http://localhost:11434/api/generate
```

### 5. Test Local LLM

```bash
# Test Ollama is running
curl http://localhost:11434/api/tags

# Use in agent with --local-llm flag
python scripts/run_agent.py --local-llm "Promote products A, B with budget \$5000"
```

**See [LOCAL_LLM_GUIDE.md](LOCAL_LLM_GUIDE.md) for detailed setup, troubleshooting, and advanced configuration.**

## LLM-Based Constraint Parsing

### Regex Mode (Default)

No API key needed. Fast extraction of common patterns:

```python
from promo_agent.tools import parse_constraints

result = parse_constraints(
    "Plan promotions for products A, B with budget of $5000 over 12 weeks",
    use_llm=False
)
# Returns: {'budget': 5000.0, 'horizon_weeks': 12, 'products': ['A', 'B'], ...}
```

### OpenAI LLM Mode

Sophisticated parsing using GPT:

```python
from promo_agent.tools import parse_constraints
import os

result = parse_constraints(
    "Promote our flagship products during Q2 with approximately $50k, aiming for 16-week coverage",
    api_key=os.environ.get("OPENAI_API_KEY"),
    use_llm=True
)
# LLM extracts nuanced constraints and returns structured data
```

### Local LLM Mode

Use Ollama or compatible local LLM:

```python
from promo_agent.tools import parse_constraints
import os

result = parse_constraints(
    "Promote products A, B with budget of $5000 over 12 weeks",
    local_llm_url=os.environ.get("LOCAL_LLM_URL"),
    use_llm=True
)
# Local LLM processes request, returns structured data
```

Or via CLI:

```bash
export LOCAL_LLM_URL=http://localhost:11434/api/generate
python scripts/run_agent.py --local-llm "Promote A, B with \$5000 for 12 weeks"
```

**Parsing mode comparison:**

| Feature | Regex | OpenAI | Local LLM |
|---------|-------|--------|-----------|
| Speed | ⚡⚡⚡ Fast | ⚡⚡ Medium | ⚡⚡ Medium |
| Accuracy | ⭐⭐⭐ Good | ⭐⭐⭐⭐⭐ Excellent | ⭐⭐⭐⭐ Great |
| Cost | Free | $0.0015/1K tokens | Free |
| Privacy | ✅ Local | ❌ Sent to OpenAI | ✅ Local |
| Offline | ✅ Yes | ❌ No | ✅ Yes |

### Fallback Behavior

If LLM parsing fails (malformed response, API error, connection timeout):

```python
result = parse_constraints(
    "Promote A, B with $5000 for 12 weeks",
    api_key="sk-...",
    use_llm=True
)
# Automatically falls back to regex if LLM parsing fails
```

## LLM-Based Explanation Generation

### Template Mode (Default)

```python
from promo_agent.agent import PromoPlanningAgent
from promo_agent.config import load_settings

agent = PromoPlanningAgent(config=load_settings())
result = agent.plan("Promote A, B with $5000 over 12 weeks")

explanation = agent.explain(result, use_llm=False)
# Output: Structured template with promotion schedule and revenue
```

### LLM Mode (With API Key)

```python
agent = PromoPlanningAgent(config=load_settings())
result = agent.plan("Promote A, B with $5000 over 12 weeks")

explanation = agent.explain(result, use_llm=True)
# Output: Natural language summary suitable for executives
```

**LLM-based explanation benefits:**
- Professional, business-friendly tone
- Highlights strategic value
- Contextualizes financial impact
- Concise and actionable

## Full End-to-End Example

```python
from promo_agent.agent import PromoPlanningAgent
from promo_agent.config import load_settings
from promo_agent.memory import JsonFileStore

# Load configuration (with OpenAI API key from .env)
config = load_settings()

# Initialize agent with file persistence
memory = JsonFileStore(storage_dir=".promo_runs")
agent = PromoPlanningAgent(config=config, memory=memory)

# Plan with LLM-based constraint parsing
user_prompt = """
Promote our laptops and phones over the next quarter.
We have a marketing budget of $12,000.
That's approximately 13 weeks.
Focus on the holiday season (weeks 10-13).
"""

result = agent.plan(user_prompt)  # Uses LLM parsing

# Generate natural language explanation
explanation = agent.explain(result, use_llm=True)  # Uses LLM

print(explanation)
# Output: Professional summary of the promotion plan
```

## Configuration Options

### OpenAI Model Selection

Default model: `gpt-3.5-turbo`

To use a different model:

```python
from promo_agent.tools import call_llm

response = call_llm(
    "Extract constraints...",
    api_key="sk-...",
    config={"model": "gpt-4"}  # Use GPT-4 for better reasoning
)
```

### Temperature and Tokens

```python
config = {
    "temperature": 0.3,      # Lower = more deterministic
    "max_tokens": 500,       # Max response length
    "model": "gpt-3.5-turbo"
}

response = call_llm(prompt, api_key="sk-...", config=config)
```

## Cost Estimation

**Pricing per 1K tokens:**
- GPT-3.5-turbo: $0.0015 input, $0.002 output
- GPT-4: $0.03 input, $0.06 output

**Typical costs per run:**
- Constraint parsing: ~50 tokens (constraint extraction)
- Explanation generation: ~200 tokens (natural language summary)
- Total: ~250 tokens ≈ $0.0005-0.015 depending on model

## Error Handling

### Missing API Key

```python
from promo_agent.tools import parse_constraints

result = parse_constraints(
    "Promote A with $5000 over 12 weeks",
    api_key=None,
    use_llm=True  # Requested but no API key
)
# Gracefully falls back to regex parsing
```

### API Rate Limits

```python
try:
    result = agent.plan(prompt)
except RuntimeError as e:
    if "rate limit" in str(e).lower():
        print("Rate limit exceeded. Try again in a moment.")
    else:
        print(f"LLM error: {e}")
```

### Invalid API Key

```bash
OPENAI_API_KEY=invalid-key python scripts/run_agent.py "Promote products with $5000 over 12 weeks"
# Error: OpenAI API call failed: Incorrect API key provided.
```

## Testing with LLM

Unit tests use mock LLM calls to avoid API costs:

```bash
# Run tests (no API calls, all mocked)
pytest tests/test_smoke.py -v

# All LLM tests should pass without OpenAI API key
```

## Best Practices

1. **Cache results**: Store parsing results to avoid redundant LLM calls
   ```python
   memory.add_run(run_id, {"parsed_constraints": parsed, ...})
   ```

2. **Use temperature appropriately**:
   - Parsing: `temperature=0.3` (deterministic)
   - Explanations: `temperature=0.5` (balanced)

3. **Monitor API usage**:
   ```bash
   # Check OpenAI usage in dashboard
   # https://platform.openai.com/account/usage/overview
   ```

4. **Implement circuit breaker**:
   ```python
   if api_call_failures > 3:
       use_llm = False  # Fall back to regex
   ```

## Troubleshooting

### "ImportError: No module named 'openai'"

Install the OpenAI package:
```bash
pip install openai
```

### "Incorrect API key provided"

- Verify the key starts with `sk-`
- Check in `.env` file
- Regenerate the key if expired

### Slow parsing

- Use `gpt-3.5-turbo` (faster)
- Reduce `max_tokens` in config
- Try regex mode first, fall back to LLM

### JSON parsing errors in LLM response

The agent automatically falls back to regex if LLM JSON parsing fails. Check logs:

```python
from promo_agent.logging_util import get_logger
import logging

logger = get_logger("promo_agent", level=logging.DEBUG)
# Debug logs will show fallback behavior
```

## Future Enhancements

- [ ] Support Claude API
- [ ] Local LLM integration (Ollama, llama.cpp)
- [ ] Prompt optimization via few-shot learning
- [ ] Caching layer for repeated prompts
- [ ] Multi-language support
