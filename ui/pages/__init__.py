"""
UI pages package.
Contains individual page implementations for the Streamlit application.
"""

from .products import show_products_page
from .recommendations import show_recommendations_page

__all__ = [
    "show_products_page",
    "show_recommendations_page"
]