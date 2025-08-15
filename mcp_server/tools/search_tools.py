from typing import Any, Dict, List, Optional
from fastmcp.tools import Tool
from mcp import types
from connectors.elasticsearch_connector import ElasticsearchConnector
from connectors.postgres_connector import PostgresConnector
from services.embedding_service import EmbeddingService
from connectors.faiss_connector import FaissConnector
from utils.logger import logger


class SearchTools:
    def __init__(self):
        self.elasticsearch = ElasticsearchConnector()
        self.postgres = PostgresConnector()
        self.embedding_service = EmbeddingService()
        self.faiss = FaissConnector()

    def get_tools(self) -> List[Tool]:
        """Return list of search-related MCP tools"""
        return [
            Tool(
                name="search_products",
                description="Search for products using text query, filters, and semantic similarity",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query for products"
                        },
                        "filters": {
                            "type": "object",
                            "description": "Search filters",
                            "properties": {
                                "category_id": {"type": "integer"},
                                "brand": {"type": "string"},
                                "price_range": {
                                    "type": "object",
                                    "properties": {
                                        "min": {"type": "number"},
                                        "max": {"type": "number"}
                                    }
                                },
                                "rating_min": {"type": "number"},
                                "in_stock": {"type": "boolean"}
                            }
                        },
                        "sort_by": {
                            "type": "string",
                            "enum": ["_score", "price_asc", "price_desc",
                                     "rating", "newest", "popular"],
                            "default": "_score"
                        },
                        "limit": {
                            "type": "integer",
                            "default": 20,
                            "minimum": 1,
                            "maximum": 100
                        },
                        "use_semantic_search": {
                            "type": "boolean",
                            "default": True,
                            "description": "Whether to use semantic similarity search"
                        }
                    },
                    "required": ["query"]
                }
            ),
            Tool(
                name="search_similar_products",
                description="Find products similar to a given product using vector similarity",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "product_id": {
                            "type": "integer",
                            "description": "ID of the product to find similar items for"
                        },
                        "limit": {
                            "type": "integer",
                            "default": 10,
                            "minimum": 1,
                            "maximum": 50
                        }
                    },
                    "required": ["product_id"]
                }
            ),
            Tool(
                name="get_product_suggestions",
                description="Get autocomplete suggestions for product search",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Partial query for autocomplete"
                        },
                        "limit": {
                            "type": "integer",
                            "default": 10,
                            "minimum": 1,
                            "maximum": 20
                        }
                    },
                    "required": ["query"]
                }
            ),
            Tool(
                name="advanced_product_search",
                description="Perform hybrid search combining keyword and semantic search",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query"
                        },
                        "semantic_weight": {
                            "type": "number",
                            "default": 0.6,
                            "minimum": 0.0,
                            "maximum": 1.0,
                            "description": "Weight for semantic search vs keyword search"
                        },
                        "filters": {
                            "type": "object",
                            "description": "Search filters"
                        },
                        "limit": {
                            "type": "integer",
                            "default": 20
                        }
                    },
                    "required": ["query"]
                }
            )
        ]

    async def handle_search_products(self, arguments: Dict[str, Any]) -> List[
        types.TextContent]:
        """Handle product search requests"""
        try:
            query = arguments.get("query", "")
            filters = arguments.get("filters", {})
            sort_by = arguments.get("sort_by", "_score")
            limit = arguments.get("limit", 20)
            use_semantic = arguments.get("use_semantic_search", True)

            if use_semantic and query:
                # Perform hybrid search
                results = await self._hybrid_search(query, filters, sort_by,
                                                    limit)
            else:
                # Perform regular Elasticsearch search
                results = await self.elasticsearch.search_products(
                    query=query,
                    filters=filters,
                    sort_by=sort_by,
                    size=limit
                )

            # Format results for MCP response
            if results["products"]:
                response = self._format_search_results(results)
                return [types.TextContent(type="text", text=response)]
            else:
                return [types.TextContent(
                    type="text",
                    text=f"No products found for query: '{query}'"
                )]

        except Exception as e:
            logger.error(f"Error in search_products: {e}")
            return [types.TextContent(
                type="text",
                text=f"Error searching products: {str(e)}"
            )]

    async def handle_search_similar_products(self,
                                             arguments: Dict[str, Any]) -> \
    List[types.TextContent]:
        """Handle similar product search"""
        try:
            product_id = arguments.get("product_id")
            limit = arguments.get("limit", 10)

            # Get the target product
            target_product = await self.postgres.get_product(product_id)
            if not target_product:
                return [types.TextContent(
                    type="text",
                    text=f"Product with ID {product_id} not found"
                )]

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
                k=limit + 1,  # +1 to account for the product itself
                exclude_ids=[product_id]
            )

            if similar_products:
                response = await self._format_similar_products_results(
                    target_product, similar_products)
                return [types.TextContent(type="text", text=response)]
            else:
                return [types.TextContent(
                    type="text",
                    text=f"No similar products found for '{target_product.name}'"
                )]

        except Exception as e:
            logger.error(f"Error in search_similar_products: {e}")
            return [types.TextContent(
                type="text",
                text=f"Error finding similar products: {str(e)}"
            )]

    async def handle_get_product_suggestions(self,
                                             arguments: Dict[str, Any]) -> \
    List[types.TextContent]:
        """Handle autocomplete suggestions"""
        try:
            query = arguments.get("query", "")
            limit = arguments.get("limit", 10)

            suggestions = await self.elasticsearch.get_product_suggestions(
                query, limit)

            if suggestions:
                response = "Product suggestions:\n" + "\n".join(
                    f"• {suggestion}" for suggestion in suggestions)
                return [types.TextContent(type="text", text=response)]
            else:
                return [types.TextContent(
                    type="text",
                    text=f"No suggestions found for '{query}'"
                )]

        except Exception as e:
            logger.error(f"Error in get_product_suggestions: {e}")
            return [types.TextContent(
                type="text",
                text=f"Error getting suggestions: {str(e)}"
            )]

    async def handle_advanced_product_search(self,
                                             arguments: Dict[str, Any]) -> \
    List[types.TextContent]:
        """Handle advanced hybrid search"""
        try:
            query = arguments.get("query", "")
            semantic_weight = arguments.get("semantic_weight", 0.6)
            filters = arguments.get("filters", {})
            limit = arguments.get("limit", 20)

            results = await self._hybrid_search(
                query, filters, "_score", limit, semantic_weight
            )

            if results["products"]:
                response = self._format_search_results(results,
                                                       include_scores=True)
                return [types.TextContent(type="text", text=response)]
            else:
                return [types.TextContent(
                    type="text",
                    text=f"No products found for advanced search: '{query}'"
                )]

        except Exception as e:
            logger.error(f"Error in advanced_product_search: {e}")
            return [types.TextContent(
                type="text",
                text=f"Error in advanced search: {str(e)}"
            )]

    async def _hybrid_search(
            self,
            query: str,
            filters: Dict[str, Any],
            sort_by: str,
            limit: int,
            semantic_weight: float = 0.6
    ) -> Dict[str, Any]:
        """Perform hybrid search combining keyword and semantic search"""
        try:
            # Perform keyword search
            keyword_results = await self.elasticsearch.search_products(
                query=query,
                filters=filters,
                sort_by=sort_by,
                size=limit * 2  # Get more results for combination
            )

            # Perform semantic search
            query_embedding = await self.embedding_service.encode_search_query(
                query)
            similar_products = await self.faiss.search_similar_products(
                query_embedding,
                k=limit * 2
            )

            # Combine results
            combined_results = await self._combine_search_results(
                keyword_results["products"],
                similar_products,
                semantic_weight,
                limit
            )

            return {
                "products": combined_results,
                "total": len(combined_results),
                "aggregations": keyword_results.get("aggregations", {}),
                "took": keyword_results.get("took", 0)
            }

        except Exception as e:
            logger.error(f"Error in hybrid search: {e}")
            return {"products": [], "total": 0, "aggregations": {}, "took": 0}

    async def _combine_search_results(
            self,
            keyword_results: List[Dict[str, Any]],
            semantic_results: List[tuple],
            semantic_weight: float,
            limit: int
    ) -> List[Dict[str, Any]]:
        """Combine keyword and semantic search results"""
        try:
            # Create score maps
            keyword_scores = {product["id"]: idx for idx, product in
                              enumerate(keyword_results)}
            semantic_scores = {product_id: similarity for
                               product_id, similarity in semantic_results}

            # Get all unique product IDs
            all_product_ids = set(keyword_scores.keys()) | set(
                semantic_scores.keys())

            # Calculate combined scores
            combined_products = []
            for product_id in all_product_ids:
                # Get product details
                product = await self.postgres.get_product(product_id)
                if not product or not product.is_active:
                    continue

                # Calculate combined score
                keyword_score = 1.0 - (keyword_scores.get(product_id,
                                                          len(keyword_results)) / len(
                    keyword_results))
                semantic_score = semantic_scores.get(product_id, 0.0)

                combined_score = (
                                             1 - semantic_weight) * keyword_score + semantic_weight * semantic_score

                combined_products.append({
                    "id": product.id,
                    "name": product.name,
                    "description": product.description,
                    "price": product.price,
                    "brand": product.brand,
                    "category": product.category.name if product.category else None,
                    "average_rating": product.average_rating,
                    "total_ratings": product.total_ratings,
                    "combined_score": combined_score,
                    "keyword_score": keyword_score,
                    "semantic_score": semantic_score
                })

            # Sort by combined score and return top results
            combined_products.sort(key=lambda x: x["combined_score"],
                                   reverse=True)
            return combined_products[:limit]

        except Exception as e:
            logger.error(f"Error combining search results: {e}")
            return []

    def _format_search_results(self, results: Dict[str, Any],
                               include_scores: bool = False) -> str:
        """Format search results for MCP response"""
        products = results["products"]
        total = results["total"]

        response_lines = [f"Found {total} products:"]
        response_lines.append("")

        for i, product in enumerate(products, 1):
            lines = [f"{i}. {product['name']}"]

            if product.get("brand"):
                lines.append(f"   Brand: {product['brand']}")

            if product.get("category"):
                lines.append(f"   Category: {product['category']}")

            lines.append(f"   Price: ${product['price']:.2f}")

            if product.get("average_rating", 0) > 0:
                lines.append(
                    f"   Rating: {product['average_rating']:.1f}/5.0 ({product.get('total_ratings', 0)} reviews)")

            if include_scores and 'combined_score' in product:
                lines.append(f"   Relevance: {product['combined_score']:.3f}")

            if product.get("description"):
                desc = product["description"][:100] + "..." if len(
                    product["description"]) > 100 else product["description"]
                lines.append(f"   Description: {desc}")

            lines.append("")
            response_lines.extend(lines)

        return "\n".join(response_lines)

    async def _format_similar_products_results(self, target_product,
                                               similar_products: List[
                                                   tuple]) -> str:
        """Format similar products results"""
        response_lines = [f"Products similar to '{target_product.name}':"]
        response_lines.append("")

        for i, (product_id, similarity_score) in enumerate(similar_products,
                                                           1):
            product = await self.postgres.get_product(product_id)
            if not product:
                continue

            lines = [
                f"{i}. {product.name} (Similarity: {similarity_score:.3f})"]

            if product.brand:
                lines.append(f"   Brand: {product.brand}")

            if product.category:
                lines.append(f"   Category: {product.category.name}")

            lines.append(f"   Price: ${product.price:.2f}")

            if product.average_rating > 0:
                lines.append(
                    f"   Rating: {product.average_rating:.1f}/5.0 ({product.total_ratings} reviews)")

            lines.append("")
            response_lines.extend(lines)

        return "\n".join(response_lines)