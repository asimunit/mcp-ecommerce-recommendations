#!/usr/bin/env python3
"""
Test script to verify all imports work correctly with the package structure.
Run this script to ensure all __init__.py files are properly configured.
"""

import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


def test_imports():
    """Test all important imports to verify package structure"""

    print("🧪 Testing Python package imports...")
    print("=" * 50)

    try:
        # Test config imports
        print("📁 Testing config imports...")
        from config import settings
        from config.settings import settings as settings_direct
        from config.database import Base, engine, SessionLocal, get_db
        print("✅ Config imports successful")

        # Test utils imports
        print("📁 Testing utils imports...")
        from utils import logger
        from utils.logger import logger as logger_direct
        from utils.helpers import generate_session_id, validate_email, \
            clean_text
        print("✅ Utils imports successful")

        # Test connectors imports
        print("📁 Testing connectors imports...")
        from connectors import PostgresConnector, ElasticsearchConnector, \
            FaissConnector
        from connectors.postgres_connector import \
            PostgresConnector as PGConnector
        print("✅ Connectors imports successful")

        # Test services imports
        print("📁 Testing services imports...")
        from services import EmbeddingService, RecommendationService, \
            SearchService
        from services.embedding_service import EmbeddingService as EmbedService
        print("✅ Services imports successful")

        # Test database imports
        print("📁 Testing database imports...")
        from database import User, Product, Category, Purchase, Rating, \
            UserInteraction
        from database.models import User as UserModel
        from database.init_db import initialize_database
        print("✅ Database imports successful")

        # Test MCP server imports
        print("📁 Testing MCP server imports...")
        from mcp_server import mcp_server, initialize_server, shutdown_server
        from mcp_server.tools import SearchTools, RecommendationTools, \
            UserTools
        from mcp_server.handlers import MCPHandlers
        print("✅ MCP server imports successful")

        # Test API imports
        print("📁 Testing API imports...")
        from api import app
        from api.models import ProductResponse, UserResponse, SearchRequest
        from api.routers import products, users, recommendations
        print("✅ API imports successful")

        # Test UI imports
        print("📁 Testing UI imports...")
        from ui.components import display_product_card, \
            create_metrics_dashboard
        from ui.pages import show_products_page, show_recommendations_page
        print("✅ UI imports successful")

        print("=" * 50)
        print("🎉 ALL IMPORTS SUCCESSFUL!")
        print("✅ Package structure is correctly configured")
        print("✅ All __init__.py files are working properly")
        print("✅ Your project is ready to run!")

        return True

    except ImportError as e:
        print(f"❌ Import Error: {e}")
        print("\n💡 Troubleshooting tips:")
        print("1. Make sure all __init__.py files are created")
        print("2. Check that you're running from the project root directory")
        print("3. Verify all Python files are in the correct locations")
        print(
            "4. Make sure dependencies are installed: pip install -r requirements.txt")
        return False

    except Exception as e:
        print(f"❌ Unexpected Error: {e}")
        return False


def test_package_discovery():
    """Test if Python can discover all packages"""

    print("\n🔍 Testing package discovery...")

    expected_packages = [
        'config',
        'utils',
        'connectors',
        'services',
        'database',
        'mcp_server',
        'mcp_server.tools',
        'mcp_server.handlers',
        'api',
        'api.routers',
        'api.models',
        'ui',
        'ui.pages',
        'ui.components'
    ]

    for package in expected_packages:
        try:
            __import__(package)
            print(f"✅ {package}")
        except ImportError as e:
            print(f"❌ {package} - {e}")
            return False

    print("✅ All packages discovered successfully!")
    return True


def main():
    """Main test function"""

    print("🛍️ E-commerce MCP Server - Import Test")
    print("Testing package structure and imports...\n")

    # Test imports
    imports_ok = test_imports()

    # Test package discovery
    packages_ok = test_package_discovery()

    if imports_ok and packages_ok:
        print("\n🎯 FINAL RESULT: ✅ SUCCESS")
        print(
            "Your package structure is perfect! You can now run the application.")
        print("\nNext steps:")
        print("1. pip install -r requirements.txt")
        print("2. cp .env.example .env (and add your API keys)")
        print("3. python run.py setup-db")
        print("4. python run.py all")
        return 0
    else:
        print("\n🎯 FINAL RESULT: ❌ FAILED")
        print("Please fix the import issues before running the application.")
        return 1


if __name__ == "__main__":
    sys.exit(main())