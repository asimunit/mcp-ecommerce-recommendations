import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from collections import defaultdict, Counter
import asyncio
from datetime import datetime, timedelta


from connectors.elasticsearch_connector import ElasticsearchConnector
from connectors.faiss_connector import FaissConnector
from services.embedding_service import EmbeddingService
from utils.logger import logger


class RecommendationService:

    def __init__(self):
        from connectors.postgres_connector import PostgresConnector
        self.postgres = PostgresConnector()
        self.elasticsearch = ElasticsearchConnector()
        self.faiss = FaissConnector()
        self.embedding_service = EmbeddingService()

    async def get_personalized_recommendations(
            self,
            user_id: int,
            num_recommendations: int = 10,
            exclude_purchased: bool = True
    ) -> List[Dict[str, Any]]:
        """Get personalized product recommendations for a user"""
        try:
            # Get user data and history
            user = await self.postgres.get_user(user_id)
            if not user:
                logger.warning(f"User {user_id} not found")
                return await self.get_popular_recommendations(
                    num_recommendations)

            purchase_history = await self.postgres.get_user_purchase_history(
                user_id)
            interaction_history = await self.postgres.get_user_interactions(
                user_id)

            # Generate user profile embedding
            user_embedding = await self.embedding_service.compute_user_profile_embedding(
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
                    "product_name": i.product.name if hasattr(i,
                                                              'product') else None,
                    "interaction_type": i.interaction_type
                } for i in interaction_history]
            )

            # Get similar products using FAISS
            similar_products = await self.faiss.search_similar_products(
                user_embedding,
                k=num_recommendations * 3  # Get more to filter and rank
            )

            # Get products purchased by user to exclude
            purchased_product_ids = set()
            if exclude_purchased:
                purchased_product_ids = {p.product_id for p in
                                         purchase_history}

            # Filter and enhance recommendations
            recommendations = []
            for product_id, similarity_score in similar_products:
                if product_id in purchased_product_ids:
                    continue

                product = await self.postgres.get_product(product_id)
                if not product or not product.is_active:
                    continue

                # Calculate comprehensive score
                final_score = await self._calculate_recommendation_score(
                    user, product, similarity_score, purchase_history,
                    interaction_history
                )

                recommendations.append({
                    "product_id": product.id,
                    "name": product.name,
                    "description": product.description,
                    "price": product.price,
                    "brand": product.brand,
                    "category": product.category.name if product.category else None,
                    "average_rating": product.average_rating,
                    "total_ratings": product.total_ratings,
                    "similarity_score": similarity_score,
                    "recommendation_score": final_score,
                    "image_urls": product.image_urls,
                    "reason": await self._generate_recommendation_reason(user,
                                                                         product,
                                                                         similarity_score)
                })

            # Sort by recommendation score and return top results
            recommendations.sort(key=lambda x: x["recommendation_score"],
                                 reverse=True)
            return recommendations[:num_recommendations]

        except Exception as e:
            logger.error(
                f"Error getting personalized recommendations for user {user_id}: {e}")
            return await self.get_popular_recommendations(num_recommendations)

    async def get_similar_product_recommendations(
            self,
            product_id: int,
            num_recommendations: int = 10
    ) -> List[Dict[str, Any]]:
        """Get products similar to a given product"""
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
                k=num_recommendations + 1,
                # +1 to account for the product itself
                exclude_ids=[product_id]
            )

            recommendations = []
            for similar_product_id, similarity_score in similar_products:
                product = await self.postgres.get_product(similar_product_id)
                if not product or not product.is_active:
                    continue

                recommendations.append({
                    "product_id": product.id,
                    "name": product.name,
                    "description": product.description,
                    "price": product.price,
                    "brand": product.brand,
                    "category": product.category.name if product.category else None,
                    "average_rating": product.average_rating,
                    "total_ratings": product.total_ratings,
                    "similarity_score": similarity_score,
                    "image_urls": product.image_urls,
                    "reason": f"Similar to {target_product.name}"
                })

            return recommendations[:num_recommendations]

        except Exception as e:
            logger.error(
                f"Error getting similar product recommendations for product {product_id}: {e}")
            return []

    async def get_collaborative_recommendations(
            self,
            user_id: int,
            num_recommendations: int = 10
    ) -> List[Dict[str, Any]]:
        """Get recommendations based on collaborative filtering"""
        try:
            # Get users with similar purchase patterns
            user_purchase_history = await self.postgres.get_user_purchase_history(
                user_id)
            purchased_product_ids = [p.product_id for p in
                                     user_purchase_history]

            if not purchased_product_ids:
                return await self.get_popular_recommendations(
                    num_recommendations)

            # Find users who bought similar products
            similar_users = []
            for product_id in purchased_product_ids[
                              -10:]:  # Use recent purchases
                users_who_bought = await self.postgres.get_users_who_bought_similar(
                    product_id)
                similar_users.extend(users_who_bought)

            # Count user similarities
            user_similarity_count = Counter(similar_users)
            top_similar_users = [uid for uid, _ in
                                 user_similarity_count.most_common(20)]

            # Get products bought by similar users
            recommended_products = Counter()
            for similar_user_id in top_similar_users:
                if similar_user_id == user_id:
                    continue

                similar_user_purchases = await self.postgres.get_user_purchase_history(
                    similar_user_id, limit=20)
                for purchase in similar_user_purchases:
                    if purchase.product_id not in purchased_product_ids:
                        recommended_products[purchase.product_id] += 1

            # Convert to recommendations
            recommendations = []
            for product_id, purchase_count in recommended_products.most_common(
                    num_recommendations):
                product = await self.postgres.get_product(product_id)
                if not product or not product.is_active:
                    continue

                recommendations.append({
                    "product_id": product.id,
                    "name": product.name,
                    "description": product.description,
                    "price": product.price,
                    "brand": product.brand,
                    "category": product.category.name if product.category else None,
                    "average_rating": product.average_rating,
                    "total_ratings": product.total_ratings,
                    "collaborative_score": purchase_count,
                    "image_urls": product.image_urls,
                    "reason": f"Users like you also bought this ({purchase_count} similar users)"
                })

            return recommendations

        except Exception as e:
            logger.error(
                f"Error getting collaborative recommendations for user {user_id}: {e}")
            return []

    async def get_trending_recommendations(self,
                                           num_recommendations: int = 10) -> \
    List[Dict[str, Any]]:
        """Get trending products based on recent activity"""
        try:
            # Get products with recent high activity (last 7 days)
            popular_products = await self.postgres.get_popular_products(
                limit=num_recommendations * 2)

            recommendations = []
            for product_data in popular_products:
                product = await self.postgres.get_product(product_data['id'])
                if not product or not product.is_active:
                    continue

                recommendations.append({
                    "product_id": product.id,
                    "name": product.name,
                    "description": product.description,
                    "price": product.price,
                    "brand": product.brand,
                    "category": product.category.name if product.category else None,
                    "average_rating": product.average_rating,
                    "total_ratings": product.total_ratings,
                    "purchase_count": product_data.get('purchase_count', 0),
                    "image_urls": product.image_urls,
                    "reason": "Trending now"
                })

            return recommendations[:num_recommendations]

        except Exception as e:
            logger.error(f"Error getting trending recommendations: {e}")
            return []

    async def get_popular_recommendations(self,
                                          num_recommendations: int = 10) -> \
    List[Dict[str, Any]]:
        """Get popular products as fallback recommendations"""
        try:
            popular_products = await self.postgres.get_popular_products(
                limit=num_recommendations)

            recommendations = []
            for product_data in popular_products:
                product = await self.postgres.get_product(product_data['id'])
                if not product or not product.is_active:
                    continue

                recommendations.append({
                    "product_id": product.id,
                    "name": product.name,
                    "description": product.description,
                    "price": product.price,
                    "brand": product.brand,
                    "category": product.category.name if product.category else None,
                    "average_rating": product.average_rating,
                    "total_ratings": product.total_ratings,
                    "image_urls": product.image_urls,
                    "reason": "Popular choice"
                })

            return recommendations

        except Exception as e:
            logger.error(f"Error getting popular recommendations: {e}")
            return []

    async def get_hybrid_recommendations(
            self,
            user_id: int,
            num_recommendations: int = 10
    ) -> List[Dict[str, Any]]:
        """Get hybrid recommendations combining multiple approaches"""
        try:
            # Get recommendations from different methods
            personalized_recs = await self.get_personalized_recommendations(
                user_id, num_recommendations // 2)
            collaborative_recs = await self.get_collaborative_recommendations(
                user_id, num_recommendations // 3)
            trending_recs = await self.get_trending_recommendations(
                num_recommendations // 6)

            # Combine and deduplicate
            all_recommendations = {}

            # Add personalized (highest weight)
            for rec in personalized_recs:
                rec['hybrid_score'] = rec.get('recommendation_score',
                                              0.5) * 0.5
                all_recommendations[rec['product_id']] = rec

            # Add collaborative (medium weight)
            for rec in collaborative_recs:
                if rec['product_id'] in all_recommendations:
                    all_recommendations[rec['product_id']][
                        'hybrid_score'] += rec.get('collaborative_score',
                                                   1) * 0.03
                    all_recommendations[rec['product_id']][
                        'reason'] += f" + {rec['reason']}"
                else:
                    rec['hybrid_score'] = rec.get('collaborative_score',
                                                  1) * 0.03
                    all_recommendations[rec['product_id']] = rec

            # Add trending (lower weight)
            for rec in trending_recs:
                if rec['product_id'] in all_recommendations:
                    all_recommendations[rec['product_id']][
                        'hybrid_score'] += 0.1
                else:
                    rec['hybrid_score'] = 0.1
                    all_recommendations[rec['product_id']] = rec

            # Sort by hybrid score and return
            final_recommendations = list(all_recommendations.values())
            final_recommendations.sort(key=lambda x: x.get('hybrid_score', 0),
                                       reverse=True)

            return final_recommendations[:num_recommendations]

        except Exception as e:
            logger.error(
                f"Error getting hybrid recommendations for user {user_id}: {e}")
            return await self.get_popular_recommendations(num_recommendations)

    async def _calculate_recommendation_score(
            self,
            user,
            product,
            similarity_score: float,
            purchase_history: List,
            interaction_history: List
    ) -> float:
        """Calculate comprehensive recommendation score"""
        try:
            score = similarity_score * 0.4  # Base similarity score

            # Rating boost
            if product.average_rating > 0:
                rating_boost = (
                                           product.average_rating - 3.0) / 2.0 * 0.2  # Scale rating to 0.2 boost max
                score += rating_boost

            # Popularity boost (based on number of ratings)
            if product.total_ratings > 0:
                popularity_boost = min(product.total_ratings / 100.0,
                                       1.0) * 0.1
                score += popularity_boost

            # Category preference boost
            if user.preferences and product.category:
                preferred_categories = user.preferences.get(
                    'preferred_categories', [])
                if product.category.name in preferred_categories:
                    score += 0.15

            # Brand preference boost
            if user.preferences and product.brand:
                preferred_brands = user.preferences.get('preferred_brands', [])
                if product.brand in preferred_brands:
                    score += 0.1

            # Price preference alignment
            if user.preferences and product.price:
                price_range = user.preferences.get('price_range')
                if price_range:
                    if self._price_in_range(product.price, price_range):
                        score += 0.05

            return min(score, 1.0)  # Cap at 1.0

        except Exception as e:
            logger.error(f"Error calculating recommendation score: {e}")
            return similarity_score

    def _price_in_range(self, price: float, price_range: str) -> bool:
        """Check if price is in specified range"""
        if price_range == "budget" and price < 50:
            return True
        elif price_range == "mid-range" and 50 <= price < 200:
            return True
        elif price_range == "premium" and price >= 200:
            return True
        return False

    async def _generate_recommendation_reason(self, user, product,
                                              similarity_score: float) -> str:
        """Generate explanation for why this product is recommended"""
        reasons = []

        if similarity_score > 0.8:
            reasons.append("Highly matches your preferences")
        elif similarity_score > 0.6:
            reasons.append("Matches your interests")

        if user.preferences:
            if product.category and product.category.name in user.preferences.get(
                    'preferred_categories', []):
                reasons.append(f"You like {product.category.name}")
            if product.brand and product.brand in user.preferences.get(
                    'preferred_brands', []):
                reasons.append(f"You prefer {product.brand}")

        if product.average_rating >= 4.0:
            reasons.append("Highly rated")

        if not reasons:
            reasons.append("Recommended for you")

        return " • ".join(reasons)