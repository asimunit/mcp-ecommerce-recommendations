"""
E-commerce Recommendation Engine MCP Server

A comprehensive e-commerce recommendation system built with Model Context Protocol (MCP),
featuring AI-powered product search, personalized recommendations, and real-time analytics.

This project combines PostgreSQL, Elasticsearch, FAISS vector database, and Google Gemini LLM
to deliver intelligent e-commerce experiences.

Main Components:
- MCP Server: Model Context Protocol implementation with tools and resources
- AI Services: Embedding generation and recommendation algorithms
- Search Engine: Hybrid search combining keyword and semantic search
- Web API: FastAPI-based REST API for all operations
- Web UI: Streamlit-based interactive interface
- Databases: PostgreSQL, Elasticsearch, and FAISS integration

Usage:
    # Start all services
    python run.py all

    # Setup database
    python run.py setup-db

    # Run individual components
    python run.py api
    python run.py ui
    python run.py mcp

For detailed setup instructions, see README.md
"""

__version__ = "1.0.0"
__author__ = "E-commerce MCP Team"
__email__ = "team@ecommerce-mcp.com"

# Main package exports
from config import settings
from utils import logger

__all__ = [
    "settings",
    "logger",
    "__version__"
]