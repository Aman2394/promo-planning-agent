# 🤖 Local LLM Integration Guide

This guide explains how to set up and use local LLMs with the Promotion Planning Agent instead of OpenAI.

## Supported Local LLM Providers

### Ollama (Recommended)
- **Download**: https://ollama.ai
- **Ease**: Very easy - one-click installer
- **Models**: Mistral, Llama 2, Neural Chat, etc.
- **Speed**: Fast inference on modern hardware
- **Cost**: Free

### Other Providers
- LM Studio
- LocalAI
- llama.cpp (command-line)
- Hugging Face Transformers

This guide focuses on **Ollama** as it's the most user-friendly.

---

## Installation & Setup

### Step 1: Install Ollama

**macOS:**
```bash
# Download from https://ollama.ai
# Or use Homebrew:
brew install ollama
```

**Linux:**
```bash
curl https://ollama.ai/install.sh | sh
```

**Windows:**
Download from https://ollama.ai/download/windows

### Step 2: Start the Ollama Server

```bash
ollama serve
# Server will start on http://localhost:11434
```

The server runs in the background and listens for API requests.

### Step 3: Download a Model

In a new terminal (keep ollama serve running):

```bash
# Download Mistral (fast, 7B parameters)
ollama pull mistral

# Or use another model:
ollama pull neural-chat     # Good for chat
ollama pull llama2          # General purpose
ollama pull openchat        # Fast alternative
```

First download takes a few minutes (models are 4-8GB).

### Step 4: Configure the Agent

```bash
cd '/Users/aman2394/Desktop/Self Learning/promo-planning-agent'

# Copy environment template
cp .env.example .env

# Edit .env to add local LLM URL:
# LOCAL_LLM_URL=http://localhost:11434/api/generate
```

Or set as environment variable:

```bash
export LOCAL_LLM_URL=http://localhost:11434/api/generate
```

### Step 5: Test the Connection

```bash
# Test Ollama is running
curl http://localhost:11434/api/tags

# Should return JSON with available models
```

---

## Usage

### Via CLI with Local LLM

```bash
# Basic usage (uses local LLM if configured)
python scripts/run_agent.py "Promote products A, B with budget of \$5000 for 12 weeks"

# Explicitly request local LLM:
python scripts/run_agent.py --local-llm "Promote products..."
```

### Programmatic Usage

```python
from promo_agent.agent import PromoPlanningAgent
from promo_agent.config import load_settings
import os

# Set local LLM URL
os.environ["LOCAL_LLM_URL"] = "http://localhost:11434/api/generate"

# Load config
config = load_settings()
print(f"Local LLM: {config.local_llm_url}")

# Create agent
agent = PromoPlanningAgent(config=config)

# Plan with local LLM
result = agent.plan(
    "Promote laptops, phones with $8000 budget for 12 weeks",
    use_local_llm=True  # Use local LLM for parsing
)

# Print results
print(agent.explain(result))
```

---

## Available Models

### Recommended Models

| Model | Size | Speed | Quality | Best For |
|-------|------|-------|---------|----------|
| mistral | 7B | ⚡⚡⚡ Fast | ⭐⭐⭐ Good | Constraint parsing |
| neural-chat | 7B | ⚡⚡ Medium | ⭐⭐⭐⭐ Great | Chat, explanations |
| openchat | 3.5B | ⚡⚡⚡ Fast | ⭐⭐⭐ Good | Quick inference |
| llama2 | 7B | ⚡⚡ Medium | ⭐⭐⭐⭐ Great | General purpose |
| dolphin-mistral | 7B | ⚡⚡ Medium | ⭐⭐⭐⭐ Great | Instruction following |

### Download Models

```bash
# Fast parsing
ollama pull mistral

# Better quality
ollama pull neural-chat

# All-in-one
ollama pull llama2

# List all available models
ollama list
```

---

## Performance Comparison

| Component | OpenAI | Local (Mistral) | Local (Llama2) |
|-----------|--------|-----------------|----------------|
| Cost per 1K tokens | $0.0015 | $0 | $0 |
| Constraint parsing time | ~1-2s | ~2-3s | ~3-5s |
| Privacy | Data sent to OpenAI | Local only | Local only |
| Offline capable | No | Yes | Yes |
| Customizable | Limited | Full | Full |

---

## Troubleshooting

### "Connection refused" Error

```
RuntimeError: Cannot connect to local LLM at http://localhost:11434/api/generate
```

**Solution:**
1. Make sure Ollama is running: `ollama serve`
2. Check URL is correct in `.env`
3. Test with curl: `curl http://localhost:11434/api/tags`

### Slow Response Times

Local LLMs are slower than cloud APIs. If too slow:

1. Use a smaller, faster model:
   ```bash
   ollama pull mistral  # 7B, very fast
   ```

2. Increase memory allocation:
   - macOS: Preferences → Resources
   - Linux/Windows: Check available RAM

3. Check CPU/GPU usage:
   ```bash
   # macOS
   Activity Monitor → check CPU/Memory usage
   ```

### High Memory Usage

Local LLMs need 6-16GB RAM depending on model:

```bash
# Check available memory
free -h  # Linux
memory_pressure  # macOS
Get-ComputerInfo | grep TotalPhysicalMemory  # Windows

# Use a smaller model
ollama pull mistral  # Uses ~4GB
```

### Model Not Found

```
ModelNotFound: mistral not found
```

**Solution:**
```bash
ollama pull mistral  # Download the model first
```

### YAML Parsing Error from LLM

Local LLMs sometimes return non-JSON. The agent automatically falls back to regex parsing if JSON parsing fails.

---

## Advanced Configuration

### Change Model

```python
from promo_agent.tools import parse_constraints

# Use a specific model
result = parse_constraints(
    "Promote A with $5000 for 12 weeks",
    local_llm_url="http://localhost:11434/api/generate",
)

# With custom config
from promo_agent.tools import call_llm

response = call_llm(
    "Extract constraints...",
    config={"model": "neural-chat", "temperature": 0.2},
    local_llm_url="http://localhost:11434/api/generate"
)
```

### Multiple Ollama Instances

You can run multiple Ollama instances on different ports:

```bash
# Terminal 1: Default port (11434)
ollama serve

# Terminal 2: Custom port
OLLAMA_HOST=localhost:11435 ollama serve

# Then use in agent:
os.environ["LOCAL_LLM_URL"] = "http://localhost:11435/api/generate"
```

### Custom Model Parameters

In `.env`:
```bash
# Customize model behavior
LOCAL_LLM_MODEL=neural-chat
LOCAL_LLM_TEMPERATURE=0.3
LOCAL_LLM_MAX_TOKENS=500
```

---

## Comparison: Local vs Cloud LLM

### When to Use Local LLM

✅ Privacy-critical data
✅ Offline/air-gapped environments
✅ High-volume queries (cost)
✅ Custom/fine-tuned models
✅ No internet connection

### When to Use OpenAI

✅ Best quality results
✅ Fastest inference
✅ Minimal setup
✅ Complex reasoning tasks
✅ Latest models

### Hybrid Approach

```python
# Try local first, fall back to OpenAI
os.environ["LOCAL_LLM_URL"] = "http://localhost:11434/api/generate"
os.environ["OPENAI_API_KEY"] = "sk-..."

agent = PromoPlanningAgent(config=load_settings())

try:
    # Try local LLM
    result = agent.plan(prompt, use_local_llm=True)
except RuntimeError:
    # Fall back to OpenAI
    result = agent.plan(prompt, use_local_llm=False)
```

---

## Running Ollama in Docker

For consistent environment:

```bash
docker pull ollama/ollama

# Run container with GPU support (if available)
docker run --gpus all -d \
  -v ollama:/root/.ollama \
  -p 11434:11434 \
  --name ollama \
  ollama/ollama

# Pull a model
docker exec ollama ollama pull mistral

# Use in agent
os.environ["LOCAL_LLM_URL"] = "http://localhost:11434/api/generate"
```

---

## API Reference

### Ollama API Endpoint

```
POST http://localhost:11434/api/generate
```

Request body:
```json
{
  "model": "mistral",
  "prompt": "Your prompt here",
  "temperature": 0.3,
  "stream": false
}
```

Response:
```json
{
  "model": "mistral",
  "created_at": "2024-02-22T...",
  "response": "Response text here",
  "done": true,
  "context": [...],
  "total_duration": 1234567890,
  "load_duration": 567890,
  "prompt_eval_count": 15,
  "prompt_eval_duration": 234567890,
  "eval_count": 45,
  "eval_duration": 432156789
}
```

---

## Optimization Tips

### Hardware Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| RAM | 8GB | 16GB+ |
| Disk | 10GB (for models) | 30GB+ |
| CPU | 4 cores | 8+ cores |
| GPU | Optional | RTX 4060+ for fast inference |

### Speed Optimization

```bash
# Use GPU acceleration (if available)
# Ollama auto-detects CUDA/Metal

# Or use faster, smaller models
ollama pull mistral  # 7B (fastest)
ollama pull neural-chat  # 7B (fast + quality)

# Reduce max tokens for faster responses
OLLAMA_MAX_TOKENS=200 ollama serve
```

---

## Next Steps

1. ✅ Install Ollama: https://ollama.ai
2. ✅ Start server: `ollama serve`
3. ✅ Download model: `ollama pull mistral`
4. ✅ Configure agent: Set `LOCAL_LLM_URL` in `.env`
5. ✅ Test: `python scripts/run_agent.py --local-llm "..."`

---

## Support & Resources

- **Ollama Docs**: https://github.com/ollama/ollama
- **Model Library**: https://ollama.ai/library
- **Discord Community**: https://discord.gg/ollama
- **GitHub Issues**: https://github.com/ollama/ollama/issues

---

**Benefits of Local LLM:**
- 🔒 Privacy: Data never leaves your machine
- 💰 Cost: Free (one-time setup)
- ⚡ Speed: Can be faster once cached
- 🚀 Offline: Works without internet
- 🎛️ Control: Customize model behavior

**Get Started:** Install Ollama, run `ollama serve`, and use `--local-llm` flag!
