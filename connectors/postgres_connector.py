import json
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import text, and_, or_
from database.models import User, Product, Category, Purchase, Rating, \
    UserInteraction
from config.database import SessionLocal
from utils.logger import logger


class PostgresConnector:
    def __init__(self):
        self.session: Optional[Session] = None

    def get_session(self) -> Session:
        """Get database session"""
        if not self.session:
            self.session = SessionLocal()
        return self.session

    def close_session(self):
        """Close database session"""
        if self.session:
            self.session.close()
            self.session = None

    async def get_product(self, product_id: int) -> Optional[Product]:
        """Get product by ID"""
        try:
            session = self.get_session()
            return session.query(Product).filter(
                Product.id == product_id).first()
        except Exception as e:
            logger.error(f"Error getting product {product_id}: {e}")
            return None
    # User Operations
    async def create_user(self, user_data: dict) -> Optional[User]:
        """Create new user"""
        try:
            session = self.get_session()
            user = User(**user_data)
            session.add(user)
            session.commit()
            session.refresh(user)
            return user
        except Exception as e:
            logger.error(f"Error creating user: {e}", exc_info=True)
            self.session.rollback()
            return None

    async def get_user(self, user_id: int) -> Optional[User]:
        """Get user by ID"""
        try:
            session = self.get_session()
            return session.query(User).filter(User.id == user_id).first()
        except Exception as e:
            logger.error(f"Error getting user {user_id}: {e}")
            return None

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        try:
            session = self.get_session()
            return session.query(User).filter(User.email == email).first()
        except Exception as e:
            logger.error(f"Error getting user by email {email}: {e}")
            return None

    async def get_users(self, skip: int = 0, limit: int = 100,
                        active_only: bool = True) -> List[User]:
        """Get users with pagination"""
        try:
            session = self.get_session()
            query = session.query(User)
            if active_only:
                query = query.filter(User.is_active == True)
            return query.offset(skip).limit(limit).all()
        except Exception as e:
            logger.error(f"Error getting users: {e}")
            return []

    async def count_users(self, active_only: bool = True) -> int:
        """Count total users"""
        try:
            session = self.get_session()
            query = session.query(User)
            if active_only:
                query = query.filter(User.is_active == True)
            return query.count()
        except Exception as e:
            logger.error(f"Error counting users: {e}")
            return 0

    async def update_user(self, user_id: int, update_data: Dict[str, Any]) -> \
    Optional[User]:
        """Update a user"""
        try:
            session = self.get_session()
            user = session.query(User).filter(User.id == user_id).first()
            if user:
                for key, value in update_data.items():
                    setattr(user, key, value)
                session.commit()
                session.refresh(user)
                return user
            return None
        except Exception as e:
            logger.error(f"Error updating user {user_id}: {e}")
            session.rollback()
            return None

    async def soft_delete_user(self, user_id: int) -> bool:
        """Soft delete a user (set is_active to False)"""
        try:
            session = self.get_session()
            user = session.query(User).filter(User.id == user_id).first()
            if user:
                user.is_active = False
                session.commit()
                return True
            return False
        except Exception as e:
            logger.error(f"Error soft deleting user {user_id}: {e}")
            session.rollback()
            return False

    async def update_user_preferences(self, user_id: int,
                                      preferences: Dict[str, Any]) -> bool:
        """Update user preferences"""
        try:
            session = self.get_session()
            user = session.query(User).filter(User.id == user_id).first()
            if user:
                user.preferences = preferences
                session.commit()
                return True
            return False
        except Exception as e:
            logger.error(
                f"Error updating user preferences for user {user_id}: {e}")
            session.rollback()
            return False
        """Create new user"""
        try:
            session = self.get_session()
            user = User(**user_data)
            session.add(user)
            session.commit()
            session.refresh(user)
            return user
        except Exception as e:
            logger.error(f"Error creating user: {e}")
            session.rollback()
            return None

    # Category Operations
    async def create_category(self, category_data: Dict[str, Any]) -> Optional[
        Category]:
        """Create new category"""
        try:
            session = self.get_session()
            category = Category(**category_data)
            session.add(category)
            session.commit()
            session.refresh(category)
            return category
        except Exception as e:
            logger.error(f"Error creating category: {e}")
            session.rollback()
            return None

    async def get_category(self, category_id: int) -> Optional[Category]:
        """Get category by ID"""
        try:
            session = self.get_session()
            return session.query(Category).filter(
                Category.id == category_id).first()
        except Exception as e:
            logger.error(f"Error getting category {category_id}: {e}")
            return None

    async def create_product(self, product_data: Dict[str, Any]) -> Optional[
        Product]:
        """Create new product"""
        try:
            session = self.get_session()
            product = Product(**product_data)
            session.add(product)
            session.commit()
            session.refresh(product)
            return product
        except Exception as e:
            logger.error(f"Error creating product: {e}")
            session.rollback()
            return None

    async def update_product(self, product_id: int,
                             update_data: Dict[str, Any]) -> Optional[Product]:
        """Update a product"""
        try:
            session = self.get_session()
            product = session.query(Product).filter(
                Product.id == product_id).first()
            if product:
                for key, value in update_data.items():
                    setattr(product, key, value)
                session.commit()
                session.refresh(product)
                return product
            return None
        except Exception as e:
            logger.error(f"Error updating product {product_id}: {e}")
            session.rollback()
            return None

    async def soft_delete_product(self, product_id: int) -> bool:
        """Soft delete a product (set is_active to False)"""
        try:
            session = self.get_session()
            product = session.query(Product).filter(
                Product.id == product_id).first()
            if product:
                product.is_active = False
                session.commit()
                return True
            return False
        except Exception as e:
            logger.error(f"Error soft deleting product {product_id}: {e}")
            session.rollback()
            return False

    async def get_all_products(self, active_only: bool = True) -> List[
        Product]:
        """Get all products"""
        try:
            session = self.get_session()
            query = session.query(Product)
            if active_only:
                query = query.filter(Product.is_active == True)
            return query.all()
        except Exception as e:
            logger.error(f"Error getting all products: {e}")
            return []
        """Get product by ID"""
        try:
            session = self.get_session()
            return session.query(Product).filter(
                Product.id == product_id).first()
        except Exception as e:
            logger.error(f"Error getting product {product_id}: {e}")
            return None

    async def get_products_by_category(self, category_id: int,
                                       limit: int = 50) -> List[Product]:
        """Get products by category"""
        try:
            session = self.get_session()
            return session.query(Product).filter(
                and_(Product.category_id == category_id,
                     Product.is_active == True)
            ).limit(limit).all()
        except Exception as e:
            logger.error(
                f"Error getting products by category {category_id}: {e}")
            return []

    async def search_products(self, query: str, limit: int = 20) -> List[
        Product]:
        """Search products by name or description"""
        try:
            session = self.get_session()
            return session.query(Product).filter(
                and_(
                    or_(
                        Product.name.ilike(f"%{query}%"),
                        Product.description.ilike(f"%{query}%")
                    ),
                    Product.is_active == True
                )
            ).limit(limit).all()
        except Exception as e:
            logger.error(f"Error searching products with query '{query}': {e}")
            return []

    # Purchase History Operations
    async def get_user_purchase_history(self, user_id: int,
                                        limit: int = 100) -> List[Purchase]:
        """Get user's purchase history"""
        try:
            session = self.get_session()
            return session.query(Purchase).filter(
                Purchase.user_id == user_id
            ).order_by(Purchase.purchase_date.desc()).limit(limit).all()
        except Exception as e:
            logger.error(
                f"Error getting purchase history for user {user_id}: {e}")
            return []

    async def add_purchase(self, purchase_data: Dict[str, Any]) -> Optional[
        Purchase]:
        """Add new purchase"""
        try:
            session = self.get_session()
            purchase = Purchase(**purchase_data)
            session.add(purchase)
            session.commit()
            session.refresh(purchase)
            return purchase
        except Exception as e:
            logger.error(f"Error adding purchase: {e}")
            session.rollback()
            return None

    # Rating Operations
    async def get_product_ratings(self, product_id: int) -> List[Rating]:
        """Get all ratings for a product"""
        try:
            session = self.get_session()
            return session.query(Rating).filter(
                Rating.product_id == product_id).all()
        except Exception as e:
            logger.error(
                f"Error getting ratings for product {product_id}: {e}")
            return []

    async def add_rating(self, rating_data: Dict[str, Any]) -> Optional[
        Rating]:
        """Add product rating"""
        try:
            session = self.get_session()
            rating = Rating(**rating_data)
            session.add(rating)
            session.commit()
            session.refresh(rating)

            # Update product average rating
            await self._update_product_rating(
                product_id=rating_data['product_id'])

            return rating
        except Exception as e:
            logger.error(f"Error adding rating: {e}")
            session.rollback()
            return None

    async def _update_product_rating(self, product_id: int):
        """Update product's average rating"""
        try:
            session = self.get_session()
            ratings = session.query(Rating).filter(
                Rating.product_id == product_id).all()

            if ratings:
                avg_rating = sum(r.rating for r in ratings) / len(ratings)
                product = session.query(Product).filter(
                    Product.id == product_id).first()
                if product:
                    product.average_rating = round(avg_rating, 2)
                    product.total_ratings = len(ratings)
                    session.commit()
        except Exception as e:
            logger.error(
                f"Error updating product rating for product {product_id}: {e}")

    # User Interaction Operations
    async def log_user_interaction(self, interaction_data: Dict[str, Any]) -> \
    Optional[UserInteraction]:
        """Log user interaction"""
        try:
            session = self.get_session()
            interaction = UserInteraction(**interaction_data)
            session.add(interaction)
            session.commit()
            session.refresh(interaction)
            return interaction
        except Exception as e:
            logger.error(f"Error logging user interaction: {e}")
            session.rollback()
            return None

    async def get_user_interactions(self, user_id: int, limit: int = 100) -> \
    List[UserInteraction]:
        """Get user's recent interactions"""
        try:
            session = self.get_session()
            return session.query(UserInteraction).filter(
                UserInteraction.user_id == user_id
            ).order_by(UserInteraction.timestamp.desc()).limit(limit).all()
        except Exception as e:
            logger.error(
                f"Error getting user interactions for user {user_id}: {e}")
            return []

    # Analytics and Recommendations Data
    async def get_popular_products(self, limit: int = 20) -> List[
        Dict[str, Any]]:
        """Get popular products based on purchase count"""
        try:
            session = self.get_session()
            result = session.execute(text("""
                SELECT p.id, p.name, p.price, p.average_rating, COUNT(pu.id) as purchase_count
                FROM products p
                LEFT JOIN purchases pu ON p.id = pu.product_id
                WHERE p.is_active = true
                GROUP BY p.id, p.name, p.price, p.average_rating
                ORDER BY purchase_count DESC, p.average_rating DESC
                LIMIT :limit
            """), {"limit": limit})

            return [dict(row._mapping) for row in result]
        except Exception as e:
            logger.error(f"Error getting popular products: {e}")
            return []

    async def get_users_who_bought_similar(self, product_id: int,
                                           limit: int = 10) -> List[int]:
        """Get users who bought similar products"""
        try:
            session = self.get_session()
            result = session.execute(text("""
                SELECT DISTINCT u.id
                FROM users u
                JOIN purchases p1 ON u.id = p1.user_id
                JOIN purchases p2 ON p1.user_id = p2.user_id
                WHERE p2.product_id = :product_id AND p1.product_id != :product_id
                LIMIT :limit
            """), {"product_id": product_id, "limit": limit})

            return [row[0] for row in result]
        except Exception as e:
            logger.error(
                f"Error getting users who bought similar products: {e}")
            return []