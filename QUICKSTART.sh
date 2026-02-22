#!/bin/bash
# Quick Start Guide for Promotion Planning Agent

echo "🚀 Promotion Planning AI Agent - Quick Start"
echo "=============================================="
echo ""

# Check if venv exists
if [ ! -d ".venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -q -r requirements.txt
    echo "✓ Virtual environment created and dependencies installed"
else
    echo "✓ Virtual environment exists"
    source .venv/bin/activate
fi

echo ""
echo "📝 Available commands:"
echo ""
echo "1. Run tests:"
echo "   pytest tests/test_smoke.py -v"
echo ""
echo "2. Try the agent with a command-line prompt:"
echo "   python scripts/run_agent.py \"Promote laptop and phone with budget of \$5000 over 12 weeks\""
echo ""
echo "3. Try with interactive input:"
echo "   python scripts/run_agent.py"
echo "   # Then paste your constraint and press Ctrl+D"
echo ""
echo "4. Enable OpenAI LLM features (optional):"
echo "   cp .env.example .env"
echo "   # Edit .env and add your OpenAI API key"
echo "   export OPENAI_API_KEY=sk-..."
echo ""
echo "5. Run a Python example:"
echo "   python -c \"from src.promo_agent.agent import PromoPlanningAgent; from src.promo_agent.config import load_settings; a = PromoPlanningAgent(load_settings()); r = a.plan('Promote A, B with \\$5000 over 12 weeks'); print(a.explain(r))\""
echo ""
echo "✅ Setup complete! Try running a command above."
