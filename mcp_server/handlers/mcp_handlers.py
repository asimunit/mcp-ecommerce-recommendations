from typing import Any, Dict, List
from mcp import types
from fastmcp.tools import Tool
from mcp_server.tools.search_tools import SearchTools
from mcp_server.tools.recommendation_tools import RecommendationTools
from mcp_server.tools.user_tools import UserTools
from utils.logger import logger


class MCPHandlers:
    def __init__(self):
        self.search_tools = SearchTools()
        self.recommendation_tools = RecommendationTools()
        self.user_tools = UserTools()

        # Map tool names to their handlers
        self.tool_handlers = {
            # Search tools
            "search_products": self.search_tools.handle_search_products,
            "search_similar_products": self.search_tools.handle_search_similar_products,
            "get_product_suggestions": self.search_tools.handle_get_product_suggestions,
            "advanced_product_search": self.search_tools.handle_advanced_product_search,

            # Recommendation tools
            "get_personalized_recommendations": self.recommendation_tools.handle_get_personalized_recommendations,
            "get_similar_products": self.recommendation_tools.handle_get_similar_products,
            "get_collaborative_recommendations": self.recommendation_tools.handle_get_collaborative_recommendations,
            "get_trending_products": self.recommendation_tools.handle_get_trending_products,
            "get_hybrid_recommendations": self.recommendation_tools.handle_get_hybrid_recommendations,
            "explain_recommendation": self.recommendation_tools.handle_explain_recommendation,

            # User tools
            "get_user_profile": self.user_tools.handle_get_user_profile,
            "get_user_purchase_history": self.user_tools.handle_get_user_purchase_history,
            "get_user_interactions": self.user_tools.handle_get_user_interactions,
            "analyze_user_preferences": self.user_tools.handle_analyze_user_preferences,
            "get_user_spending_analysis": self.user_tools.handle_get_user_spending_analysis,
            "update_user_preferences": self.user_tools.handle_update_user_preferences,
        }

    def get_all_tools(self) -> List[Tool]:
        """Get all available MCP tools"""
        tools = []
        tools.extend(self.search_tools.get_tools())
        tools.extend(self.recommendation_tools.get_tools())
        tools.extend(self.user_tools.get_tools())
        return tools

    async def handle_tool_call(self, name: str, arguments: Dict[str, Any]) -> \
    List[types.TextContent]:
        """Handle a tool call"""
        try:
            if name not in self.tool_handlers:
                logger.error(f"Unknown tool: {name}")
                return [types.TextContent(
                    type="text",
                    text=f"Error: Unknown tool '{name}'. Available tools: {', '.join(self.tool_handlers.keys())}"
                )]

            handler = self.tool_handlers[name]
            result = await handler(arguments)

            logger.info(f"Successfully handled tool call: {name}")
            return result

        except Exception as e:
            logger.error(f"Error handling tool call {name}: {e}")
            return [types.TextContent(
                type="text",
                text=f"Error executing tool '{name}': {str(e)}"
            )]

    async def handle_get_server_info(self) -> Dict[str, Any]:
        """Handle server info request"""
        from config.settings import settings

        return {
            "name": settings.mcp_server_name,
            "version": settings.mcp_server_version,
            "description": "E-commerce recommendation engine MCP server with Elasticsearch, FAISS, and PostgreSQL",
            "capabilities": {
                "search": {
                    "product_search": True,
                    "semantic_search": True,
                    "hybrid_search": True,
                    "autocomplete": True
                },
                "recommendations": {
                    "personalized": True,
                    "collaborative_filtering": True,
                    "content_based": True,
                    "hybrid": True,
                    "trending": True,
                    "explanations": True
                },
                "user_management": {
                    "profile_management": True,
                    "purchase_history": True,
                    "interaction_tracking": True,
                    "preference_analysis": True,
                    "spending_analysis": True
                },
                "analytics": {
                    "user_behavior": True,
                    "product_performance": True,
                    "recommendation_effectiveness": True
                }
            },
            "supported_features": [
                "Real-time product search with Elasticsearch",
                "Vector similarity search with FAISS",
                "Machine learning-powered recommendations",
                "User behavior analysis",
                "Hybrid recommendation algorithms",
                "Explainable AI recommendations",
                "Purchase history analysis",
                "Preference learning and adaptation"
            ],
            "data_sources": {
                "postgres": "User profiles, purchase history, product catalog",
                "elasticsearch": "Product search index with faceted filtering",
                "faiss": "Product and user embeddings for similarity search"
            },
            "ai_models": {
                "embedding_model": "mixedbread-ai/mxbai-embed-large-v1",
                "llm_model": "Google Gemini",
                "vector_dimension": 384
            }
        }

    async def handle_list_resources(self) -> List[Dict[str, Any]]:
        """Handle list resources request"""
        return [
            {
                "uri": "ecommerce://products",
                "name": "Product Catalog",
                "description": "Access to product information and search",
                "mimeType": "application/json"
            },
            {
                "uri": "ecommerce://users",
                "name": "User Profiles",
                "description": "User profile and preference management",
                "mimeType": "application/json"
            },
            {
                "uri": "ecommerce://recommendations",
                "name": "Recommendation Engine",
                "description": "Personalized product recommendations",
                "mimeType": "application/json"
            },
            {
                "uri": "ecommerce://analytics",
                "name": "Analytics Dashboard",
                "description": "User behavior and product analytics",
                "mimeType": "application/json"
            }
        ]

    async def handle_read_resource(self, uri: str) -> Dict[str, Any]:
        """Handle read resource request"""
        try:
            if uri == "ecommerce://products":
                return await self._get_product_catalog_info()
            elif uri == "ecommerce://users":
                return await self._get_user_system_info()
            elif uri == "ecommerce://recommendations":
                return await self._get_recommendation_system_info()
            elif uri == "ecommerce://analytics":
                return await self._get_analytics_info()
            else:
                return {
                    "error": f"Unknown resource URI: {uri}",
                    "available_uris": [
                        "ecommerce://products",
                        "ecommerce://users",
                        "ecommerce://recommendations",
                        "ecommerce://analytics"
                    ]
                }
        except Exception as e:
            logger.error(f"Error reading resource {uri}: {e}")
            return {"error": f"Error reading resource: {str(e)}"}

    async def _get_product_catalog_info(self) -> Dict[str, Any]:
        """Get product catalog information"""
        try:
            # Get some basic stats from the database
            from connectors.postgres_connector import PostgresConnector
            from connectors.elasticsearch_connector import \
                ElasticsearchConnector

            postgres = PostgresConnector()
            elasticsearch = ElasticsearchConnector()

            # This would need to be implemented in PostgresConnector
            # For now, return structure
            return {
                "resource": "Product Catalog",
                "description": "E-commerce product database with search capabilities",
                "features": [
                    "Full-text search across product names and descriptions",
                    "Category-based filtering",
                    "Brand and price range filtering",
                    "Rating and popularity sorting",
                    "Real-time inventory status",
                    "Faceted search with aggregations"
                ],
                "search_capabilities": {
                    "text_search": "Elasticsearch-powered full-text search",
                    "semantic_search": "FAISS vector similarity search",
                    "hybrid_search": "Combined keyword + semantic search",
                    "autocomplete": "Real-time suggestion system"
                },
                "data_structure": {
                    "total_products": "Available via database query",
                    "categories": "Hierarchical category system",
                    "brands": "Multiple brand support",
                    "price_range": "Flexible pricing structure",
                    "ratings": "5-star rating system with reviews"
                }
            }
        except Exception as e:
            return {"error": f"Error getting product catalog info: {str(e)}"}

    async def _get_user_system_info(self) -> Dict[str, Any]:
        """Get user system information"""
        return {
            "resource": "User Management System",
            "description": "Comprehensive user profile and behavior tracking",
            "features": [
                "Detailed user profiles with demographics",
                "Purchase history tracking",
                "Interaction behavior monitoring",
                "Preference learning and adaptation",
                "Spending pattern analysis",
                "Custom preference management"
            ],
            "data_tracking": {
                "profile_data": "Demographics, location, preferences",
                "purchase_history": "Complete transaction records",
                "interactions": "Views, clicks, cart additions, wishlist",
                "sessions": "Session-based behavior tracking",
                "preferences": "Explicit and inferred preferences"
            },
            "privacy": {
                "data_protection": "Secure storage of personal information",
                "preference_control": "User-controlled preference updates",
                "anonymization": "Support for anonymous analytics"
            }
        }

    async def _get_recommendation_system_info(self) -> Dict[str, Any]:
        """Get recommendation system information"""
        return {
            "resource": "AI Recommendation Engine",
            "description": "Multi-algorithm recommendation system with explainable AI",
            "algorithms": {
                "content_based": {
                    "description": "Product similarity using embeddings",
                    "technology": "FAISS vector search with mxbai embeddings"
                },
                "collaborative_filtering": {
                    "description": "User-based recommendations",
                    "technology": "Purchase pattern analysis"
                },
                "hybrid": {
                    "description": "Combined approach for best results",
                    "technology": "Weighted combination of multiple methods"
                },
                "trending": {
                    "description": "Popular and trending products",
                    "technology": "Time-weighted popularity scoring"
                }
            },
            "features": {
                "personalization": "Individual user preference learning",
                "real_time": "Dynamic recommendations based on current behavior",
                "explainable": "Clear explanations for why products are recommended",
                "adaptive": "Continuous learning from user feedback",
                "scalable": "Efficient vector search for large catalogs"
            },
            "performance": {
                "latency": "Sub-second recommendation generation",
                "accuracy": "Machine learning optimized scoring",
                "diversity": "Balanced recommendations across categories",
                "novelty": "Discovery of new relevant products"
            }
        }

    async def _get_analytics_info(self) -> Dict[str, Any]:
        """Get analytics system information"""
        return {
            "resource": "Analytics and Insights",
            "description": "Comprehensive analytics for users and products",
            "analytics_types": {
                "user_analytics": [
                    "Purchase behavior patterns",
                    "Category and brand preferences",
                    "Spending analysis and trends",
                    "Interaction frequency and patterns",
                    "Session behavior analysis"
                ],
                "product_analytics": [
                    "Product popularity metrics",
                    "Search and view statistics",
                    "Conversion rates",
                    "Rating and review analysis",
                    "Category performance"
                ],
                "recommendation_analytics": [
                    "Recommendation click-through rates",
                    "Conversion from recommendations",
                    "Algorithm performance comparison",
                    "User satisfaction metrics"
                ]
            },
            "insights": {
                "preference_discovery": "Automatic preference inference",
                "trend_identification": "Emerging product trends",
                "user_segmentation": "Behavioral user clustering",
                "performance_optimization": "Recommendation algorithm tuning"
            }
        }