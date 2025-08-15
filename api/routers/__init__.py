"""
API routers package.
Contains FastAPI route handlers for different endpoints.
"""

from . import products, users, recommendations

__all__ = [
    "products",
    "users",
    "recommendations"
]