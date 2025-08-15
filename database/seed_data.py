import asyncio
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any

# Lazy imports to avoid circular dependencies
# from connectors.postgres_connector import PostgresConnector
# from connectors.elasticsearch_connector import ElasticsearchConnector
# from connectors.faiss_connector import FaissConnector
# from services.embedding_service import EmbeddingService

from utils.logger import logger
from utils.helpers import generate_order_id


async def seed_database():
    """Seed database with sample data"""
    try:
        # Import connectors here to avoid circular imports
        from connectors.postgres_connector import PostgresConnector
        from connectors.elasticsearch_connector import ElasticsearchConnector
        from connectors.faiss_connector import FaissConnector
        from services.embedding_service import EmbeddingService

        postgres = PostgresConnector()
        elasticsearch = ElasticsearchConnector()
        faiss = FaissConnector()
        embedding_service = EmbeddingService()

        logger.info("Starting database seeding...")

        # Create sample categories
        categories = await create_sample_categories(postgres)
        logger.info(f"Created {len(categories)} categories")

        # Create sample users
        users = await create_sample_users(postgres, embedding_service, faiss)
        logger.info(f"Created {len(users)} users")

        # Create sample products
        products = await create_sample_products(postgres, elasticsearch, faiss,
                                                embedding_service, categories)
        logger.info(f"Created {len(products)} products")

        # Create sample purchases
        purchases = await create_sample_purchases(postgres, users, products)
        logger.info(f"Created {len(purchases)} purchases")

        # Create sample ratings
        ratings = await create_sample_ratings(postgres, users, products)
        logger.info(f"Created {len(ratings)} ratings")

        # Create sample interactions
        interactions = await create_sample_interactions(postgres, users,
                                                        products)
        logger.info(f"Created {len(interactions)} interactions")

        # Save FAISS indices
        await faiss.save_indices()

        logger.info("Database seeding completed successfully!")

    except Exception as e:
        logger.error(f"Error seeding database: {e}")
        raise


async def create_sample_categories(postgres) -> List[Dict[str, Any]]:
    """Create sample product categories"""
    categories_data = [
        {"name": "Electronics",
         "description": "Electronic devices and accessories"},
        {"name": "Clothing", "description": "Apparel and fashion items"},
        {"name": "Home & Garden",
         "description": "Home improvement and garden supplies"},
        {"name": "Books", "description": "Books and educational materials"},
        {"name": "Sports & Outdoors",
         "description": "Sports equipment and outdoor gear"},
        {"name": "Health & Beauty",
         "description": "Health and beauty products"},
        {"name": "Toys & Games", "description": "Toys and gaming products"},
        {"name": "Automotive",
         "description": "Car parts and automotive accessories"},
        {"name": "Food & Beverages",
         "description": "Food items and beverages"},
        {"name": "Art & Crafts",
         "description": "Art supplies and craft materials"}
    ]

    categories = []
    for cat_data in categories_data:
        category = await postgres.create_category(cat_data)
        if category:
            categories.append(category)

    # Create subcategories
    subcategories_data = [
        {"name": "Smartphones", "description": "Mobile phones and accessories",
         "parent_name": "Electronics"},
        {"name": "Laptops", "description": "Laptop computers",
         "parent_name": "Electronics"},
        {"name": "T-Shirts", "description": "Casual t-shirts",
         "parent_name": "Clothing"},
        {"name": "Jeans", "description": "Denim jeans",
         "parent_name": "Clothing"},
        {"name": "Kitchen", "description": "Kitchen appliances and tools",
         "parent_name": "Home & Garden"},
        {"name": "Fiction", "description": "Fiction books",
         "parent_name": "Books"},
        {"name": "Running", "description": "Running gear and accessories",
         "parent_name": "Sports & Outdoors"},
        {"name": "Skincare", "description": "Skin care products",
         "parent_name": "Health & Beauty"}
    ]

    for subcat_data in subcategories_data:
        parent_cat = next(
            (c for c in categories if c.name == subcat_data["parent_name"]),
            None)
        if parent_cat:
            subcat_data["parent_id"] = parent_cat.id
            del subcat_data["parent_name"]
            subcategory = await postgres.create_category(subcat_data)
            if subcategory:
                categories.append(subcategory)

    return categories


async def create_sample_users(postgres, embedding_service, faiss) -> List[
    Dict[str, Any]]:
    """Create sample users with preferences"""
    users_data = [
        {
            "email": "john.doe@example.com",
            "username": "johndoe",
            "first_name": "John",
            "last_name": "Doe",
            "age": 28,
            "gender": "male",
            "location": "New York, NY",
            "preferences": {
                "preferred_categories": ["Electronics", "Books"],
                "preferred_brands": ["Apple", "Samsung"],
                "price_range": "mid-range",
                "style_preferences": ["modern", "minimalist"]
            }
        },
        {
            "email": "jane.smith@example.com",
            "username": "janesmith",
            "first_name": "Jane",
            "last_name": "Smith",
            "age": 34,
            "gender": "female",
            "location": "Los Angeles, CA",
            "preferences": {
                "preferred_categories": ["Clothing", "Health & Beauty"],
                "preferred_brands": ["Nike", "Adidas"],
                "price_range": "premium",
                "style_preferences": ["sporty", "casual"]
            }
        },
        {
            "email": "mike.johnson@example.com",
            "username": "mikej",
            "first_name": "Mike",
            "last_name": "Johnson",
            "age": 42,
            "gender": "male",
            "location": "Chicago, IL",
            "preferences": {
                "preferred_categories": ["Home & Garden", "Automotive"],
                "preferred_brands": ["DeWalt", "Bosch"],
                "price_range": "mid-range",
                "style_preferences": ["practical", "durable"]
            }
        },
        {
            "email": "sarah.wilson@example.com",
            "username": "sarahw",
            "first_name": "Sarah",
            "last_name": "Wilson",
            "age": 26,
            "gender": "female",
            "location": "Austin, TX",
            "preferences": {
                "preferred_categories": ["Books", "Art & Crafts"],
                "preferred_brands": ["Moleskine", "Faber-Castell"],
                "price_range": "budget",
                "style_preferences": ["vintage", "artistic"]
            }
        },
        {
            "email": "david.brown@example.com",
            "username": "davidb",
            "first_name": "David",
            "last_name": "Brown",
            "age": 31,
            "gender": "male",
            "location": "Seattle, WA",
            "preferences": {
                "preferred_categories": ["Sports & Outdoors", "Electronics"],
                "preferred_brands": ["Patagonia", "REI"],
                "price_range": "premium",
                "style_preferences": ["outdoor", "rugged"]
            }
        }
    ]

    users = []
    for user_data in users_data:
        user = await postgres.create_user(user_data)
        if user:
            # Generate user embedding
            user_embedding = await embedding_service.encode_user_preferences({
                "id": user.id,
                "age": user.age,
                "gender": user.gender,
                "location": user.location,
                "preferences": user.preferences or {}
            })

            await faiss.add_user_vector(user.id, user_embedding)
            users.append(user)

    return users


async def create_sample_products(
        postgres,
        elasticsearch,
        faiss,
        embedding_service,
        categories: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """Create sample products"""

    # Sample product data
    products_data = [
        # Electronics
        {
            "name": "iPhone 14 Pro",
            "description": "Latest Apple smartphone with advanced camera system and A16 Bionic chip",
            "price": 999.99,
            "category_name": "Smartphones",
            "brand": "Apple",
            "sku": "IPHONE14PRO",
            "stock_quantity": 50,
            "attributes": {"color": "Space Black", "storage": "128GB",
                           "warranty": "1 year"},
            "tags": ["smartphone", "apple", "camera", "5g"]
        },
        {
            "name": "Samsung Galaxy S23",
            "description": "Premium Android smartphone with exceptional camera and performance",
            "price": 799.99,
            "category_name": "Smartphones",
            "brand": "Samsung",
            "sku": "GALAXYS23",
            "stock_quantity": 30,
            "attributes": {"color": "Phantom Black", "storage": "256GB",
                           "warranty": "1 year"},
            "tags": ["smartphone", "samsung", "android", "camera"]
        },
        {
            "name": "MacBook Pro 16\"",
            "description": "Professional laptop with M2 Pro chip for demanding workloads",
            "price": 2499.99,
            "category_name": "Laptops",
            "brand": "Apple",
            "sku": "MBP16M2",
            "stock_quantity": 15,
            "attributes": {"processor": "M2 Pro", "ram": "16GB",
                           "storage": "512GB SSD"},
            "tags": ["laptop", "apple", "professional", "m2"]
        },

        # Clothing
        {
            "name": "Nike Air Max 270",
            "description": "Comfortable running shoes with Max Air cushioning",
            "price": 129.99,
            "category_name": "Clothing",
            "brand": "Nike",
            "sku": "AIRMAX270",
            "stock_quantity": 75,
            "attributes": {"size": "US 10", "color": "White/Black",
                           "material": "Mesh"},
            "tags": ["shoes", "running", "nike", "comfort"]
        },
        {
            "name": "Levi's 501 Original Jeans",
            "description": "Classic straight-leg jeans with authentic fit and feel",
            "price": 69.99,
            "category_name": "Jeans",
            "brand": "Levi's",
            "sku": "LEVIS501",
            "stock_quantity": 100,
            "attributes": {"size": "32x32", "color": "Dark Blue",
                           "fit": "Straight"},
            "tags": ["jeans", "denim", "classic", "levis"]
        },

        # Home & Garden
        {
            "name": "KitchenAid Stand Mixer",
            "description": "Professional-grade stand mixer for all your baking needs",
            "price": 379.99,
            "category_name": "Kitchen",
            "brand": "KitchenAid",
            "sku": "KMIXER5QT",
            "stock_quantity": 25,
            "attributes": {"capacity": "5 quart", "color": "Empire Red",
                           "warranty": "1 year"},
            "tags": ["kitchen", "mixer", "baking", "professional"]
        },

        # Books
        {
            "name": "The Great Gatsby",
            "description": "Classic American novel by F. Scott Fitzgerald",
            "price": 12.99,
            "category_name": "Fiction",
            "brand": "Scribner",
            "sku": "GATSBY001",
            "stock_quantity": 200,
            "attributes": {"pages": 180, "format": "Paperback",
                           "language": "English"},
            "tags": ["book", "fiction", "classic", "american literature"]
        },
        {
            "name": "Python Programming Guide",
            "description": "Comprehensive guide to Python programming for beginners",
            "price": 29.99,
            "category_name": "Books",
            "brand": "Tech Books",
            "sku": "PYTHON101",
            "stock_quantity": 150,
            "attributes": {"pages": 450, "format": "Paperback",
                           "level": "Beginner"},
            "tags": ["book", "programming", "python", "technology"]
        },

        # Sports & Outdoors
        {
            "name": "Patagonia Down Jacket",
            "description": "Lightweight, packable down jacket for outdoor adventures",
            "price": 229.99,
            "category_name": "Sports & Outdoors",
            "brand": "Patagonia",
            "sku": "PATADOWN",
            "stock_quantity": 40,
            "attributes": {"size": "Medium", "color": "Navy Blue",
                           "fill": "700-fill down"},
            "tags": ["jacket", "outdoor", "down", "lightweight"]
        },

        # Health & Beauty
        {
            "name": "CeraVe Moisturizing Cream",
            "description": "Daily face and body moisturizer with essential ceramides",
            "price": 16.99,
            "category_name": "Skincare",
            "brand": "CeraVe",
            "sku": "CERAVE453G",
            "stock_quantity": 80,
            "attributes": {"size": "453g", "type": "Face & Body",
                           "skin_type": "All skin types"},
            "tags": ["skincare", "moisturizer", "ceramides", "daily"]
        }
    ]

    # Create category mapping
    category_map = {cat.name: cat.id for cat in categories}

    products = []
    for product_data in products_data:
        # Find category ID
        category_name = product_data.pop("category_name")
        category_id = category_map.get(category_name)

        if not category_id:
            # Try to find parent category
            for cat in categories:
                if cat.name == category_name.split()[0]:  # First word
                    category_id = cat.id
                    break

        if category_id:
            product_data["category_id"] = category_id

            # Create product in database
            product = await postgres.create_product(product_data)

            if product:
                # Index in Elasticsearch
                await elasticsearch.index_product({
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

                # Generate and store embedding
                product_embedding = await embedding_service.encode_product({
                    "id": product.id,
                    "name": product.name,
                    "description": product.description,
                    "brand": product.brand,
                    "category_name": product.category.name if product.category else None,
                    "attributes": product.attributes,
                    "tags": product.tags
                })

                await faiss.add_product_vector(product.id, product_embedding)
                products.append(product)

    return products


async def create_sample_purchases(postgres, users: List, products: List) -> \
List[Dict[str, Any]]:
    """Create sample purchase history"""
    purchases = []

    for user in users:
        # Create 3-8 purchases per user
        num_purchases = random.randint(3, 8)
        user_products = random.sample(products,
                                      min(num_purchases, len(products)))

        for product in user_products:
            purchase_data = {
                "user_id": user.id,
                "product_id": product.id,
                "quantity": random.randint(1, 3),
                "price_paid": product.price * random.uniform(0.8, 1.0),
                # Some discount
                "order_id": generate_order_id(),
                "purchase_date": datetime.now() - timedelta(
                    days=random.randint(1, 365))
            }

            purchase = await postgres.add_purchase(purchase_data)
            if purchase:
                purchases.append(purchase)

    return purchases


async def create_sample_ratings(postgres, users: List, products: List) -> List[
    Dict[str, Any]]:
    """Create sample product ratings"""
    ratings = []

    # Create ratings for random user-product combinations
    for _ in range(50):  # Create 50 random ratings
        user = random.choice(users)
        product = random.choice(products)

        # Check if this user already rated this product
        existing_ratings = await postgres.get_product_ratings(product.id)
        if any(r.user_id == user.id for r in existing_ratings):
            continue

        rating_data = {
            "user_id": user.id,
            "product_id": product.id,
            "rating": round(random.uniform(3.0, 5.0), 1),
            # Mostly positive ratings
            "review": random.choice([
                "Great product, highly recommended!",
                "Good quality and fast delivery.",
                "Excellent value for money.",
                "Very satisfied with this purchase.",
                "Works as expected, good quality.",
                None  # Some ratings without reviews
            ])
        }

        rating = await postgres.add_rating(rating_data)
        if rating:
            ratings.append(rating)

    return ratings


async def create_sample_interactions(postgres, users: List, products: List) -> \
List[Dict[str, Any]]:
    """Create sample user interactions"""
    interactions = []
    interaction_types = ["view", "click", "cart_add", "wishlist_add"]

    # Create more interactions than purchases (realistic behavior)
    for user in users:
        num_interactions = random.randint(20, 50)

        for _ in range(num_interactions):
            interaction_data = {
                "user_id": user.id,
                "product_id": random.choice(products).id,
                "interaction_type": random.choice(interaction_types),
                "session_id": f"session_{random.randint(1000, 9999)}",
                "timestamp": datetime.now() - timedelta(
                    days=random.randint(0, 30),
                    hours=random.randint(0, 23),
                    minutes=random.randint(0, 59)
                ),
                "metadata": {
                    "page": random.choice(
                        ["product_page", "search_results", "category_page"]),
                    "source": random.choice(
                        ["organic", "search", "recommendation"])
                }
            }

            interaction = await postgres.log_user_interaction(interaction_data)
            if interaction:
                interactions.append(interaction)

    return interactions


if __name__ == "__main__":
    asyncio.run(seed_database())