#!/usr/bin/env python3
"""
Verification script for G.O.A.T Research Agent
Checks all components and dependencies
"""

import sys
import os
from pathlib import Path

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'

def check(condition, message):
    """Print check result."""
    if condition:
        print(f"{Colors.GREEN}✓{Colors.RESET} {message}")
        return True
    else:
        print(f"{Colors.RED}✗{Colors.RESET} {message}")
        return False

def check_files():
    """Verify all required files exist."""
    print(f"\n{Colors.BLUE}Checking Project Files...{Colors.RESET}")
    
    required_files = {
        "Core": [
            "app.py",
            "main.py",
            "requirements.txt",
            "README.md"
        ],
        "Source Code": [
            "src/state.py",
            "src/nodes.py",
            "src/graph.py",
            "src/hallucination_mitigation.py",
            "src/__init__.py"
        ],
        "Utilities": [
            "utils/arxiv_utils.py",
            "utils/__init__.py"
        ],
        "Configuration": [
            "config/config.py",
            "config/__init__.py",
            ".env.example",
            ".streamlit/config.toml"
        ],
        "Documentation": [
            "README.md",
            "QUICKSTART.md",
            "ARCHITECTURE.md"
        ],
        "Setup Scripts": [
            "setup.sh",
            "setup.bat"
        ]
    }
    
    all_good = True
    for category, files in required_files.items():
        print(f"\n  {category}:")
        for file in files:
            exists = Path(file).exists()
            check(exists, f"  {file}")
            all_good = all_good and exists
    
    return all_good


def check_dependencies():
    """Check if key dependencies are installed."""
    print(f"\n{Colors.BLUE}Checking Dependencies...{Colors.RESET}")
    
    dependencies = {
        "google-genai": "google.genai",
        "langgraph": "langgraph",
        "arxiv": "arxiv",
        "streamlit": "streamlit",
        "pandas": "pandas",
        "numpy": "numpy",
        "matplotlib": "matplotlib",
        "seaborn": "seaborn",
    }
    
    all_good = True
    for package_name, import_name in dependencies.items():
        try:
            __import__(import_name)
            check(True, f"{package_name}")
        except ImportError:
            check(False, f"{package_name}")
            all_good = False
    
    return all_good


def check_configuration():
    """Check configuration setup."""
    print(f"\n{Colors.BLUE}Checking Configuration...{Colors.RESET}")
    
    # Check .env file
    env_exists = Path(".env").exists()
    check(env_exists, ".env file exists")
    
    if env_exists:
        # Check for API key
        try:
            from dotenv import load_dotenv
            load_dotenv()
            api_key = os.getenv("GOOGLE_API_KEY")
            has_api_key = bool(api_key and api_key != "your_google_api_key_here")
            check(has_api_key, "GOOGLE_API_KEY is configured")
            return env_exists and has_api_key
        except:
            check(False, "GOOGLE_API_KEY is configured")
            return False
    
    return env_exists


def check_imports():
    """Test critical imports."""
    print(f"\n{Colors.BLUE}Testing Critical Imports...{Colors.RESET}")
    
    imports_to_test = [
        ("src.state", "State management"),
        ("src.nodes", "Workflow nodes"),
        ("src.graph", "Graph orchestration"),
        ("src.hallucination_mitigation", "Hallucination mitigation"),
        ("utils.arxiv_utils", "arXiv utilities"),
        ("config.config", "Configuration"),
    ]
    
    all_good = True
    for module, description in imports_to_test:
        try:
            __import__(module)
            check(True, f"{description} ({module})")
        except Exception as e:
            check(False, f"{description} ({module}): {e}")
            all_good = False
    
    return all_good


def check_directories():
    """Verify required directories exist."""
    print(f"\n{Colors.BLUE}Checking Directories...{Colors.RESET}")
    
    directories = ["logs", "results", "cache", "examples", ".streamlit", "src", "utils", "config"]
    all_good = True
    
    for directory in directories:
        dir_path = Path(directory)
        if not dir_path.exists():
            print(f"{Colors.YELLOW}⚠{Colors.RESET}  {directory}/ (will be created on first run)")
        else:
            check(True, f"{directory}/")
    
    return all_good


def main():
    """Run all verification checks."""
    print(f"\n{'='*60}")
    print(f"{Colors.BLUE}G.O.A.T Research Agent - Verification Script{Colors.RESET}")
    print(f"{'='*60}")
    
    results = {
        "Files": check_files(),
        "Dependencies": check_dependencies(),
        "Configuration": check_configuration(),
        "Imports": check_imports(),
        "Directories": check_directories(),
    }
    
    # Summary
    print(f"\n{Colors.BLUE}{'='*60}")
    print(f"Verification Summary{Colors.RESET}")
    print(f"{'='*60}")
    
    for check_name, passed in results.items():
        status = f"{Colors.GREEN}PASS{Colors.RESET}" if passed else f"{Colors.RED}FAIL{Colors.RESET}"
        print(f"{check_name}: {status}")
    
    all_passed = all(results.values())
    
    print(f"\n{'='*60}")
    if all_passed:
        print(f"{Colors.GREEN}✓ All checks passed!{Colors.RESET}")
        print(f"\n{Colors.BLUE}Next steps:{Colors.RESET}")
        print(f"  1. Make sure GOOGLE_API_KEY is set in .env")
        print(f"  2. Run: streamlit run app.py")
        print(f"  3. Or: python main.py --query 'Your question'")
        return 0
    else:
        failed_checks = [name for name, passed in results.items() if not passed]
        print(f"{Colors.RED}✗ Some checks failed: {', '.join(failed_checks)}{Colors.RESET}")
        print(f"\n{Colors.YELLOW}Common fixes:{Colors.RESET}")
        print(f"  - Missing dependencies: pip install -r requirements.txt")
        print(f"  - Missing .env: cp .env.example .env (then add API key)")
        print(f"  - Import errors: Check Python version (3.9+)")
        return 1


if __name__ == "__main__":
    sys.exit(main())
