from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends, Query, status
from sqlalchemy.orm import Session

from api.models.schemas import (
    User, UserCreate, UserUpdate, UserResponse, UsersResponse,
    Purchase, PurchaseCreate, PurchaseResponse, PurchasesResponse,
    Interaction, InteractionCreate, InteractionResponse, InteractionsResponse,
    Rating, RatingCreate, RatingResponse, RatingsResponse,
    UserAnalytics, AnalyticsResponse, UserPreferences, PreferencesUpdate,
    PreferencesResponse
)
from config.database import get_db
from connectors.postgres_connector import PostgresConnector
from services.embedding_service import EmbeddingService
from connectors.faiss_connector import FaissConnector
from utils.logger import logger

router = APIRouter()

# Initialize services
postgres = PostgresConnector()
embedding_service = EmbeddingService()
faiss = FaissConnector()


@router.get("/", response_model=UsersResponse)
async def get_users(
        skip: int = Query(0, ge=0, description="Number of users to skip"),
        limit: int = Query(20, ge=1, le=100,
                           description="Number of users to return"),
        active_only: bool = Query(True, description="Only return active users")
):
    """Get users with pagination"""
    try:
        users = await postgres.get_users(skip=skip, limit=limit,
                                         active_only=active_only)
        total = await postgres.count_users(active_only=active_only)

        return UsersResponse(data=users, total=total)

    except Exception as e:
        logger.error(f"Error getting users: {e}")
        raise HTTPException(status_code=500, detail="Error retrieving users")


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: int):
    """Get a specific user by ID"""
    try:
        user = await postgres.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        return UserResponse(data=user)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Error retrieving user")


@router.post("/", response_model=UserResponse,
             status_code=status.HTTP_201_CREATED)
async def create_user(user: UserCreate):
    """Create a new user"""
    try:
        # Check if email already exists
        existing_user = await postgres.get_user_by_email(user.email)
        if existing_user:
            raise HTTPException(status_code=400,
                                detail="Email already registered")

        # Create user in database
        user_data = user.dict()
        new_user = await postgres.create_user(user_data)

        if not new_user:
            raise HTTPException(status_code=400, detail="Error creating user")

        # Generate user embedding based on preferences
        if new_user.preferences:
            user_embedding = await embedding_service.encode_user_preferences({
                "id": new_user.id,
                "age": new_user.age,
                "gender": new_user.gender,
                "location": new_user.location,
                "preferences": new_user.preferences
            })

            await faiss.add_user_vector(new_user.id, user_embedding)

        return UserResponse(
            data=new_user,
            message="User created successfully"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating user: {e}")
        raise HTTPException(status_code=500, detail="Error creating user")


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(user_id: int, user_update: UserUpdate):
    """Update a user"""
    try:
        # Check if user exists
        existing_user = await postgres.get_user(user_id)
        if not existing_user:
            raise HTTPException(status_code=404, detail="User not found")

        # Update user in database
        update_data = user_update.dict(exclude_unset=True)
        updated_user = await postgres.update_user(user_id, update_data)

        if not updated_user:
            raise HTTPException(status_code=400, detail="Error updating user")

        # Update user embedding if preferences changed
        if "preferences" in update_data or any(
                field in update_data for field in
                ["age", "gender", "location"]):
            user_embedding = await embedding_service.encode_user_preferences({
                "id": updated_user.id,
                "age": updated_user.age,
                "gender": updated_user.gender,
                "location": updated_user.location,
                "preferences": updated_user.preferences or {}
            })

            await faiss.add_user_vector(updated_user.id, user_embedding)

        return UserResponse(
            data=updated_user,
            message="User updated successfully"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Error updating user")


@router.delete("/{user_id}")
async def delete_user(user_id: int):
    """Delete a user (soft delete)"""
    try:
        # Check if user exists
        existing_user = await postgres.get_user(user_id)
        if not existing_user:
            raise HTTPException(status_code=404, detail="User not found")

        # Soft delete (set is_active to False)
        success = await postgres.soft_delete_user(user_id)

        if not success:
            raise HTTPException(status_code=400, detail="Error deleting user")

        return {"message": "User deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Error deleting user")


# Purchase History Endpoints

@router.get("/{user_id}/purchases", response_model=PurchasesResponse)
async def get_user_purchases(
        user_id: int,
        limit: int = Query(50, ge=1, le=200,
                           description="Number of purchases to return")
):
    """Get user's purchase history"""
    try:
        # Check if user exists
        user = await postgres.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        purchases = await postgres.get_user_purchase_history(user_id,
                                                             limit=limit)

        return PurchasesResponse(
            data=purchases,
            total=len(purchases)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting purchases for user {user_id}: {e}")
        raise HTTPException(status_code=500,
                            detail="Error retrieving purchase history")


@router.post("/{user_id}/purchases", response_model=PurchaseResponse,
             status_code=status.HTTP_201_CREATED)
async def add_purchase(user_id: int, purchase: PurchaseCreate):
    """Add a new purchase for a user"""
    try:
        # Verify user exists
        user = await postgres.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Verify product exists
        product = await postgres.get_product(purchase.product_id)
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")

        # Ensure user_id matches
        purchase_data = purchase.dict()
        purchase_data["user_id"] = user_id

        new_purchase = await postgres.add_purchase(purchase_data)

        if not new_purchase:
            raise HTTPException(status_code=400,
                                detail="Error adding purchase")

        # Update user embedding based on new purchase
        await _update_user_embedding_from_purchases(user_id)

        return PurchaseResponse(
            data=new_purchase,
            message="Purchase added successfully"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding purchase for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Error adding purchase")


# User Interactions Endpoints

@router.get("/{user_id}/interactions", response_model=InteractionsResponse)
async def get_user_interactions(
        user_id: int,
        interaction_type: Optional[str] = Query(None,
                                                description="Filter by interaction type"),
        limit: int = Query(100, ge=1, le=500,
                           description="Number of interactions to return")
):
    """Get user's interaction history"""
    try:
        # Check if user exists
        user = await postgres.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        interactions = await postgres.get_user_interactions(user_id,
                                                            limit=limit)

        # Filter by interaction type if specified
        if interaction_type:
            interactions = [i for i in interactions if
                            i.interaction_type == interaction_type]

        return InteractionsResponse(
            data=interactions,
            total=len(interactions)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting interactions for user {user_id}: {e}")
        raise HTTPException(status_code=500,
                            detail="Error retrieving user interactions")


@router.post("/{user_id}/interactions", response_model=InteractionResponse,
             status_code=status.HTTP_201_CREATED)
async def log_user_interaction(user_id: int, interaction: InteractionCreate):
    """Log a user interaction"""
    try:
        # Verify user exists
        user = await postgres.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Verify product exists
        product = await postgres.get_product(interaction.product_id)
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")

        # Ensure user_id matches
        interaction_data = interaction.dict()
        interaction_data["user_id"] = user_id

        new_interaction = await postgres.log_user_interaction(interaction_data)

        if not new_interaction:
            raise HTTPException(status_code=400,
                                detail="Error logging interaction")

        return InteractionResponse(
            data=new_interaction,
            message="Interaction logged successfully"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error logging interaction for user {user_id}: {e}")
        raise HTTPException(status_code=500,
                            detail="Error logging interaction")


# Rating Endpoints

@router.post("/{user_id}/ratings", response_model=RatingResponse,
             status_code=status.HTTP_201_CREATED)
async def add_rating(user_id: int, rating: RatingCreate):
    """Add a product rating"""
    try:
        # Verify user exists
        user = await postgres.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Verify product exists
        product = await postgres.get_product(rating.product_id)
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")

        # Ensure user_id matches
        rating_data = rating.dict()
        rating_data["user_id"] = user_id

        new_rating = await postgres.add_rating(rating_data)

        if not new_rating:
            raise HTTPException(status_code=400, detail="Error adding rating")

        return RatingResponse(
            data=new_rating,
            message="Rating added successfully"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding rating for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Error adding rating")


# Analytics Endpoints

@router.get("/{user_id}/analytics", response_model=AnalyticsResponse)
async def get_user_analytics(user_id: int):
    """Get comprehensive user analytics"""
    try:
        # Check if user exists
        user = await postgres.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Get purchase history
        purchases = await postgres.get_user_purchase_history(user_id,
                                                             limit=1000)

        # Get interactions
        interactions = await postgres.get_user_interactions(user_id,
                                                            limit=1000)

        # Calculate analytics
        total_purchases = len(purchases)
        total_spent = sum(p.price_paid * p.quantity for p in purchases)
        avg_order_value = total_spent / total_purchases if total_purchases > 0 else 0

        # Analyze favorite categories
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

        favorite_categories = [
            {"name": cat, "count": count,
             "percentage": (count / sum(category_counts.values())) * 100}
            for cat, count in
            sorted(category_counts.items(), key=lambda x: x[1], reverse=True)[
            :5]
        ]

        favorite_brands = [
            {"name": brand, "count": count,
             "percentage": (count / sum(brand_counts.values())) * 100}
            for brand, count in
            sorted(brand_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        ]

        # Analyze interaction stats
        interaction_stats = {}
        for interaction in interactions:
            interaction_stats[
                interaction.interaction_type] = interaction_stats.get(
                interaction.interaction_type, 0) + 1

        # Get last activity
        last_activity = None
        if interactions:
            last_activity = max(
                interaction.timestamp for interaction in interactions)
        elif purchases:
            last_activity = max(
                purchase.purchase_date for purchase in purchases)

        analytics = UserAnalytics(
            user_id=user_id,
            total_purchases=total_purchases,
            total_spent=total_spent,
            average_order_value=avg_order_value,
            favorite_categories=favorite_categories,
            favorite_brands=favorite_brands,
            interaction_stats=interaction_stats,
            last_activity=last_activity
        )

        return AnalyticsResponse(data=analytics)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting analytics for user {user_id}: {e}")
        raise HTTPException(status_code=500,
                            detail="Error retrieving user analytics")


# Preferences Endpoints

@router.get("/{user_id}/preferences", response_model=PreferencesResponse)
async def get_user_preferences(user_id: int):
    """Get user preferences"""
    try:
        user = await postgres.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        preferences = UserPreferences(**(user.preferences or {}))

        return PreferencesResponse(data=preferences)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting preferences for user {user_id}: {e}")
        raise HTTPException(status_code=500,
                            detail="Error retrieving user preferences")


@router.put("/{user_id}/preferences", response_model=PreferencesResponse)
async def update_user_preferences(user_id: int,
                                  preferences_update: PreferencesUpdate):
    """Update user preferences"""
    try:
        # Check if user exists
        user = await postgres.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Update preferences
        current_prefs = user.preferences or {}
        new_prefs = preferences_update.preferences.dict(exclude_unset=True)
        current_prefs.update(new_prefs)

        # Update in database
        success = await postgres.update_user_preferences(user_id,
                                                         current_prefs)

        if not success:
            raise HTTPException(status_code=400,
                                detail="Error updating preferences")

        # Update user embedding
        user_embedding = await embedding_service.encode_user_preferences({
            "id": user_id,
            "age": user.age,
            "gender": user.gender,
            "location": user.location,
            "preferences": current_prefs
        })

        await faiss.add_user_vector(user_id, user_embedding)

        updated_preferences = UserPreferences(**current_prefs)

        return PreferencesResponse(
            data=updated_preferences,
            message="Preferences updated successfully"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating preferences for user {user_id}: {e}")
        raise HTTPException(status_code=500,
                            detail="Error updating user preferences")


@router.get("/{user_id}/similar")
async def get_similar_users(
        user_id: int,
        limit: int = Query(10, ge=1, le=50,
                           description="Number of similar users to return")
):
    """Get users similar to the specified user"""
    try:
        # Check if user exists
        user = await postgres.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Generate user embedding
        purchase_history = await postgres.get_user_purchase_history(user_id,
                                                                    limit=100)
        interaction_history = await postgres.get_user_interactions(user_id,
                                                                   limit=200)

        user_embedding = await embedding_service.compute_user_profile_embedding(
            user_data={
                "id": user.id,
                "age": user.age,
                "gender": user.gender,
                "location": user.location,
                "preferences": user.preferences or {}
            },
            purchase_history=[{
                "product_name": p.product.name,
                "category_name": p.product.category.name if p.product.category else None,
                "brand": p.product.brand
            } for p in purchase_history],
            interaction_history=[{
                "product_name": getattr(i, 'product_name', None),
                "interaction_type": i.interaction_type
            } for i in interaction_history]
        )

        # Find similar users
        similar_users = await faiss.search_similar_users(
            user_embedding,
            k=limit + 1,  # +1 to account for the user themselves
            exclude_ids=[user_id]
        )

        # Get user details
        result_users = []
        for similar_user_id, similarity_score in similar_users:
            similar_user = await postgres.get_user(similar_user_id)
            if similar_user and similar_user.is_active:
                result_users.append({
                    "id": similar_user.id,
                    "username": similar_user.username,
                    "first_name": similar_user.first_name,
                    "last_name": similar_user.last_name,
                    "similarity_score": similarity_score,
                    "location": similar_user.location,
                    "age": similar_user.age
                })

        return {
            "similar_users": result_users[:limit],
            "total": len(result_users),
            "message": f"Found {len(result_users)} users similar to {user.first_name} {user.last_name}"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting similar users for {user_id}: {e}")
        raise HTTPException(status_code=500,
                            detail="Error finding similar users")


# Helper Functions

async def _update_user_embedding_from_purchases(user_id: int):
    """Update user embedding based on purchase history"""
    try:
        user = await postgres.get_user(user_id)
        if not user:
            return

        purchase_history = await postgres.get_user_purchase_history(user_id,
                                                                    limit=100)
        interaction_history = await postgres.get_user_interactions(user_id,
                                                                   limit=200)

        user_embedding = await embedding_service.compute_user_profile_embedding(
            user_data={
                "id": user.id,
                "age": user.age,
                "gender": user.gender,
                "location": user.location,
                "preferences": user.preferences or {}
            },
            purchase_history=[{
                "product_name": p.product.name,
                "category_name": p.product.category.name if p.product.category else None,
                "brand": p.product.brand
            } for p in purchase_history],
            interaction_history=[{
                "product_name": getattr(i, 'product_name', None),
                "interaction_type": i.interaction_type
            } for i in interaction_history]
        )

        await faiss.add_user_vector(user_id, user_embedding)

    except Exception as e:
        logger.error(f"Error updating user embedding for user {user_id}: {e}")