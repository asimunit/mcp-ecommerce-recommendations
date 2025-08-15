"""
Configuration package for the e-commerce MCP server.
Handles settings, database configuration, and environment management.
"""

from config.settings import settings
from config.database import Base, engine, SessionLocal, get_db, create_tables

__all__ = [
    "settings",
    "Base",
    "engine",
    "SessionLocal",
    "get_db",
    "create_tables"
]