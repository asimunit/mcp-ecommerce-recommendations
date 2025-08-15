#!/usr/bin/env python3
"""
FastMCP Server Standalone Runner
This script runs just the FastMCP server for testing MCP connectivity.
"""

import asyncio
import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from mcp_server.server import app, initialize_server
from utils.logger import logger


async def main():
    """Run the FastMCP server"""
    try:
        logger.info("🚀 Starting FastMCP Server...")

        # Initialize server dependencies
        success = await initialize_server()
        if not success:
            logger.error("❌ Failed to initialize FastMCP server")
            return 1

        logger.info("✅ FastMCP server initialized successfully")
        logger.info("🔧 Available tools:")
        logger.info("   • search_products - Search for products with filters")
        logger.info("   • search_similar_products - Find similar products")
        logger.info(
            "   • get_product_suggestions - Get autocomplete suggestions")
        logger.info(
            "   • get_personalized_recommendations - Get personalized recommendations")
        logger.info(
            "   • get_collaborative_recommendations - Get collaborative recommendations")
        logger.info("   • get_trending_products - Get trending products")
        logger.info(
            "   • get_hybrid_recommendations - Get hybrid recommendations")
        logger.info("   • get_user_profile - Get user profile information")
        logger.info(
            "   • get_user_purchase_history - Get user purchase history")
        logger.info("   • analyze_user_preferences - Analyze user preferences")

        logger.info("📚 Available resources:")
        logger.info("   • ecommerce://products - Product catalog information")
        logger.info(
            "   • ecommerce://recommendations - Recommendation system info")
        logger.info("   • ecommerce://users - User management system info")

        logger.info("🌐 Starting FastMCP server...")
        logger.info("Press Ctrl+C to stop the server")

        # Run the FastMCP server
        app.run()

    except KeyboardInterrupt:
        logger.info("🛑 Received interrupt signal, shutting down...")
        return 0
    except Exception as e:
        logger.error(f"❌ Error running FastMCP server: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))