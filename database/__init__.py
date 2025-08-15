"""
Database package.
Contains SQLAlchemy models, initialization scripts, and sample data.
"""

# Import only the models to avoid circular imports
from .models import User, Product, Category, Purchase, Rating, UserInteraction

# Note: init_db and seed_data are imported lazily to avoid circular imports
# Use: from database.init_db import initialize_database
# Use: from database.seed_data import seed_database

__all__ = [
    # Models
    "User",
    "Product",
    "Category",
    "Purchase",
    "Rating",
    "UserInteraction"
]