"""
FastMCP server package.
Implements FastMCP server with tools and resource management using decorators.
"""

# Import the FastMCP app and utility functions
from .server import app, initialize_server, shutdown_server

# For backward compatibility, also expose app as mcp_server
mcp_server = app

__all__ = [
    "app",
    "mcp_server",  # Backward compatibility alias
    "initialize_server",
    "shutdown_server"
]