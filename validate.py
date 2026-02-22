#!/usr/bin/env python
"""
Validation script to verify the complete implementation.
"""

import sys
from pathlib import Path

# Add src to path
repo_root = Path(__file__).resolve().parent
src_dir = repo_root / "src"
sys.path.insert(0, str(src_dir))

def validate_imports():
    """Verify all modules can be imported."""
    print("📦 Validating imports...")
    try:
        from promo_agent.agent import PromoPlanningAgent
        from promo_agent.tools import call_llm, parse_constraints
        from promo_agent.optimizer import solve_planning_problem
        from promo_agent.memory import InMemoryStore, JsonFileStore
        from promo_agent.config import Settings, load_settings
        from promo_agent.schemas import PlanningRequest, PlanningResult, Promotion, Constraint
        from promo_agent.cli import main
        from promo_agent.logging_util import get_logger
        print("  ✅ All imports successful")
        return True
    except ImportError as e:
        print(f"  ❌ Import failed: {e}")
        return False

def validate_functionality():
    """Verify core functionality works."""
    print("\n🔧 Validating functionality...")
    try:
        from promo_agent.agent import PromoPlanningAgent
        from promo_agent.config import Settings
        
        # Test agent initialization
        settings = Settings(solver_time_limit=60)
        agent = PromoPlanningAgent(config=settings)
        print("  ✅ Agent initialization")
        
        # Test planning
        result = agent.plan("Promote products A, B with $5000 over 12 weeks")
        print(f"  ✅ Planning (created {len(result.promotions)} promotions)")
        
        # Test explanation
        explanation = agent.explain(result, use_llm=False)
        print(f"  ✅ Explanation generation ({len(explanation)} chars)")
        
        return True
    except Exception as e:
        print(f"  ❌ Functionality test failed: {e}")
        return False

def validate_tests():
    """Verify test suite."""
    print("\n🧪 Validating test suite...")
    try:
        import subprocess
        result = subprocess.run(
            ["python", "-m", "pytest", "tests/test_smoke.py", "-q"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0:
            # Count passed tests
            if "passed" in result.stdout:
                print(f"  ✅ Tests passing: {result.stdout.split()[-2]}")
            else:
                print("  ✅ All tests passed")
            return True
        else:
            print(f"  ❌ Tests failed:\n{result.stdout}\n{result.stderr}")
            return False
    except Exception as e:
        print(f"  ❌ Test validation failed: {e}")
        return False

def validate_files():
    """Verify all expected files exist."""
    print("\n📄 Validating file structure...")
    expected_files = [
        "src/promo_agent/__init__.py",
        "src/promo_agent/agent.py",
        "src/promo_agent/tools.py",
        "src/promo_agent/optimizer.py",
        "src/promo_agent/memory.py",
        "src/promo_agent/config.py",
        "src/promo_agent/schemas.py",
        "src/promo_agent/cli.py",
        "src/promo_agent/logging_util.py",
        "tests/test_smoke.py",
        "scripts/run_agent.py",
        "README.md",
        "LLM_INTEGRATION.md",
        "IMPLEMENTATION_SUMMARY.md",
        "COMPLETION_SUMMARY.md",
        "pyproject.toml",
        "requirements.txt",
        ".env.example",
    ]
    
    missing = []
    for file in expected_files:
        if not (repo_root / file).exists():
            missing.append(file)
    
    if missing:
        print(f"  ❌ Missing files: {missing}")
        return False
    else:
        print(f"  ✅ All {len(expected_files)} expected files present")
        return True

def main():
    """Run all validations."""
    print("=" * 60)
    print("🎯 Promotion Planning AI Agent - Validation")
    print("=" * 60)
    
    results = {
        "Imports": validate_imports(),
        "Functionality": validate_functionality(),
        "Tests": validate_tests(),
        "Files": validate_files(),
    }
    
    print("\n" + "=" * 60)
    print("📋 Summary")
    print("=" * 60)
    for name, status in results.items():
        symbol = "✅" if status else "❌"
        print(f"{symbol} {name}: {'PASS' if status else 'FAIL'}")
    
    if all(results.values()):
        print("\n🎉 All validations passed! Implementation is complete and working.")
        print("\n🚀 Ready to use:")
        print("  1. pytest tests/test_smoke.py -v")
        print("  2. python scripts/run_agent.py \"Promote A, B with $5000 over 12 weeks\"")
        print("  3. from promo_agent.agent import PromoPlanningAgent")
        return 0
    else:
        print("\n⚠️  Some validations failed. Check errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
