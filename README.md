# Promotion Planning AI Agent

A production-grade Python agent that combines **LLM-based reasoning**, **MILP optimization**, and **natural language processing** to generate promotion schedules.

## Features

✅ **LLM Integration** (OpenAI GPT)
- Natural language constraint parsing via LLM
- Executive-level explanation generation
- Graceful fallback to regex parsing without API key

✅ **Intelligent Optimization**
- MILP solver using PuLP + CBC
- Deterministic behavior (configurable seed)
- Budget and product constraints

✅ **Production-Grade Architecture**
- Strong type hints and comprehensive docstrings
- Modular design with clear separation of concerns
- Structured logging throughout
- Two memory backends (in-memory and JSON file)

✅ **Comprehensive Testing**
- 21 unit tests covering all modules
- Input validation and error handling
- LLM mocking for testing

## Quick Start

### Installation

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Setup Environment (Optional: Enable LLM)

```bash
cp .env.example .env
# Edit .env and add your OpenAI API key:
# OPENAI_API_KEY=sk-...
```

### Run Tests

```bash
pytest tests/test_smoke.py -v
```

### Run the Agent

```bash
# With a command-line prompt
python scripts/run_agent.py "Plan promotions for laptop, phone, tablet with budget of $8000 over 12 weeks"

# Or pipe a prompt interactively
python scripts/run_agent.py
# Then enter constraints and press Ctrl+D (EOF)
```

## Architecture

```
src/promo_agent/
├── agent.py          # Orchestration (plan, explain)
├── tools.py          # LLM calls + constraint parsing
├── optimizer.py      # MILP formulation (PuLP + CBC)
├── memory.py         # Persistence (in-memory, JSON)
├── config.py         # Settings + env loading
├── schemas.py        # Pydantic models
├── cli.py            # CLI entrypoint
└── logging_util.py   # Logger factory

tests/
├── test_smoke.py     # 21 comprehensive tests

scripts/
└── run_agent.py      # Development runner
```

## Key Components

### 1. **LLM Integration** (`tools.py`)

Two parsing modes:

**Regex Mode** (default):
```python
from promo_agent.tools import parse_constraints
result = parse_constraints("Promote A, B for $5000 over 12 weeks")
# Returns: {'budget': 5000.0, 'horizon_weeks': 12, 'products': ['A', 'B'], ...}
```

**LLM Mode** (with OpenAI API key):
```python
result = parse_constraints(
    "Promote A, B for $5000 over 12 weeks",
    api_key="sk-...",
    use_llm=True
)
# LLM extracts and validates constraints
```

LLM calls also available for explanations:
```python
from promo_agent.agent import PromoPlanningAgent

agent = PromoPlanningAgent(config=settings)
explanation = agent.explain(result, use_llm=True)  # Natural language summary
```

### 2. **MILP Optimizer** (`optimizer.py`)

Formulation:
- **Maximize**: total revenue from promotions
- **Variables**: `x[product, week]` (binary)
- **Constraints**:
  - Budget constraint
  - Min 1 promotion per product
  - Max 2 consecutive promotions

Example:
```python
from promo_agent.optimizer import solve_planning_problem

result = solve_planning_problem({
    'horizon_weeks': 12,
    'products': ['laptop', 'phone', 'tablet'],
    'budget': 8000.0,
    'base_revenues': {'laptop': 150, 'phone': 120, 'tablet': 100}
}, seed=42)
# Returns: {'status': 'Optimal', 'schedule': {...}, 'objective_value': ...}
```

### 3. **Agent Orchestration** (`agent.py`)

```python
from promo_agent.agent import PromoPlanningAgent
from promo_agent.config import load_settings
from promo_agent.memory import JsonFileStore

config = load_settings()  # From env vars
memory = JsonFileStore(storage_dir=".promo_runs")
agent = PromoPlanningAgent(config=config, memory=memory)

result = agent.plan("Promote A, B with budget of $5000 over 12 weeks")
explanation = agent.explain(result, use_llm=False)  # Or True for LLM
print(explanation)
```

### 4. **Memory Backends** (`memory.py`)

```python
# In-memory store
from promo_agent.memory import InMemoryStore
store = InMemoryStore()
store.add_run("run_123", {"status": "complete", ...})
for run in store.get_runs(limit=5):
    print(run)

# File-based persistence
from promo_agent.memory import JsonFileStore
store = JsonFileStore(storage_dir=".promo_runs")
store.add_run("run_456", data)
```

## Configuration

Via environment variables (`.env`):

```bash
OPENAI_API_KEY=sk-...          # (optional) Enable LLM features
SOLVER_TIME_LIMIT=60           # Optimization timeout in seconds
SOLVER_SEED=42                 # Deterministic solver seed
```

Load in code:
```python
from promo_agent.config import load_settings
settings = load_settings()
print(settings.solver_time_limit)  # 60
```

## Testing

Run all tests:
```bash
pytest tests/test_smoke.py -v
```

Coverage:
- ✓ Config loading and validation
- ✓ LLM calls (mock and actual)
- ✓ Constraint parsing (regex + LLM modes)
- ✓ MILP optimization
- ✓ Memory persistence
- ✓ Agent orchestration
- ✓ Error handling

## Project Structure

```
promo-planning-agent/
├── src/promo_agent/         # Main package
│   ├── __init__.py
│   ├── agent.py             # Agent orchestration
│   ├── tools.py             # LLM + parsing
│   ├── optimizer.py         # MILP solver
│   ├── memory.py            # Persistence
│   ├── config.py            # Settings
│   ├── schemas.py           # Pydantic models
│   ├── cli.py               # CLI entry
│   └── logging_util.py      # Logging
├── tests/
│   └── test_smoke.py        # 21 tests
├── scripts/
│   └── run_agent.py         # Dev runner
├── docs/
│   └── ARCHITECTURE.md
├── .env.example             # Env template
├── pyproject.toml           # Project config
├── requirements.txt         # Dependencies
├── README.md                # This file
└── LICENSE
```

## Dependencies

- **pulp** (≥2.7): MILP solver interface
- **openai**: GPT API (optional, for LLM features)
- **python-dotenv**: Environment config
- **numpy**: Numerical operations
- **pydantic**: Data validation
- **pytest**: Testing

## Design Principles

1. **Modularity**: Clear boundaries between agent, tools, optimizer, memory
2. **Type Safety**: Full type hints throughout
3. **Logging**: Structured logging for debugging
4. **Validation**: Input validation on all public functions
5. **Extensibility**: Easy to swap LLM providers, solvers, memory backends
6. **Testing**: Comprehensive unit tests with no external deps

## Next Steps

- [ ] Integrate with production LLM (Claude, Gemini, local LLM)
- [ ] Add SQL database backend for memory
- [ ] Implement web API (FastAPI)
- [ ] Add multi-objective optimization (revenue vs. customer satisfaction)
- [ ] Build admin dashboard for past runs
- [ ] Add model improvement via feedback loop

## License

MIT License - see LICENSE file