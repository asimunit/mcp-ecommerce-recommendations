"""
AI and business logic services package.
Contains embedding generation, recommendation algorithms, and search services.
"""

# Use direct imports to avoid circular dependencies:
# from services.embedding_service import EmbeddingService
# from services.recommendation_service import RecommendationService
# from services.search_service import SearchService

def get_embedding_service():
    """Get embedding service (lazy import)"""
    from .embedding_service import EmbeddingService
    return EmbeddingService

def get_recommendation_service():
    """Get recommendation service (lazy import)"""
    from .recommendation_service import RecommendationService
    return RecommendationService

def get_search_service():
    """Get search service (lazy import)"""
    from .search_service import SearchService
    return SearchService

__all__ = [
    "get_embedding_service",
    "get_recommendation_service",
    "get_search_service"
]