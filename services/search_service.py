from typing import List, Dict, Any, Optional, Tuple
import asyncio
from collections import defaultdict

from connectors.elasticsearch_connector import ElasticsearchConnector
from connectors.faiss_connector import FaissConnector
from services.embedding_service import EmbeddingService
from utils.logger import logger


class SearchService:
    def __init__(self):
        from connectors.postgres_connector import PostgresConnector
        self.postgres = PostgresConnector()
        self.elasticsearch = ElasticsearchConnector()
        self.faiss = FaissConnector()
        self.embedding_service = EmbeddingService()

    async def search_products(
            self,
            query: str = "",
            filters: Optional[Dict[str, Any]] = None,
            sort_by: str = "_score",
            limit: int = 20,
            offset: int = 0,
            use_semantic: bool = True,
            semantic_weight: float = 0.6
    ) -> Dict[str, Any]:
        """
        Comprehensive product search with multiple strategies
        """
        try:
            if use_semantic and query:
                return await self._hybrid_search(
                    query, filters, sort_by, limit, offset, semantic_weight
                )
            else:
                return await self._keyword_search(
                    query, filters, sort_by, limit, offset
                )
        except Exception as e:
            logger.error(f"Error in search_products: {e}")
            return {"products": [], "total": 0, "took": 0, "aggregations": {}}

    async def _keyword_search(
            self,
            query: str,
            filters: Optional[Dict[str, Any]],
            sort_by: str,
            limit: int,
            offset: int
    ) -> Dict[str, Any]:
        """Perform Elasticsearch keyword search"""
        try:
            return await self.elasticsearch.search_products(
                query=query,
                filters=filters,
                sort_by=sort_by,
                size=limit,
                from_=offset
            )
        except Exception as e:
            logger.error(f"Error in keyword search: {e}")
            return {"products": [], "total": 0, "took": 0, "aggregations": {}}

    async def _semantic_search(
            self,
            query: str,
            filters: Optional[Dict[str, Any]],
            limit: int
    ) -> List[Tuple[int, float]]:
        """Perform FAISS semantic search"""
        try:
            # Generate query embedding
            query_embedding = await self.embedding_service.encode_search_query(
                query, filters)

            # Search similar products
            similar_products = await self.faiss.search_similar_products(
                query_embedding,
                k=limit * 2  # Get more results for filtering
            )

            return similar_products
        except Exception as e:
            logger.error(f"Error in semantic search: {e}")
            return []

    async def _hybrid_search(
            self,
            query: str,
            filters: Optional[Dict[str, Any]],
            sort_by: str,
            limit: int,
            offset: int,
            semantic_weight: float = 0.6
    ) -> Dict[str, Any]:
        """Combine keyword and semantic search results"""
        try:
            # Perform both searches concurrently
            keyword_task = self._keyword_search(query, filters, sort_by,
                                                limit * 2, 0)
            semantic_task = self._semantic_search(query, filters, limit * 2)

            keyword_results, semantic_results = await asyncio.gather(
                keyword_task, semantic_task
            )

            # Combine and rank results
            combined_products = await self._combine_results(
                keyword_results["products"],
                semantic_results,
                semantic_weight,
                limit,
                offset
            )

            return {
                "products": combined_products,
                "total": len(combined_products),
                "took": keyword_results.get("took", 0),
                "aggregations": keyword_results.get("aggregations", {}),
                "search_type": "hybrid"
            }

        except Exception as e:
            logger.error(f"Error in hybrid search: {e}")
            # Fallback to keyword search
            return await self._keyword_search(query, filters, sort_by, limit,
                                              offset)

    async def _combine_results(
            self,
            keyword_results: List[Dict[str, Any]],
            semantic_results: List[Tuple[int, float]],
            semantic_weight: float,
            limit: int,
            offset: int
    ) -> List[Dict[str, Any]]:
        """Combine and rank keyword and semantic search results"""
        try:
            # Create score maps
            keyword_scores = {}
            for idx, product in enumerate(keyword_results):
                # Normalize keyword score (higher rank = lower score)
                keyword_scores[product["id"]] = 1.0 - (
                            idx / max(len(keyword_results), 1))

            semantic_scores = dict(semantic_results)

            # Get all unique product IDs
            all_product_ids = set(keyword_scores.keys()) | set(
                semantic_scores.keys())

            # Calculate combined scores
            scored_products = []
            for product_id in all_product_ids:
                keyword_score = keyword_scores.get(product_id, 0.0)
                semantic_score = semantic_scores.get(product_id, 0.0)

                # Weighted combination
                combined_score = (
                                             1 - semantic_weight) * keyword_score + semantic_weight * semantic_score

                scored_products.append({
                    "product_id": product_id,
                    "combined_score": combined_score,
                    "keyword_score": keyword_score,
                    "semantic_score": semantic_score
                })

            # Sort by combined score
            scored_products.sort(key=lambda x: x["combined_score"],
                                 reverse=True)

            # Apply pagination and get full product details
            paginated_products = scored_products[offset:offset + limit]

            final_products = []
            for scored_product in paginated_products:
                product = await self.postgres.get_product(
                    scored_product["product_id"])
                if product and product.is_active:
                    product_dict = {
                        "id": product.id,
                        "name": product.name,
                        "description": product.description,
                        "price": product.price,
                        "brand": product.brand,
                        "category": {
                            "id": product.category.id,
                            "name": product.category.name
                        } if product.category else None,
                        "average_rating": product.average_rating,
                        "total_ratings": product.total_ratings,
                        "image_urls": product.image_urls,
                        "combined_score": scored_product["combined_score"],
                        "keyword_score": scored_product["keyword_score"],
                        "semantic_score": scored_product["semantic_score"]
                    }
                    final_products.append(product_dict)

            return final_products

        except Exception as e:
            logger.error(f"Error combining search results: {e}")
            return []

    async def get_search_suggestions(
            self,
            query: str,
            limit: int = 10
    ) -> List[str]:
        """Get autocomplete suggestions for search queries"""
        try:
            suggestions = await self.elasticsearch.get_product_suggestions(
                query, limit)
            return suggestions
        except Exception as e:
            logger.error(f"Error getting search suggestions: {e}")
            return []

    async def search_by_category(
            self,
            category_id: int,
            limit: int = 20,
            sort_by: str = "popular"
    ) -> List[Dict[str, Any]]:
        """Search products by category"""
        try:
            products = await self.postgres.get_products_by_category(
                category_id=category_id,
                limit=limit
            )

            # Convert to dict format
            product_list = []
            for product in products:
                product_dict = {
                    "id": product.id,
                    "name": product.name,
                    "description": product.description,
                    "price": product.price,
                    "brand": product.brand,
                    "category": {
                        "id": product.category.id,
                        "name": product.category.name
                    } if product.category else None,
                    "average_rating": product.average_rating,
                    "total_ratings": product.total_ratings,
                    "image_urls": product.image_urls
                }
                product_list.append(product_dict)

            # Sort products
            if sort_by == "popular":
                product_list.sort(key=lambda x: x["total_ratings"],
                                  reverse=True)
            elif sort_by == "rating":
                product_list.sort(key=lambda x: x["average_rating"],
                                  reverse=True)
            elif sort_by == "price_asc":
                product_list.sort(key=lambda x: x["price"])
            elif sort_by == "price_desc":
                product_list.sort(key=lambda x: x["price"], reverse=True)

            return product_list

        except Exception as e:
            logger.error(f"Error searching by category {category_id}: {e}")
            return []

    async def search_similar_to_product(
            self,
            product_id: int,
            limit: int = 10,
            include_cross_category: bool = True
    ) -> List[Dict[str, Any]]:
        """Find products similar to a given product"""
        try:
            # Get the target product
            target_product = await self.postgres.get_product(product_id)
            if not target_product:
                return []

            # Generate product embedding
            product_embedding = await self.embedding_service.encode_product({
                "id": target_product.id,
                "name": target_product.name,
                "description": target_product.description,
                "brand": target_product.brand,
                "category_name": target_product.category.name if target_product.category else None,
                "attributes": target_product.attributes,
                "tags": target_product.tags
            })

            # Find similar products
            similar_products = await self.faiss.search_similar_products(
                product_embedding,
                k=limit * 2,  # Get more to filter
                exclude_ids=[product_id]
            )

            # Get product details and apply filters
            results = []
            for similar_product_id, similarity_score in similar_products:
                product = await self.postgres.get_product(similar_product_id)
                if not product or not product.is_active:
                    continue

                # Filter by category if required
                if not include_cross_category:
                    if not target_product.category or not product.category:
                        continue
                    if target_product.category.id != product.category.id:
                        continue

                product_dict = {
                    "id": product.id,
                    "name": product.name,
                    "description": product.description,
                    "price": product.price,
                    "brand": product.brand,
                    "category": {
                        "id": product.category.id,
                        "name": product.category.name
                    } if product.category else None,
                    "average_rating": product.average_rating,
                    "total_ratings": product.total_ratings,
                    "image_urls": product.image_urls,
                    "similarity_score": similarity_score
                }
                results.append(product_dict)

                if len(results) >= limit:
                    break

            return results

        except Exception as e:
            logger.error(
                f"Error finding similar products to {product_id}: {e}")
            return []

    async def search_by_user_behavior(
            self,
            user_id: int,
            behavior_type: str = "viewed",
            limit: int = 20
    ) -> List[Dict[str, Any]]:
        """Search products based on user behavior patterns"""
        try:
            # Get user interactions
            interactions = await self.postgres.get_user_interactions(user_id,
                                                                     limit=100)

            # Filter by behavior type
            if behavior_type != "all":
                interactions = [i for i in interactions if
                                i.interaction_type == behavior_type]

            if not interactions:
                return []

            # Get products from interactions
            product_ids = list(set([i.product_id for i in interactions]))

            # Get product details
            products = []
            for product_id in product_ids[:limit]:
                product = await self.postgres.get_product(product_id)
                if product and product.is_active:
                    # Count interactions for this product
                    interaction_count = sum(
                        1 for i in interactions if i.product_id == product_id)

                    product_dict = {
                        "id": product.id,
                        "name": product.name,
                        "description": product.description,
                        "price": product.price,
                        "brand": product.brand,
                        "category": {
                            "id": product.category.id,
                            "name": product.category.name
                        } if product.category else None,
                        "average_rating": product.average_rating,
                        "total_ratings": product.total_ratings,
                        "image_urls": product.image_urls,
                        "interaction_count": interaction_count
                    }
                    products.append(product_dict)

            # Sort by interaction count
            products.sort(key=lambda x: x["interaction_count"], reverse=True)

            return products

        except Exception as e:
            logger.error(
                f"Error searching by user behavior for user {user_id}: {e}")
            return []

    async def advanced_filter_search(
            self,
            filters: Dict[str, Any],
            limit: int = 20,
            offset: int = 0
    ) -> Dict[str, Any]:
        """Advanced product filtering with multiple criteria"""
        try:
            # Use Elasticsearch for complex filtering
            search_result = await self.elasticsearch.search_products(
                query="",
                filters=filters,
                sort_by=filters.get("sort_by", "_score"),
                size=limit,
                from_=offset
            )

            return search_result

        except Exception as e:
            logger.error(f"Error in advanced filter search: {e}")
            return {"products": [], "total": 0, "took": 0, "aggregations": {}}

    async def get_search_analytics(
            self,
            query: str,
            user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Get analytics for a search query"""
        try:
            # Perform search to get results count
            search_result = await self.elasticsearch.search_products(
                query=query,
                size=0  # Only get count
            )

            # Log search query (you might want to store this in database)
            analytics = {
                "query": query,
                "results_count": search_result["total"],
                "user_id": user_id,
                "timestamp": "now",
                "took_ms": search_result.get("took", 0)
            }

            # Add query suggestions for refinement
            if search_result["total"] == 0:
                suggestions = await self.get_search_suggestions(query, 5)
                analytics["suggestions"] = suggestions

            return analytics

        except Exception as e:
            logger.error(f"Error getting search analytics: {e}")
            return {"query": query, "error": str(e)}

    async def reindex_products(self, batch_size: int = 100) -> bool:
        """Reindex all products in Elasticsearch and FAISS"""
        try:
            logger.info("Starting product reindexing...")

            # Get all active products
            products = await self.postgres.get_all_products(active_only=True)

            # Batch process for Elasticsearch
            for i in range(0, len(products), batch_size):
                batch = products[i:i + batch_size]

                # Prepare batch data for Elasticsearch
                es_batch = []
                for product in batch:
                    es_batch.append({
                        "id": product.id,
                        "name": product.name,
                        "description": product.description,
                        "price": product.price,
                        "original_price": product.original_price,
                        "category_id": product.category_id,
                        "category_name": product.category.name if product.category else None,
                        "brand": product.brand,
                        "sku": product.sku,
                        "stock_quantity": product.stock_quantity,
                        "is_active": product.is_active,
                        "attributes": product.attributes,
                        "tags": product.tags,
                        "average_rating": product.average_rating,
                        "total_ratings": product.total_ratings,
                        "created_at": product.created_at.isoformat(),
                        "updated_at": product.updated_at.isoformat() if product.updated_at else None
                    })

                # Index in Elasticsearch
                await self.elasticsearch.bulk_index_products(es_batch)

                # Generate embeddings and index in FAISS
                embeddings = []
                for product in batch:
                    embedding = await self.embedding_service.encode_product({
                        "id": product.id,
                        "name": product.name,
                        "description": product.description,
                        "brand": product.brand,
                        "category_name": product.category.name if product.category else None,
                        "attributes": product.attributes,
                        "tags": product.tags
                    })
                    embeddings.append((product.id, embedding))

                # Add to FAISS
                await self.faiss.add_product_vectors_bulk(embeddings)

                logger.info(
                    f"Reindexed batch {i // batch_size + 1}/{(len(products) - 1) // batch_size + 1}")

            # Save FAISS indices
            await self.faiss.save_indices()

            logger.info(f"Successfully reindexed {len(products)} products")
            return True

        except Exception as e:
            logger.error(f"Error reindexing products: {e}")
            return False