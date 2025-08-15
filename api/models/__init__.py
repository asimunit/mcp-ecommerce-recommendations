"""
API models package.
Contains Pydantic schemas for request/response validation.
"""

from .schemas import *

# Import all schemas for easy access
__all__ = [
    # Base models
    "BaseResponse",

    # User models
    "User", "UserCreate", "UserUpdate", "UserResponse", "UsersResponse",

    # Product models
    "Product", "ProductCreate", "ProductUpdate", "ProductResponse",
    "ProductsResponse",

    # Search models
    "SearchRequest", "SearchResponse", "ProductSearchResult", "SearchFilters",
    "PriceRange",

    # Recommendation models
    "RecommendationRequest", "RecommendationResponse", "RecommendationItem",
    "RecommendationType",

    # Interaction models
    "Interaction", "InteractionCreate", "InteractionResponse",
    "InteractionsResponse", "InteractionType",

    # Purchase models
    "Purchase", "PurchaseCreate", "PurchaseResponse", "PurchasesResponse",

    # Rating models
    "Rating", "RatingCreate", "RatingResponse", "RatingsResponse",

    # Analytics models
    "UserAnalytics", "ProductAnalytics", "AnalyticsResponse",

    # Preference models
    "UserPreferences", "PreferencesUpdate", "PreferencesResponse",

    # Health models
    "HealthCheck",

    # Error models
    "ErrorResponse", "ErrorDetail"
]