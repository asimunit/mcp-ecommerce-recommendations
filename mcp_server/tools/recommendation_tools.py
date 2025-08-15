from typing import Any, Dict, List
from fastmcp.tools import Tool
from mcp import types
from services.recommendation_service import RecommendationService
from connectors.postgres_connector import PostgresConnector
from utils.logger import logger


class RecommendationTools:
    def __init__(self):
        self.recommendation_service = RecommendationService()
        self.postgres = PostgresConnector()

    def get_tools(self) -> List[Tool]:
        """Return list of recommendation-related MCP tools"""
        return [
            Tool(
                name="get_personalized_recommendations",
                description="Get personalized product recommendations for a specific user",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "user_id": {
                            "type": "integer",
                            "description": "ID of the user to get recommendations for"
                        },
                        "num_recommendations": {
                            "type": "integer",
                            "default": 10,
                            "minimum": 1,
                            "maximum": 50,
                            "description": "Number of recommendations to return"
                        },
                        "exclude_purchased": {
                            "type": "boolean",
                            "default": True,
                            "description": "Whether to exclude previously purchased products"
                        }
                    },
                    "required": ["user_id"]
                }
            ),
            Tool(
                name="get_similar_products",
                description="Get products similar to a given product",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "product_id": {
                            "type": "integer",
                            "description": "ID of the product to find similar items for"
                        },
                        "num_recommendations": {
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
                name="get_collaborative_recommendations",
                description="Get recommendations based on collaborative filtering (users who bought this also bought)",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "user_id": {
                            "type": "integer",
                            "description": "ID of the user to get collaborative recommendations for"
                        },
                        "num_recommendations": {
                            "type": "integer",
                            "default": 10,
                            "minimum": 1,
                            "maximum": 50
                        }
                    },
                    "required": ["user_id"]
                }
            ),
            Tool(
                name="get_trending_products",
                description="Get currently trending products based on recent activity",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "num_recommendations": {
                            "type": "integer",
                            "default": 10,
                            "minimum": 1,
                            "maximum": 50
                        }
                    }
                }
            ),
            Tool(
                name="get_hybrid_recommendations",
                description="Get hybrid recommendations combining multiple recommendation approaches",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "user_id": {
                            "type": "integer",
                            "description": "ID of the user to get hybrid recommendations for"
                        },
                        "num_recommendations": {
                            "type": "integer",
                            "default": 10,
                            "minimum": 1,
                            "maximum": 50
                        }
                    },
                    "required": ["user_id"]
                }
            ),
            Tool(
                name="explain_recommendation",
                description="Get detailed explanation for why a product is recommended to a user",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "user_id": {
                            "type": "integer",
                            "description": "ID of the user"
                        },
                        "product_id": {
                            "type": "integer",
                            "description": "ID of the product to explain"
                        }
                    },
                    "required": ["user_id", "product_id"]
                }
            )
        ]

    async def handle_get_personalized_recommendations(self, arguments: Dict[
        str, Any]) -> List[types.TextContent]:
        """Handle personalized recommendations request"""
        try:
            user_id = arguments.get("user_id")
            num_recommendations = arguments.get("num_recommendations", 10)
            exclude_purchased = arguments.get("exclude_purchased", True)

            recommendations = await self.recommendation_service.get_personalized_recommendations(
                user_id=user_id,
                num_recommendations=num_recommendations,
                exclude_purchased=exclude_purchased
            )

            if recommendations:
                response = self._format_recommendations(recommendations,
                                                        "Personalized Recommendations")
                return [types.TextContent(type="text", text=response)]
            else:
                return [types.TextContent(
                    type="text",
                    text=f"No personalized recommendations found for user {user_id}"
                )]

        except Exception as e:
            logger.error(f"Error in get_personalized_recommendations: {e}")
            return [types.TextContent(
                type="text",
                text=f"Error getting personalized recommendations: {str(e)}"
            )]

    async def handle_get_similar_products(self, arguments: Dict[str, Any]) -> \
    List[types.TextContent]:
        """Handle similar products request"""
        try:
            product_id = arguments.get("product_id")
            num_recommendations = arguments.get("num_recommendations", 10)

            recommendations = await self.recommendation_service.get_similar_product_recommendations(
                product_id=product_id,
                num_recommendations=num_recommendations
            )

            if recommendations:
                response = self._format_recommendations(recommendations,
                                                        "Similar Products")
                return [types.TextContent(type="text", text=response)]
            else:
                return [types.TextContent(
                    type="text",
                    text=f"No similar products found for product ID {product_id}"
                )]

        except Exception as e:
            logger.error(f"Error in get_similar_products: {e}")
            return [types.TextContent(
                type="text",
                text=f"Error getting similar products: {str(e)}"
            )]

    async def handle_get_collaborative_recommendations(self, arguments: Dict[
        str, Any]) -> List[types.TextContent]:
        """Handle collaborative filtering recommendations"""
        try:
            user_id = arguments.get("user_id")
            num_recommendations = arguments.get("num_recommendations", 10)

            recommendations = await self.recommendation_service.get_collaborative_recommendations(
                user_id=user_id,
                num_recommendations=num_recommendations
            )

            if recommendations:
                response = self._format_recommendations(recommendations,
                                                        "Collaborative Recommendations")
                return [types.TextContent(type="text", text=response)]
            else:
                return [types.TextContent(
                    type="text",
                    text=f"No collaborative recommendations found for user {user_id}"
                )]

        except Exception as e:
            logger.error(f"Error in get_collaborative_recommendations: {e}")
            return [types.TextContent(
                type="text",
                text=f"Error getting collaborative recommendations: {str(e)}"
            )]

    async def handle_get_trending_products(self, arguments: Dict[str, Any]) -> \
    List[types.TextContent]:
        """Handle trending products request"""
        try:
            num_recommendations = arguments.get("num_recommendations", 10)

            recommendations = await self.recommendation_service.get_trending_recommendations(
                num_recommendations=num_recommendations
            )

            if recommendations:
                response = self._format_recommendations(recommendations,
                                                        "Trending Products")
                return [types.TextContent(type="text", text=response)]
            else:
                return [types.TextContent(
                    type="text",
                    text="No trending products found"
                )]

        except Exception as e:
            logger.error(f"Error in get_trending_products: {e}")
            return [types.TextContent(
                type="text",
                text=f"Error getting trending products: {str(e)}"
            )]

    async def handle_get_hybrid_recommendations(self,
                                                arguments: Dict[str, Any]) -> \
    List[types.TextContent]:
        """Handle hybrid recommendations request"""
        try:
            user_id = arguments.get("user_id")
            num_recommendations = arguments.get("num_recommendations", 10)

            recommendations = await self.recommendation_service.get_hybrid_recommendations(
                user_id=user_id,
                num_recommendations=num_recommendations
            )

            if recommendations:
                response = self._format_recommendations(recommendations,
                                                        "Hybrid Recommendations")
                return [types.TextContent(type="text", text=response)]
            else:
                return [types.TextContent(
                    type="text",
                    text=f"No hybrid recommendations found for user {user_id}"
                )]

        except Exception as e:
            logger.error(f"Error in get_hybrid_recommendations: {e}")
            return [types.TextContent(
                type="text",
                text=f"Error getting hybrid recommendations: {str(e)}"
            )]

    async def handle_explain_recommendation(self, arguments: Dict[str, Any]) -> \
    List[types.TextContent]:
        """Handle recommendation explanation request"""
        try:
            user_id = arguments.get("user_id")
            product_id = arguments.get("product_id")

            # Get user and product details
            user = await self.postgres.get_user(user_id)
            product = await self.postgres.get_product(product_id)

            if not user:
                return [types.TextContent(
                    type="text",
                    text=f"User {user_id} not found"
                )]

            if not product:
                return [types.TextContent(
                    type="text",
                    text=f"Product {product_id} not found"
                )]

            # Generate explanation
            explanation = await self._generate_detailed_explanation(user,
                                                                    product)

            return [types.TextContent(type="text", text=explanation)]

        except Exception as e:
            logger.error(f"Error in explain_recommendation: {e}")
            return [types.TextContent(
                type="text",
                text=f"Error explaining recommendation: {str(e)}"
            )]

    def _format_recommendations(self, recommendations: List[Dict[str, Any]],
                                title: str) -> str:
        """Format recommendations for MCP response"""
        response_lines = [f"🛍️ {title}"]
        response_lines.append("=" * len(title))
        response_lines.append("")

        for i, rec in enumerate(recommendations, 1):
            lines = [f"{i}. **{rec['name']}**"]

            if rec.get("brand"):
                lines.append(f"   🏷️ Brand: {rec['brand']}")

            if rec.get("category"):
                lines.append(f"   📂 Category: {rec['category']}")

            lines.append(f"   💰 Price: ${rec['price']:.2f}")

            if rec.get("average_rating", 0) > 0:
                stars = "⭐" * int(rec["average_rating"])
                lines.append(
                    f"   {stars} {rec['average_rating']:.1f}/5.0 ({rec.get('total_ratings', 0)} reviews)")

            # Add recommendation-specific scores
            if 'recommendation_score' in rec:
                lines.append(
                    f"   🎯 Match Score: {rec['recommendation_score']:.3f}")
            elif 'similarity_score' in rec:
                lines.append(f"   🔗 Similarity: {rec['similarity_score']:.3f}")
            elif 'collaborative_score' in rec:
                lines.append(
                    f"   👥 Collaborative Score: {rec['collaborative_score']}")
            elif 'hybrid_score' in rec:
                lines.append(f"   🔀 Hybrid Score: {rec['hybrid_score']:.3f}")

            if rec.get("reason"):
                lines.append(f"   💡 Why: {rec['reason']}")

            if rec.get("description"):
                desc = rec["description"][:150] + "..." if len(
                    rec["description"]) > 150 else rec["description"]
                lines.append(f"   📝 {desc}")

            lines.append("")
            response_lines.extend(lines)

        return "\n".join(response_lines)

    async def _generate_detailed_explanation(self, user, product) -> str:
        """Generate detailed explanation for a recommendation"""
        try:
            explanation_lines = [f"🔍 **Recommendation Explanation**"]
            explanation_lines.append(
                f"User: {user.first_name} {user.last_name} (ID: {user.id})")
            explanation_lines.append(
                f"Product: {product.name} (ID: {product.id})")
            explanation_lines.append("")

            # User profile analysis
            explanation_lines.append("👤 **User Profile:**")
            if user.age:
                explanation_lines.append(f"   • Age: {user.age}")
            if user.gender:
                explanation_lines.append(f"   • Gender: {user.gender}")
            if user.location:
                explanation_lines.append(f"   • Location: {user.location}")

            # User preferences
            if user.preferences:
                explanation_lines.append("   • Preferences:")
                for key, value in user.preferences.items():
                    if value:
                        explanation_lines.append(f"     - {key}: {value}")

            explanation_lines.append("")

            # Product details
            explanation_lines.append("🛍️ **Product Details:**")
            explanation_lines.append(f"   • Name: {product.name}")
            explanation_lines.append(f"   • Price: ${product.price:.2f}")
            if product.brand:
                explanation_lines.append(f"   • Brand: {product.brand}")
            if product.category:
                explanation_lines.append(
                    f"   • Category: {product.category.name}")
            if product.average_rating > 0:
                explanation_lines.append(
                    f"   • Rating: {product.average_rating:.1f}/5.0 ({product.total_ratings} reviews)")

            explanation_lines.append("")

            # Match analysis
            explanation_lines.append("🎯 **Why This Product Matches:**")

            # Check preference alignment
            if user.preferences:
                if product.category and user.preferences.get(
                        'preferred_categories'):
                    if product.category.name in user.preferences[
                        'preferred_categories']:
                        explanation_lines.append(
                            f"   ✅ Category '{product.category.name}' matches your preferences")
                    else:
                        explanation_lines.append(
                            f"   ⚠️ Category '{product.category.name}' not in your preferred categories")

                if product.brand and user.preferences.get('preferred_brands'):
                    if product.brand in user.preferences['preferred_brands']:
                        explanation_lines.append(
                            f"   ✅ Brand '{product.brand}' matches your preferences")
                    else:
                        explanation_lines.append(
                            f"   ⚠️ Brand '{product.brand}' not in your preferred brands")

                # Price range analysis
                if user.preferences.get('price_range'):
                    price_range = user.preferences['price_range']
                    if self._price_matches_preference(product.price,
                                                      price_range):
                        explanation_lines.append(
                            f"   ✅ Price ${product.price:.2f} fits your '{price_range}' preference")
                    else:
                        explanation_lines.append(
                            f"   ⚠️ Price ${product.price:.2f} may not fit your '{price_range}' preference")

            # Quality indicators
            if product.average_rating >= 4.0:
                explanation_lines.append(
                    f"   ⭐ High-rated product ({product.average_rating:.1f}/5.0)")
            elif product.average_rating >= 3.0:
                explanation_lines.append(
                    f"   ⭐ Well-rated product ({product.average_rating:.1f}/5.0)")

            if product.total_ratings > 50:
                explanation_lines.append(
                    f"   📊 Popular product with {product.total_ratings} reviews")

            # Purchase history analysis
            purchase_history = await self.postgres.get_user_purchase_history(
                user.id, limit=20)
            if purchase_history:
                explanation_lines.append("")
                explanation_lines.append(
                    "📈 **Based on Your Purchase History:**")

                # Analyze category preferences from purchases
                category_counts = {}
                brand_counts = {}

                for purchase in purchase_history:
                    if purchase.product.category:
                        cat_name = purchase.product.category.name
                        category_counts[cat_name] = category_counts.get(
                            cat_name, 0) + 1

                    if purchase.product.brand:
                        brand_counts[
                            purchase.product.brand] = brand_counts.get(
                            purchase.product.brand, 0) + 1

                if category_counts:
                    top_category = max(category_counts,
                                       key=category_counts.get)
                    explanation_lines.append(
                        f"   • You frequently buy from '{top_category}' category ({category_counts[top_category]} purchases)")

                if brand_counts:
                    top_brand = max(brand_counts, key=brand_counts.get)
                    explanation_lines.append(
                        f"   • You frequently buy '{top_brand}' products ({brand_counts[top_brand]} purchases)")

            return "\n".join(explanation_lines)

        except Exception as e:
            logger.error(f"Error generating explanation: {e}")
            return f"Error generating explanation: {str(e)}"

    def _price_matches_preference(self, price: float,
                                  price_range: str) -> bool:
        """Check if price matches user's price preference"""
        if price_range == "budget" and price < 50:
            return True
        elif price_range == "mid-range" and 50 <= price < 200:
            return True
        elif price_range == "premium" and price >= 200:
            return True
        return False