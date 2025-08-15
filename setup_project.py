#!/usr/bin/env python3
"""
Project setup script to ensure proper Python path configuration.
Run this before working with the project to set up the environment.
"""

import os
import sys
from pathlib import Path


def setup_project_paths():
    """Setup project paths for proper imports"""

    # Get the project root directory
    project_root = Path(__file__).parent.absolute()

    # Add to Python path if not already there
    project_root_str = str(project_root)
    if project_root_str not in sys.path:
        sys.path.insert(0, project_root_str)

    # Set environment variable for other scripts to use
    os.environ['PROJECT_ROOT'] = project_root_str
    os.environ['PYTHONPATH'] = project_root_str + os.pathsep + os.environ.get(
        'PYTHONPATH', '')

    print(f"✅ Project root set to: {project_root}")
    print(f"✅ Python path configured")
    print(f"✅ Environment variables set")

    return project_root


def verify_imports():
    """Verify that key imports work"""
    try:
        from config import settings
        from utils import logger
        print("✅ Core imports successful")
        return True
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False


def main():
    """Main setup function"""
    print("🛍️ E-commerce MCP Server - Project Setup")
    print("=" * 50)

    # Setup paths
    project_root = setup_project_paths()

    # Verify imports
    if verify_imports():
        print("\n🎉 Project setup successful!")
        print("\nYou can now:")
        print("1. Run 'python test_imports.py' to test all imports")
        print("2. Run 'python run.py setup-db' to setup database")
        print("3. Run 'python run.py all' to start all services")
        print("4. Open IPython from project root and imports will work")
        return 0
    else:
        print("\n❌ Project setup failed!")
        print("Please check that all files are in the correct locations.")
        return 1


if __name__ == "__main__":
    sys.exit(main())