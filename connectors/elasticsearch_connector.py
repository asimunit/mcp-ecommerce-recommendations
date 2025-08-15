from typing import List, Dict, Any, Optional
from elasticsearch import Elasticsearch, AsyncElasticsearch
from elasticsearch.helpers import bulk
import asyncio
from config.settings import settings
from utils.logger import logger


class ElasticsearchConnector:
    def __init__(self):
        self.client = Elasticsearch([settings.elasticsearch_url])
        self.async_client = AsyncElasticsearch([settings.elasticsearch_url])
        self.product_index = f"{settings.elasticsearch_index_prefix}_products"
        self.user_index = f"{settings.elasticsearch_index_prefix}_users"

    async def initialize_indices(self):
        """Initialize Elasticsearch indices with mappings"""
        await self._create_product_index()
        await self._create_user_index()

    async def _create_product_index(self):
        """Create product index with mapping"""
        mapping = {
            "mappings": {
                "properties": {
                    "id": {"type": "integer"},
                    "name": {
                        "type": "text",
                        "analyzer": "standard",
                        "fields": {
                            "keyword": {"type": "keyword"},
                            "suggest": {
                                "type": "completion",
                                "analyzer": "simple"
                            }
                        }
                    },
                    "description": {"type": "text", "analyzer": "standard"},
                    "price": {"type": "float"},
                    "original_price": {"type": "float"},
                    "category": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "integer"},
                            "name": {"type": "keyword"}
                        }
                    },
                    "brand": {"type": "keyword"},
                    "sku": {"type": "keyword"},
                    "stock_quantity": {"type": "integer"},
                    "is_active": {"type": "boolean"},
                    "attributes": {"type": "object", "dynamic": True},
                    "tags": {"type": "keyword"},
                    "average_rating": {"type": "float"},
                    "total_ratings": {"type": "integer"},
                    "created_at": {"type": "date"},
                    "updated_at": {"type": "date"}
                }
            },
            "settings": {
                "number_of_shards": 1,
                "number_of_replicas": 0,
                "analysis": {
                    "analyzer": {
                        "product_analyzer": {
                            "type": "custom",
                            "tokenizer": "standard",
                            "filter": ["lowercase", "stop", "snowball"]
                        }
                    }
                }
            }
        }

        try:
            if not self.client.indices.exists(index=self.product_index):
                self.client.indices.create(index=self.product_index,
                                           body=mapping)
                logger.info(f"Created product index: {self.product_index}")
        except Exception as e:
            logger.error(f"Error creating product index: {e}")

    async def _create_user_index(self):
        """Create user index with mapping"""
        mapping = {
            "mappings": {
                "properties": {
                    "id": {"type": "integer"},
                    "email": {"type": "keyword"},
                    "username": {"type": "keyword"},
                    "first_name": {"type": "text"},
                    "last_name": {"type": "text"},
                    "age": {"type": "integer"},
                    "gender": {"type": "keyword"},
                    "location": {"type": "keyword"},
                    "preferences": {"type": "object", "dynamic": True},
                    "created_at": {"type": "date"},
                    "is_active": {"type": "boolean"}
                }
            }
        }

        try:
            if not self.client.indices.exists(index=self.user_index):
                self.client.indices.create(index=self.user_index, body=mapping)
                logger.info(f"Created user index: {self.user_index}")
        except Exception as e:
            logger.error(f"Error creating user index: {e}")

    # Product Operations
    async def index_product(self, product_data: Dict[str, Any]) -> bool:
        """Index a single product"""
        try:
            # Prepare document for indexing
            doc = {
                "id": product_data["id"],
                "name": product_data["name"],
                "description": product_data.get("description", ""),
                "price": product_data["price"],
                "original_price": product_data.get("original_price"),
                "category": {
                    "id": product_data.get("category_id"),
                    "name": product_data.get("category_name", "")
                },
                "brand": product_data.get("brand", ""),
                "sku": product_data.get("sku", ""),
                "stock_quantity": product_data.get("stock_quantity", 0),
                "is_active": product_data.get("is_active", True),
                "attributes": product_data.get("attributes", {}),
                "tags": product_data.get("tags", []),
                "average_rating": product_data.get("average_rating", 0.0),
                "total_ratings": product_data.get("total_ratings", 0),
                "created_at": product_data.get("created_at"),
                "updated_at": product_data.get("updated_at")
            }

            # Add suggestion field for autocomplete
            doc["name"]["suggest"] = product_data["name"]

            self.client.index(
                index=self.product_index,
                id=product_data["id"],
                body=doc
            )
            return True
        except Exception as e:
            logger.error(
                f"Error indexing product {product_data.get('id')}: {e}")
            return False

    async def bulk_index_products(self,
                                  products: List[Dict[str, Any]]) -> bool:
        """Bulk index multiple products"""
        try:
            actions = []
            for product in products:
                action = {
                    "_index": self.product_index,
                    "_id": product["id"],
                    "_source": {
                        "id": product["id"],
                        "name": product["name"],
                        "description": product.get("description", ""),
                        "price": product["price"],
                        "original_price": product.get("original_price"),
                        "category": {
                            "id": product.get("category_id"),
                            "name": product.get("category_name", "")
                        },
                        "brand": product.get("brand", ""),
                        "sku": product.get("sku", ""),
                        "stock_quantity": product.get("stock_quantity", 0),
                        "is_active": product.get("is_active", True),
                        "attributes": product.get("attributes", {}),
                        "tags": product.get("tags", []),
                        "average_rating": product.get("average_rating", 0.0),
                        "total_ratings": product.get("total_ratings", 0),
                        "created_at": product.get("created_at"),
                        "updated_at": product.get("updated_at")
                    }
                }
                actions.append(action)

            success, failed = bulk(self.client, actions)
            logger.info(
                f"Bulk indexed {success} products, {len(failed)} failed")
            return len(failed) == 0
        except Exception as e:
            logger.error(f"Error bulk indexing products: {e}")
            return False

    async def search_products(
            self,
            query: str = "",
            filters: Optional[Dict[str, Any]] = None,
            sort_by: str = "_score",
            size: int = 20,
            from_: int = 0
    ) -> Dict[str, Any]:
        """Search products with filters and sorting"""
        try:
            search_body = {
                "query": self._build_product_query(query, filters),
                "sort": self._build_sort(sort_by),
                "size": size,
                "from": from_,
                "aggs": self._build_aggregations()
            }

            response = self.client.search(index=self.product_index,
                                          body=search_body)

            return {
                "products": [hit["_source"] for hit in
                             response["hits"]["hits"]],
                "total": response["hits"]["total"]["value"],
                "aggregations": response.get("aggregations", {}),
                "took": response["took"]
            }
        except Exception as e:
            logger.error(f"Error searching products: {e}")
            return {"products": [], "total": 0, "aggregations": {}, "took": 0}

    def _build_product_query(self, query: str,
                             filters: Optional[Dict[str, Any]]) -> Dict[
        str, Any]:
        """Build Elasticsearch query for products"""
        if not query and not filters:
            return {"match_all": {}}

        must_clauses = []
        filter_clauses = []

        # Text search
        if query:
            must_clauses.append({
                "multi_match": {
                    "query": query,
                    "fields": ["name^3", "description^1", "brand^2", "tags^2"],
                    "type": "best_fields",
                    "fuzziness": "AUTO"
                }
            })

        # Apply filters
        if filters:
            if "category_id" in filters:
                filter_clauses.append(
                    {"term": {"category.id": filters["category_id"]}})

            if "brand" in filters:
                filter_clauses.append({"term": {"brand": filters["brand"]}})

            if "price_range" in filters:
                price_filter = {"range": {"price": {}}}
                if "min" in filters["price_range"]:
                    price_filter["range"]["price"]["gte"] = \
                    filters["price_range"]["min"]
                if "max" in filters["price_range"]:
                    price_filter["range"]["price"]["lte"] = \
                    filters["price_range"]["max"]
                filter_clauses.append(price_filter)

            if "rating_min" in filters:
                filter_clauses.append({
                    "range": {"average_rating": {"gte": filters["rating_min"]}}
                })

            if "in_stock" in filters and filters["in_stock"]:
                filter_clauses.append({"range": {"stock_quantity": {"gt": 0}}})

        # Always filter active products
        filter_clauses.append({"term": {"is_active": True}})

        return {
            "bool": {
                "must": must_clauses if must_clauses else [{"match_all": {}}],
                "filter": filter_clauses
            }
        }

    def _build_sort(self, sort_by: str) -> List[Dict[str, Any]]:
        """Build sort clause"""
        sort_options = {
            "_score": [{"_score": {"order": "desc"}}],
            "price_asc": [{"price": {"order": "asc"}}],
            "price_desc": [{"price": {"order": "desc"}}],
            "rating": [{"average_rating": {"order": "desc"}}],
            "newest": [{"created_at": {"order": "desc"}}],
            "popular": [{"total_ratings": {"order": "desc"}}]
        }

        return sort_options.get(sort_by, [{"_score": {"order": "desc"}}])

    def _build_aggregations(self) -> Dict[str, Any]:
        """Build aggregations for faceted search"""
        return {
            "categories": {
                "terms": {"field": "category.name", "size": 20}
            },
            "brands": {
                "terms": {"field": "brand", "size": 20}
            },
            "price_ranges": {
                "range": {
                    "field": "price",
                    "ranges": [
                        {"to": 25},
                        {"from": 25, "to": 50},
                        {"from": 50, "to": 100},
                        {"from": 100, "to": 200},
                        {"from": 200}
                    ]
                }
            },
            "avg_price": {
                "avg": {"field": "price"}
            }
        }

    # Autocomplete and Suggestions
    async def get_product_suggestions(self, query: str, size: int = 10) -> \
    List[str]:
        """Get product name suggestions for autocomplete"""
        try:
            search_body = {
                "suggest": {
                    "product_suggest": {
                        "prefix": query,
                        "completion": {
                            "field": "name.suggest",
                            "size": size
                        }
                    }
                }
            }

            response = self.client.search(index=self.product_index,
                                          body=search_body)
            suggestions = response["suggest"]["product_suggest"][0]["options"]

            return [suggestion["text"] for suggestion in suggestions]
        except Exception as e:
            logger.error(f"Error getting product suggestions: {e}")
            return []

    async def close(self):
        """Close Elasticsearch connections"""
        try:
            await self.async_client.close()
        except Exception as e:
            logger.error(f"Error closing Elasticsearch connection: {e}")