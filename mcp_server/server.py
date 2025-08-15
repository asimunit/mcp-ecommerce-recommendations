import asyncio
from typing import Any, Dict, List, Optional
from fastmcp import FastMCP
from config.settings import settings
from utils.logger import logger

# Initialize FastMCP server
app = FastMCP(settings.mcp_server_name)

# Import handlers and connectors
from connectors.postgres_connector import PostgresConnector
from connectors.elasticsearch_connector import ElasticsearchConnector
from connectors.faiss_connector import FaissConnector
from services.embedding_service import EmbeddingService
from services.recommendation_service import RecommendationService
from services.search_service import  SearchService

# Initialize services
postgres = PostgresConnector()
elasticsearch = ElasticsearchConnector()
faiss = FaissConnector()
embedding_service = EmbeddingService()
recommendation_service = RecommendationService()
search_service = SearchService()


# Search Tools
@app.tool()
async def search_products(
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        sort_by: str = "_score",
        limit: int = 20,
        use_semantic_search: bool = True
) -> str:
    """
    Search for products using text query, filters, and semantic similarity.

    Args:
        query: Search query for products
        filters: Optional search filters (category, brand, price range, etc.)
        sort_by: Sort method (_score, price_asc, price_desc, rating, newest, popular)
        limit: Number of products to return (1-100)
        use_semantic_search: Whether to use semantic similarity search

    Returns:
        Formatted string with product search results
    """
    try:
        results = await search_service.search_products(
            query=query,
            filters=filters or {},
            sort_by=sort_by,
            limit=limit,
            use_semantic=use_semantic_search
        )

        if not results.get("products"):
            return f"No products found for query: '{query}'"

        response_lines = [
            f"Found {len(results['products'])} products for '{query}':"]
        response_lines.append("")

        for i, product in enumerate(results["products"], 1):
            lines = [f"{i}. **{product['name']}**"]

            if product.get("brand"):
                lines.append(f"   🏷️ Brand: {product['brand']}")

            if product.get("category"):
                cat_name = product["category"]["name"] if isinstance(
                    product["category"], dict) else product["category"]
                lines.append(f"   📂 Category: {cat_name}")

            lines.append(f"   💰 Price: ${product['price']:.2f}")

            if product.get("average_rating", 0) > 0:
                lines.append(
                    f"   ⭐ Rating: {product['average_rating']:.1f}/5.0 ({product.get('total_ratings', 0)} reviews)")

            if product.get("combined_score"):
                lines.append(
                    f"   🎯 Relevance: {product['combined_score']:.3f}")

            if product.get("description"):
                desc = product["description"][:100] + "..." if len(
                    product["description"]) > 100 else product["description"]
                lines.append(f"   📝 {desc}")

            lines.append("")
            response_lines.extend(lines)

        return "\n".join(response_lines)

    except Exception as e:
        logger.error(f"Error in search_products: {e}")
        return f"Error searching products: {str(e)}"


@app.tool()
async def search_similar_products(product_id: int, limit: int = 10) -> str:
    """
    Find products similar to a given product using vector similarity.

    Args:
        product_id: ID of the product to find similar items for
        limit: Number of similar products to return (1-50)

    Returns:
        Formatted string with similar products
    """
    try:
        similar_products = await search_service.search_similar_to_product(
            product_id=product_id,
            limit=limit
        )

        if not similar_products:
            return f"No similar products found for product ID {product_id}"

        # Get target product info
        target_product = await postgres.get_product(product_id)
        target_name = target_product.name if target_product else f"Product {product_id}"

        response_lines = [f"Products similar to '{target_name}':"]
        response_lines.append("")

        for i, product in enumerate(similar_products, 1):
            lines = [f"{i}. **{product['name']}**"]

            if product.get("brand"):
                lines.append(f"   🏷️ Brand: {product['brand']}")

            if product.get("category"):
                cat_name = product["category"]["name"] if isinstance(
                    product["category"], dict) else product["category"]
                lines.append(f"   📂 Category: {cat_name}")

            lines.append(f"   💰 Price: ${product['price']:.2f}")

            if product.get("average_rating", 0) > 0:
                lines.append(
                    f"   ⭐ Rating: {product['average_rating']:.1f}/5.0 ({product.get('total_ratings', 0)} reviews)")

            if product.get("similarity_score"):
                lines.append(
                    f"   🔗 Similarity: {product['similarity_score']:.3f}")

            lines.append("")
            response_lines.extend(lines)

        return "\n".join(response_lines)

    except Exception as e:
        logger.error(f"Error in search_similar_products: {e}")
        return f"Error finding similar products: {str(e)}"


@app.tool()
async def get_product_suggestions(query: str, limit: int = 10) -> str:
    """
    Get autocomplete suggestions for product search.

    Args:
        query: Partial query for autocomplete
        limit: Number of suggestions to return (1-20)

    Returns:
        Formatted string with product suggestions
    """
    try:
        suggestions = await elasticsearch.get_product_suggestions(query, limit)

        if not suggestions:
            return f"No suggestions found for '{query}'"

        response_lines = [f"Product suggestions for '{query}':"]
        response_lines.extend(
            [f"• {suggestion}" for suggestion in suggestions])

        return "\n".join(response_lines)

    except Exception as e:
        logger.error(f"Error in get_product_suggestions: {e}")
        return f"Error getting suggestions: {str(e)}"


# Recommendation Tools
@app.tool()
async def get_personalized_recommendations(
        user_id: int,
        num_recommendations: int = 10,
        exclude_purchased: bool = True
) -> str:
    """
    Get personalized product recommendations for a specific user.

    Args:
        user_id: ID of the user to get recommendations for
        num_recommendations: Number of recommendations to return (1-50)
        exclude_purchased: Whether to exclude previously purchased products

    Returns:
        Formatted string with personalized recommendations
    """
    try:
        recommendations = await recommendation_service.get_personalized_recommendations(
            user_id=user_id,
            num_recommendations=num_recommendations,
            exclude_purchased=exclude_purchased
        )

        if not recommendations:
            return f"No personalized recommendations found for user {user_id}"

        response_lines = [
            f"🎯 Personalized Recommendations for User {user_id}:"]
        response_lines.append("")

        for i, rec in enumerate(recommendations, 1):
            lines = [f"{i}. **{rec['name']}**"]

            if rec.get("brand"):
                lines.append(f"   🏷️ Brand: {rec['brand']}")

            if rec.get("category"):
                lines.append(f"   📂 Category: {rec['category']}")

            lines.append(f"   💰 Price: ${rec['price']:.2f}")

            if rec.get("average_rating", 0) > 0:
                lines.append(
                    f"   ⭐ Rating: {rec['average_rating']:.1f}/5.0 ({rec.get('total_ratings', 0)} reviews)")

            if rec.get("recommendation_score"):
                lines.append(
                    f"   🎯 Match Score: {rec['recommendation_score']:.3f}")

            if rec.get("reason"):
                lines.append(f"   💡 Why: {rec['reason']}")

            lines.append("")
            response_lines.extend(lines)

        return "\n".join(response_lines)

    except Exception as e:
        logger.error(f"Error in get_personalized_recommendations: {e}")
        return f"Error getting personalized recommendations: {str(e)}"


@app.tool()
async def get_collaborative_recommendations(user_id: int,
                                            num_recommendations: int = 10) -> str:
    """
    Get recommendations based on collaborative filtering (users who bought this also bought).

    Args:
        user_id: ID of the user to get collaborative recommendations for
        num_recommendations: Number of recommendations to return (1-50)

    Returns:
        Formatted string with collaborative recommendations
    """
    try:
        recommendations = await recommendation_service.get_collaborative_recommendations(
            user_id=user_id,
            num_recommendations=num_recommendations
        )

        if not recommendations:
            return f"No collaborative recommendations found for user {user_id}"

        response_lines = [
            f"👥 Collaborative Recommendations for User {user_id}:"]
        response_lines.append("")

        for i, rec in enumerate(recommendations, 1):
            lines = [f"{i}. **{rec['name']}**"]

            if rec.get("brand"):
                lines.append(f"   🏷️ Brand: {rec['brand']}")

            lines.append(f"   💰 Price: ${rec['price']:.2f}")

            if rec.get("average_rating", 0) > 0:
                lines.append(f"   ⭐ Rating: {rec['average_rating']:.1f}/5.0")

            if rec.get("collaborative_score"):
                lines.append(
                    f"   👥 Collaborative Score: {rec['collaborative_score']}")

            if rec.get("reason"):
                lines.append(f"   💡 {rec['reason']}")

            lines.append("")
            response_lines.extend(lines)

        return "\n".join(response_lines)

    except Exception as e:
        logger.error(f"Error in get_collaborative_recommendations: {e}")
        return f"Error getting collaborative recommendations: {str(e)}"


@app.tool()
async def get_trending_products(num_recommendations: int = 10) -> str:
    """
    Get currently trending products based on recent activity.

    Args:
        num_recommendations: Number of trending products to return (1-50)

    Returns:
        Formatted string with trending products
    """
    try:
        recommendations = await recommendation_service.get_trending_recommendations(
            num_recommendations=num_recommendations
        )

        if not recommendations:
            return "No trending products found"

        response_lines = [f"🔥 Trending Products:"]
        response_lines.append("")

        for i, rec in enumerate(recommendations, 1):
            lines = [f"{i}. **{rec['name']}**"]

            if rec.get("brand"):
                lines.append(f"   🏷️ Brand: {rec['brand']}")

            lines.append(f"   💰 Price: ${rec['price']:.2f}")

            if rec.get("average_rating", 0) > 0:
                lines.append(f"   ⭐ Rating: {rec['average_rating']:.1f}/5.0")

            if rec.get("purchase_count"):
                lines.append(f"   📊 Purchases: {rec['purchase_count']}")

            lines.append("")
            response_lines.extend(lines)

        return "\n".join(response_lines)

    except Exception as e:
        logger.error(f"Error in get_trending_products: {e}")
        return f"Error getting trending products: {str(e)}"


@app.tool()
async def get_hybrid_recommendations(user_id: int,
                                     num_recommendations: int = 10) -> str:
    """
    Get hybrid recommendations combining multiple recommendation approaches.

    Args:
        user_id: ID of the user to get hybrid recommendations for
        num_recommendations: Number of recommendations to return (1-50)

    Returns:
        Formatted string with hybrid recommendations
    """
    try:
        recommendations = await recommendation_service.get_hybrid_recommendations(
            user_id=user_id,
            num_recommendations=num_recommendations
        )

        if not recommendations:
            return f"No hybrid recommendations found for user {user_id}"

        response_lines = [f"🔀 Hybrid Recommendations for User {user_id}:"]
        response_lines.append("")

        for i, rec in enumerate(recommendations, 1):
            lines = [f"{i}. **{rec['name']}**"]

            if rec.get("brand"):
                lines.append(f"   🏷️ Brand: {rec['brand']}")

            lines.append(f"   💰 Price: ${rec['price']:.2f}")

            if rec.get("average_rating", 0) > 0:
                lines.append(f"   ⭐ Rating: {rec['average_rating']:.1f}/5.0")

            if rec.get("hybrid_score"):
                lines.append(f"   🔀 Hybrid Score: {rec['hybrid_score']:.3f}")

            if rec.get("reason"):
                lines.append(f"   💡 {rec['reason']}")

            lines.append("")
            response_lines.extend(lines)

        return "\n".join(response_lines)

    except Exception as e:
        logger.error(f"Error in get_hybrid_recommendations: {e}")
        return f"Error getting hybrid recommendations: {str(e)}"


# User Management Tools
@app.tool()
async def get_user_profile(user_id: int) -> str:
    """
    Get detailed user profile information.

    Args:
        user_id: ID of the user to get profile for

    Returns:
        Formatted string with user profile information
    """
    try:
        user = await postgres.get_user(user_id)
        if not user:
            return f"User with ID {user_id} not found"

        response_lines = [
            f"👤 User Profile: {user.first_name} {user.last_name}"]
        response_lines.append("=" * 40)
        response_lines.append("")

        response_lines.append(f"🆔 User ID: {user.id}")
        response_lines.append(f"📧 Email: {user.email}")
        response_lines.append(f"👤 Username: {user.username}")

        if user.age:
            response_lines.append(f"🎂 Age: {user.age}")

        if user.gender:
            response_lines.append(f"⚧️ Gender: {user.gender}")

        if user.location:
            response_lines.append(f"📍 Location: {user.location}")

        response_lines.append(
            f"📅 Member Since: {user.created_at.strftime('%Y-%m-%d')}")
        response_lines.append(f"✅ Active: {'Yes' if user.is_active else 'No'}")

        # Preferences
        if user.preferences:
            response_lines.append("")
            response_lines.append("🎯 Preferences:")
            for key, value in user.preferences.items():
                if value:
                    if isinstance(value, list):
                        response_lines.append(
                            f"   • {key}: {', '.join(map(str, value))}")
                    else:
                        response_lines.append(f"   • {key}: {value}")

        return "\n".join(response_lines)

    except Exception as e:
        logger.error(f"Error in get_user_profile: {e}")
        return f"Error getting user profile: {str(e)}"


@app.tool()
async def get_user_purchase_history(user_id: int, limit: int = 20) -> str:
    """
    Get user's purchase history.

    Args:
        user_id: ID of the user
        limit: Number of recent purchases to return (1-100)

    Returns:
        Formatted string with purchase history
    """
    try:
        purchases = await postgres.get_user_purchase_history(user_id,
                                                             limit=limit)

        if not purchases:
            return f"No purchase history found for user {user_id}"

        total_spent = sum(
            purchase.price_paid * purchase.quantity for purchase in purchases)
        total_items = sum(purchase.quantity for purchase in purchases)

        response_lines = [f"🛒 Purchase History for User {user_id} ({len(purchases)} recent purchases)"]
        response_lines.append("=" * 50)
        response_lines.append("")

        response_lines.append(f"💰 Total Spent: ${total_spent:.2f}")
        response_lines.append(f"📦 Total Items: {total_items}")
        response_lines.append("")

        for i, purchase in enumerate(purchases[:20], 1):  # Show top 20
            response_lines.append(f"{i}. **{purchase.product.name}**")
            response_lines.append(
                f"   🏷️ Price: ${purchase.price_paid:.2f} x{purchase.quantity}")
            response_lines.append(
                f"   📅 Date: {purchase.purchase_date.strftime('%Y-%m-%d %H:%M')}")

            if purchase.product.brand:
                response_lines.append(f"   🏪 Brand: {purchase.product.brand}")

            if purchase.product.category:
                response_lines.append(
                    f"   📂 Category: {purchase.product.category.name}")

            if purchase.order_id:
                response_lines.append(f"   📋 Order: {purchase.order_id}")

            response_lines.append("")

        return "\n".join(response_lines)

    except Exception as e:
        logger.error(f"Error in get_user_purchase_history: {e}")
        return f"Error getting purchase history: {str(e)}"


@app.tool()
async def analyze_user_preferences(user_id: int) -> str:
    """
    Analyze user preferences based on purchase and interaction history.

    Args:
        user_id: ID of the user to analyze

    Returns:
        Formatted string with preference analysis
    """
    try:
        # Get user data
        user = await postgres.get_user(user_id)
        if not user:
            return f"User with ID {user_id} not found"

        # Get purchase and interaction history
        purchases = await postgres.get_user_purchase_history(user_id,
                                                             limit=100)
        interactions = await postgres.get_user_interactions(user_id, limit=200)

        response_lines = [
            f"🔍 Preference Analysis for {user.first_name} {user.last_name}"]
        response_lines.append("=" * 60)
        response_lines.append("")

        # Analyze purchase patterns
        if purchases:
            response_lines.append("🛒 Purchase Pattern Analysis:")

            # Category preferences
            category_counts = {}
            brand_counts = {}

            for purchase in purchases:
                if purchase.product.category:
                    cat_name = purchase.product.category.name
                    category_counts[cat_name] = category_counts.get(cat_name,
                                                                    0) + purchase.quantity

                if purchase.product.brand:
                    brand_counts[purchase.product.brand] = brand_counts.get(
                        purchase.product.brand, 0) + purchase.quantity

            # Top categories
            if category_counts:
                top_categories = sorted(category_counts.items(),
                                        key=lambda x: x[1], reverse=True)[:5]
                response_lines.append("   📂 Preferred Categories:")
                for cat, count in top_categories:
                    percentage = (count / sum(category_counts.values())) * 100
                    response_lines.append(
                        f"      • {cat}: {count} items ({percentage:.1f}%)")

            # Top brands
            if brand_counts:
                top_brands = sorted(brand_counts.items(), key=lambda x: x[1],
                                    reverse=True)[:5]
                response_lines.append("   🏪 Preferred Brands:")
                for brand, count in top_brands:
                    percentage = (count / sum(brand_counts.values())) * 100
                    response_lines.append(
                        f"      • {brand}: {count} items ({percentage:.1f}%)")

        response_lines.append("")

        # Current explicit preferences
        if user.preferences:
            response_lines.append("🎯 Current Explicit Preferences:")
            for key, value in user.preferences.items():
                if value:
                    if isinstance(value, list):
                        response_lines.append(
                            f"   • {key}: {', '.join(map(str, value))}")
                    else:
                        response_lines.append(f"   • {key}: {value}")

        return "\n".join(response_lines)

    except Exception as e:
        logger.error(f"Error in analyze_user_preferences: {e}")
        return f"Error analyzing user preferences: {str(e)}"


# Resource endpoints
@app.resource("ecommerce://products")
async def get_products_resource() -> str:
    """Get information about the product catalog."""
    return """
    E-commerce Product Catalog

    This resource provides access to the complete product database with advanced search capabilities:

    Features:
    • Full-text search across product names and descriptions
    • Category-based filtering and faceted search
    • Brand and price range filtering
    • Rating and popularity sorting
    • Real-time inventory status
    • Semantic search using AI embeddings

    Use the search_products tool to query this catalog.
    """


@app.resource("ecommerce://recommendations")
async def get_recommendations_resource() -> str:
    """Get information about the recommendation system."""
    return """
    AI-Powered Recommendation Engine

    Advanced recommendation system using multiple algorithms:

    Algorithms Available:
    • Personalized: Based on user preferences and purchase history
    • Collaborative: "Users like you also bought" approach
    • Content-Based: Product similarity using AI embeddings
    • Hybrid: Combines multiple approaches for best results
    • Trending: Real-time popularity analysis

    All recommendations include explanations for transparency.
    """


@app.resource("ecommerce://users")
async def get_users_resource() -> str:
    """Get information about the user management system."""
    return """
    User Management System

    Comprehensive user profile and behavior tracking:

    Features:
    • Detailed user profiles with demographics and preferences
    • Complete purchase history tracking
    • Interaction behavior monitoring (views, clicks, etc.)
    • Preference learning and adaptation
    • Spending pattern analysis
    • Privacy-compliant data handling

    Use user management tools to access and analyze user data.
    """


# Server initialization
async def initialize_server():
    """Initialize the FastMCP server and its dependencies"""
    try:
        logger.info("Initializing FastMCP server...")

        # Initialize database connections
        await elasticsearch.initialize_indices()

        logger.info(
            f"FastMCP server '{settings.mcp_server_name}' initialized successfully")
        return True
    except Exception as e:
        logger.error(f"Error initializing FastMCP server: {e}")
        return False


async def shutdown_server():
    """Shutdown the FastMCP server and cleanup resources"""
    try:
        logger.info("Shutting down FastMCP server...")

        # Cleanup connections
        await elasticsearch.close()
        await faiss.save_indices()

        postgres.close_session()

        logger.info("FastMCP server shutdown complete")
    except Exception as e:
        logger.error(f"Error during server shutdown: {e}")


# Export the FastMCP app
__all__ = ["app", "initialize_server", "shutdown_server"]