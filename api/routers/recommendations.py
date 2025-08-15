import traceback
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query, status

from api.models.schemas import (
    RecommendationRequest, RecommendationResponse, RecommendationItem,
    RecommendationType
)
from services.recommendation_service import RecommendationService
from connectors.postgres_connector import PostgresConnector
from utils.logger import logger

router = APIRouter()

# Initialize services
recommendation_service = RecommendationService()
postgres = PostgresConnector()


@router.post("/", response_model=RecommendationResponse)
async def get_recommendations(request: RecommendationRequest):
    """Get recommendations based on the request parameters"""
    try:
        if request.recommendation_type == RecommendationType.PERSONALIZED:
            if not request.user_id:
                raise HTTPException(status_code=400,
                                    detail="user_id is required for personalized recommendations")

            recommendations = await recommendation_service.get_personalized_recommendations(
                user_id=request.user_id,
                num_recommendations=request.num_recommendations,
                exclude_purchased=request.exclude_purchased
            )

        elif request.recommendation_type == RecommendationType.SIMILAR:
            if not request.product_id:
                raise HTTPException(status_code=400,
                                    detail="product_id is required for similar product recommendations")

            recommendations = await recommendation_service.get_similar_product_recommendations(
                product_id=request.product_id,
                num_recommendations=request.num_recommendations
            )

        elif request.recommendation_type == RecommendationType.COLLABORATIVE:
            if not request.user_id:
                raise HTTPException(status_code=400,
                                    detail="user_id is required for collaborative recommendations")

            recommendations = await recommendation_service.get_collaborative_recommendations(
                user_id=request.user_id,
                num_recommendations=request.num_recommendations
            )

        elif request.recommendation_type == RecommendationType.TRENDING:
            recommendations = await recommendation_service.get_trending_recommendations(
                num_recommendations=request.num_recommendations
            )

        elif request.recommendation_type == RecommendationType.HYBRID:
            if not request.user_id:
                raise HTTPException(status_code=400,
                                    detail="user_id is required for hybrid recommendations")

            recommendations = await recommendation_service.get_hybrid_recommendations(
                user_id=request.user_id,
                num_recommendations=request.num_recommendations
            )

        else:
            raise HTTPException(status_code=400,
                                detail="Invalid recommendation type")

        # Convert to RecommendationItem objects
        recommendation_items = []
        for rec in recommendations:
            recommendation_items.append(RecommendationItem(
                product_id=rec["product_id"],
                name=rec["name"],
                description=rec.get("description"),
                price=rec["price"],
                brand=rec.get("brand"),
                category=rec.get("category"),
                average_rating=rec.get("average_rating", 0),
                total_ratings=rec.get("total_ratings", 0),
                image_urls=rec.get("image_urls"),
                recommendation_score=rec.get(
                    "recommendation_score") or rec.get(
                    "similarity_score") or rec.get(
                    "collaborative_score") or rec.get("hybrid_score"),
                similarity_score=rec.get("similarity_score"),
                reason=rec.get("reason")
            ))

        return RecommendationResponse(
            data=recommendation_items,
            recommendation_type=request.recommendation_type,
            user_id=request.user_id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting recommendations: {e}")
        raise HTTPException(status_code=500,
                            detail="Error generating recommendations")


@router.get("/personalized/{user_id}", response_model=RecommendationResponse)
async def get_personalized_recommendations(
        user_id: int,
        num_recommendations: int = Query(10, ge=1, le=50,
                                         description="Number of recommendations"),
        exclude_purchased: bool = Query(True,
                                        description="Exclude previously purchased products")
):
    """Get personalized recommendations for a user"""
    try:
        # Check if user exists
        user = await postgres.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        recommendations = await recommendation_service.get_personalized_recommendations(
            user_id=user_id,
            num_recommendations=num_recommendations,
            exclude_purchased=exclude_purchased
        )

        # Convert to RecommendationItem objects
        recommendation_items = []
        for rec in recommendations:
            recommendation_items.append(RecommendationItem(
                product_id=rec["product_id"],
                name=rec["name"],
                description=rec.get("description"),
                price=rec["price"],
                brand=rec.get("brand"),
                category=rec.get("category"),
                average_rating=rec.get("average_rating", 0),
                total_ratings=rec.get("total_ratings", 0),
                image_urls=rec.get("image_urls"),
                recommendation_score=rec.get("recommendation_score"),
                similarity_score=rec.get("similarity_score"),
                reason=rec.get("reason")
            ))

        return RecommendationResponse(
            data=recommendation_items,
            recommendation_type=RecommendationType.PERSONALIZED,
            user_id=user_id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error getting personalized recommendations for user {user_id}: {e}")
        raise HTTPException(status_code=500,
                            detail="Error generating personalized recommendations")


@router.get("/similar/{product_id}", response_model=RecommendationResponse)
async def get_similar_products(
        product_id: int,
        num_recommendations: int = Query(10, ge=1, le=50,
                                         description="Number of similar products")
):
    """Get products similar to a specific product"""
    try:
        # Check if product exists
        product = await postgres.get_product(product_id)
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")

        recommendations = await recommendation_service.get_similar_product_recommendations(
            product_id=product_id,
            num_recommendations=num_recommendations
        )

        # Convert to RecommendationItem objects
        recommendation_items = []
        for rec in recommendations:
            recommendation_items.append(RecommendationItem(
                product_id=rec["product_id"],
                name=rec["name"],
                description=rec.get("description"),
                price=rec["price"],
                brand=rec.get("brand"),
                category=rec.get("category"),
                average_rating=rec.get("average_rating", 0),
                total_ratings=rec.get("total_ratings", 0),
                image_urls=rec.get("image_urls"),
                similarity_score=rec.get("similarity_score"),
                reason=rec.get("reason")
            ))

        return RecommendationResponse(
            data=recommendation_items,
            recommendation_type=RecommendationType.SIMILAR,
            user_id=None
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error getting similar products for product {product_id}: {e}")
        raise HTTPException(status_code=500,
                            detail="Error finding similar products")


@router.get("/collaborative/{user_id}", response_model=RecommendationResponse)
async def get_collaborative_recommendations(
        user_id: int,
        num_recommendations: int = Query(10, ge=1, le=50,
                                         description="Number of recommendations")
):
    """Get collaborative filtering recommendations for a user"""
    try:
        # Check if user exists
        user = await postgres.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        recommendations = await recommendation_service.get_collaborative_recommendations(
            user_id=user_id,
            num_recommendations=num_recommendations
        )

        # Convert to RecommendationItem objects
        recommendation_items = []
        for rec in recommendations:
            recommendation_items.append(RecommendationItem(
                product_id=rec["product_id"],
                name=rec["name"],
                description=rec.get("description"),
                price=rec["price"],
                brand=rec.get("brand"),
                category=rec.get("category"),
                average_rating=rec.get("average_rating", 0),
                total_ratings=rec.get("total_ratings", 0),
                image_urls=rec.get("image_urls"),
                recommendation_score=rec.get("collaborative_score"),
                reason=rec.get("reason")
            ))

        return RecommendationResponse(
            data=recommendation_items,
            recommendation_type=RecommendationType.COLLABORATIVE,
            user_id=user_id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error getting collaborative recommendations for user {user_id}: {e}")
        raise HTTPException(status_code=500,
                            detail="Error generating collaborative recommendations")


@router.get("/trending", response_model=RecommendationResponse)
async def get_trending_products(
        num_recommendations: int = Query(10, ge=1, le=50,
                                         description="Number of trending products")
):
    """Get currently trending products"""
    try:
        recommendations = await recommendation_service.get_trending_recommendations(
            num_recommendations=num_recommendations
        )

        # Convert to RecommendationItem objects
        recommendation_items = []
        for rec in recommendations:
            recommendation_items.append(RecommendationItem(
                product_id=rec["product_id"],
                name=rec["name"],
                description=rec.get("description"),
                price=rec["price"],
                brand=rec.get("brand"),
                category=rec.get("category"),
                average_rating=rec.get("average_rating", 0),
                total_ratings=rec.get("total_ratings", 0),
                image_urls=rec.get("image_urls"),
                recommendation_score=rec.get("purchase_count"),
                reason=rec.get("reason")
            ))

        return RecommendationResponse(
            data=recommendation_items,
            recommendation_type=RecommendationType.TRENDING,
            user_id=None
        )

    except Exception as e:
        logger.error(f"Error getting trending products: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500,
                            detail="Error getting trending products")


@router.get("/hybrid/{user_id}", response_model=RecommendationResponse)
async def get_hybrid_recommendations(
        user_id: int,
        num_recommendations: int = Query(10, ge=1, le=50,
                                         description="Number of recommendations")
):
    """Get hybrid recommendations combining multiple approaches"""
    try:
        # Check if user exists
        user = await postgres.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        recommendations = await recommendation_service.get_hybrid_recommendations(
            user_id=user_id,
            num_recommendations=num_recommendations
        )

        # Convert to RecommendationItem objects
        recommendation_items = []
        for rec in recommendations:
            recommendation_items.append(RecommendationItem(
                product_id=rec["product_id"],
                name=rec["name"],
                description=rec.get("description"),
                price=rec["price"],
                brand=rec.get("brand"),
                category=rec.get("category"),
                average_rating=rec.get("average_rating", 0),
                total_ratings=rec.get("total_ratings", 0),
                image_urls=rec.get("image_urls"),
                recommendation_score=rec.get("hybrid_score"),
                similarity_score=rec.get("similarity_score"),
                reason=rec.get("reason")
            ))

        return RecommendationResponse(
            data=recommendation_items,
            recommendation_type=RecommendationType.HYBRID,
            user_id=user_id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error getting hybrid recommendations for user {user_id}: {e}")
        raise HTTPException(status_code=500,
                            detail="Error generating hybrid recommendations")


@router.get("/explain/{user_id}/{product_id}")
async def explain_recommendation(user_id: int, product_id: int):
    """Get explanation for why a product is recommended to a user"""
    try:
        # Check if user and product exist
        user = await postgres.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        product = await postgres.get_product(product_id)
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")

        # Get user's purchase history and preferences
        purchase_history = await postgres.get_user_purchase_history(user_id,
                                                                    limit=50)

        # Generate explanation
        explanation = await _generate_recommendation_explanation(user, product,
                                                                 purchase_history)

        return {
            "user_id": user_id,
            "product_id": product_id,
            "user_name": f"{user.first_name} {user.last_name}",
            "product_name": product.name,
            "explanation": explanation
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error explaining recommendation for user {user_id}, product {product_id}: {e}")
        raise HTTPException(status_code=500,
                            detail="Error generating recommendation explanation")


@router.get("/stats/{user_id}")
async def get_recommendation_stats(user_id: int):
    """Get recommendation statistics for a user"""
    try:
        # Check if user exists
        user = await postgres.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Get various recommendation types
        personalized = await recommendation_service.get_personalized_recommendations(
            user_id, 5)
        collaborative = await recommendation_service.get_collaborative_recommendations(
            user_id, 5)
        trending = await recommendation_service.get_trending_recommendations(5)

        # Get user analytics
        purchase_history = await postgres.get_user_purchase_history(user_id,
                                                                    limit=100)
        interaction_history = await postgres.get_user_interactions(user_id,
                                                                   limit=200)

        return {
            "user_id": user_id,
            "user_name": f"{user.first_name} {user.last_name}",
            "recommendation_counts": {
                "personalized": len(personalized),
                "collaborative": len(collaborative),
                "trending": len(trending)
            },
            "user_activity": {
                "total_purchases": len(purchase_history),
                "total_interactions": len(interaction_history),
                "recent_activity": len(
                    [p for p in purchase_history if p.purchase_date]) > 0
            },
            "preference_status": {
                "has_explicit_preferences": bool(user.preferences),
                "has_purchase_history": len(purchase_history) > 0,
                "has_interaction_history": len(interaction_history) > 0
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error getting recommendation stats for user {user_id}: {e}")
        raise HTTPException(status_code=500,
                            detail="Error getting recommendation statistics")


# Helper Functions

async def _generate_recommendation_explanation(user, product,
                                               purchase_history):
    """Generate detailed explanation for a recommendation"""
    explanations = []

    # Check user preferences
    if user.preferences:
        if product.category and user.preferences.get('preferred_categories'):
            if product.category.name in user.preferences[
                'preferred_categories']:
                explanations.append(
                    f"This {product.category.name} product matches your preferred categories.")

        if product.brand and user.preferences.get('preferred_brands'):
            if product.brand in user.preferences['preferred_brands']:
                explanations.append(
                    f"You have shown preference for {product.brand} products.")

        if user.preferences.get('price_range'):
            price_range = user.preferences['price_range']
            if _price_in_range(product.price, price_range):
                explanations.append(
                    f"This product fits your {price_range} price preference.")

    # Check purchase history patterns
    if purchase_history:
        # Analyze category patterns
        category_counts = {}
        brand_counts = {}

        for purchase in purchase_history[-20:]:  # Recent purchases
            if purchase.product.category:
                cat_name = purchase.product.category.name
                category_counts[cat_name] = category_counts.get(cat_name,
                                                                0) + 1

            if purchase.product.brand:
                brand_counts[purchase.product.brand] = brand_counts.get(
                    purchase.product.brand, 0) + 1

        if product.category and product.category.name in category_counts:
            explanations.append(
                f"You frequently purchase {product.category.name} products.")

        if product.brand and product.brand in brand_counts:
            explanations.append(
                f"You have previously bought {product.brand} products.")

        # Price pattern analysis
        recent_prices = [p.price_paid for p in purchase_history[-10:]]
        if recent_prices:
            avg_price = sum(recent_prices) / len(recent_prices)
            if abs(product.price - avg_price) / avg_price < 0.3:  # Within 30% of average
                explanations.append(
                    f"This product's price (${product.price:.2f}) is similar to your typical purchases.")

    # Product quality indicators
    if product.average_rating >= 4.0:
        explanations.append(
            f"This is a highly-rated product ({product.average_rating:.1f}/5.0 stars).")

    if product.total_ratings > 50:
        explanations.append(
            f"This product has been reviewed by many customers ({product.total_ratings} reviews).")

    # Default explanation
    if not explanations:
        explanations.append(
            "This product was selected based on similarity to your interests and popular choices.")

    return " ".join(explanations)


def _price_in_range(price: float, price_range: str) -> bool:
    """Check if price fits in the specified range"""
    if price_range == "budget" and price < 50:
        return True
    elif price_range == "mid-range" and 50 <= price < 200:
        return True
    elif price_range == "premium" and price >= 200:
        return True
    return False