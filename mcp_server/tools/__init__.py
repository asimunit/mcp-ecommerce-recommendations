"""
FastMCP server package.
Implements FastMCP server with tools and resource management using decorators.
"""

from .server import app, initialize_server, shutdown_server

__all__ = [
    "app",
    "initialize_server",
    "shutdown_server"
]