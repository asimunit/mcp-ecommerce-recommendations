"""
Database and search connectors package.
Provides interfaces to PostgreSQL, Elasticsearch, and FAISS.
"""

# Lazy imports to avoid circular dependencies
# Import these directly when needed:
# from connectors.postgres_connector import PostgresConnector
# from connectors.elasticsearch_connector import ElasticsearchConnector
# from connectors.faiss_connector import FaissConnector

def get_postgres_connector():
    """Get PostgreSQL connector (lazy import)"""
    from .postgres_connector import PostgresConnector
    return PostgresConnector

def get_elasticsearch_connector():
    """Get Elasticsearch connector (lazy import)"""
    from .elasticsearch_connector import ElasticsearchConnector
    return ElasticsearchConnector

def get_faiss_connector():
    """Get FAISS connector (lazy import)"""
    from .faiss_connector import FaissConnector
    return FaissConnector

__all__ = [
    "get_postgres_connector",
    "get_elasticsearch_connector",
    "get_faiss_connector"
]