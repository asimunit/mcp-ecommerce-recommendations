#!/usr/bin/env python3
"""
Demo Data Creation Script for E-commerce MCP Server

This script creates comprehensive demo data for testing all features:
- Realistic product catalog across multiple categories
- Diverse user personas with different preferences
- Purchase history and user interactions
- Product ratings and reviews
- Data for all databases (PostgreSQL, Elasticsearch, FAISS)

Usage:
    python create_demo_data.py [--reset] [--quick] [--verbose]

    --reset: Reset database before creating demo data
    --quick: Create smaller dataset for faster testing
    --verbose: Show detailed progress information
"""

import asyncio
import random
import argparse
import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple
import json

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from config import settings
from utils import logger, generate_order_id
from connectors.postgres_connector import PostgresConnector
from connectors.faiss_connector import FaissConnector
from connectors.elasticsearch_connector import ElasticsearchConnector
from services.embedding_service import EmbeddingService
from database.init_db import initialize_database, reset_database


class DemoDataGenerator:
    def __init__(self, quick_mode: bool = False, verbose: bool = False):
        self.quick_mode = quick_mode
        self.verbose = verbose
        self.postgres = PostgresConnector()
        self.elasticsearch = ElasticsearchConnector()
        self.faiss = FaissConnector()
        self.embedding_service = EmbeddingService()

        # Demo data statistics
        self.stats = {
            "categories": 0,
            "products": 0,
            "users": 0,
            "purchases": 0,
            "ratings": 0,
            "interactions": 0
        }

    async def create_all_demo_data(self):
        """Create comprehensive demo data"""
        logger.info("🎬 Starting demo data creation...")

        try:
            # Initialize search indices
            await self.elasticsearch.initialize_indices()

            # Step 1: Create categories
            logger.info("📂 Creating product categories...")
            categories = await self.create_demo_categories()
            self.stats["categories"] = len(categories)

            # Step 2: Create users
            logger.info("👥 Creating user personas...")
            users = await self.create_demo_users()
            self.stats["users"] = len(users)

            # Step 3: Create products
            logger.info("🛍️ Creating product catalog...")
            products = await self.create_demo_products(categories)
            self.stats["products"] = len(products)

            # Step 4: Create purchase history
            logger.info("🛒 Generating purchase history...")
            purchases = await self.create_demo_purchases(users, products)
            self.stats["purchases"] = len(purchases)

            # Step 5: Create user interactions
            logger.info("👆 Simulating user interactions...")
            interactions = await self.create_demo_interactions(users, products)
            self.stats["interactions"] = len(interactions)

            # Step 6: Create ratings and reviews
            logger.info("⭐ Adding product ratings...")
            ratings = await self.create_demo_ratings(users, products,
                                                     purchases)
            self.stats["ratings"] = len(ratings)

            # Step 7: Save FAISS indices
            logger.info("💾 Saving vector indices...")
            await self.faiss.save_indices()

            # Print summary
            self.print_demo_summary()

            logger.info("🎉 Demo data creation completed successfully!")
            return True

        except Exception as e:
            logger.error(f"❌ Error creating demo data: {e}")
            return False

    async def create_demo_categories(self) -> List[Any]:
        """Create realistic product categories"""
        categories_data = [
            # Electronics
            {"name": "Electronics",
             "description": "Electronic devices and accessories"},
            {"name": "Smartphones",
             "description": "Mobile phones and accessories",
             "parent": "Electronics"},
            {"name": "Laptops",
             "description": "Laptop computers and accessories",
             "parent": "Electronics"},
            {"name": "Tablets",
             "description": "Tablet computers and accessories",
             "parent": "Electronics"},
            {"name": "Audio",
             "description": "Headphones, speakers, and audio equipment",
             "parent": "Electronics"},
            {"name": "Gaming",
             "description": "Gaming consoles and accessories",
             "parent": "Electronics"},

            # Clothing & Fashion
            {"name": "Clothing", "description": "Apparel and fashion items"},
            {"name": "Men's Clothing", "description": "Men's apparel",
             "parent": "Clothing"},
            {"name": "Women's Clothing", "description": "Women's apparel",
             "parent": "Clothing"},
            {"name": "Shoes", "description": "Footwear for all occasions",
             "parent": "Clothing"},
            {"name": "Accessories", "description": "Fashion accessories",
             "parent": "Clothing"},

            # Home & Garden
            {"name": "Home & Garden",
             "description": "Home improvement and garden supplies"},
            {"name": "Kitchen", "description": "Kitchen appliances and tools",
             "parent": "Home & Garden"},
            {"name": "Furniture", "description": "Home furniture",
             "parent": "Home & Garden"},
            {"name": "Garden", "description": "Garden tools and supplies",
             "parent": "Home & Garden"},
            {"name": "Decor", "description": "Home decoration items",
             "parent": "Home & Garden"},

            # Books & Media
            {"name": "Books",
             "description": "Books and educational materials"},
            {"name": "Fiction", "description": "Fiction books",
             "parent": "Books"},
            {"name": "Non-Fiction", "description": "Non-fiction books",
             "parent": "Books"},
            {"name": "Educational",
             "description": "Educational books and materials",
             "parent": "Books"},

            # Sports & Outdoors
            {"name": "Sports & Outdoors",
             "description": "Sports equipment and outdoor gear"},
            {"name": "Fitness", "description": "Fitness equipment",
             "parent": "Sports & Outdoors"},
            {"name": "Outdoor Gear", "description": "Camping and hiking gear",
             "parent": "Sports & Outdoors"},
            {"name": "Team Sports", "description": "Equipment for team sports",
             "parent": "Sports & Outdoors"},

            # Health & Beauty
            {"name": "Health & Beauty",
             "description": "Health and beauty products"},
            {"name": "Skincare", "description": "Skin care products",
             "parent": "Health & Beauty"},
            {"name": "Makeup", "description": "Makeup and cosmetics",
             "parent": "Health & Beauty"},
            {"name": "Health Supplements",
             "description": "Vitamins and supplements",
             "parent": "Health & Beauty"},

            # Automotive
            {"name": "Automotive",
             "description": "Car parts and automotive accessories"},
            {"name": "Car Electronics",
             "description": "Car electronics and gadgets",
             "parent": "Automotive"},
            {"name": "Car Care", "description": "Car maintenance products",
             "parent": "Automotive"},
        ]

        categories = []
        category_map = {}

        # Create parent categories first
        for cat_data in categories_data:
            if "parent" not in cat_data:
                category = await self.postgres.create_category({
                    "name": cat_data["name"],
                    "description": cat_data["description"]
                })
                if category:
                    categories.append(category)
                    category_map[cat_data["name"]] = category
                    if self.verbose:
                        logger.info(f"✅ Created category: {cat_data['name']}")

        # Create subcategories
        for cat_data in categories_data:
            if "parent" in cat_data:
                parent_category = category_map.get(cat_data["parent"])
                if parent_category:
                    category = await self.postgres.create_category({
                        "name": cat_data["name"],
                        "description": cat_data["description"],
                        "parent_id": parent_category.id
                    })
                    if category:
                        categories.append(category)
                        category_map[cat_data["name"]] = category
                        if self.verbose:
                            logger.info(
                                f"✅ Created subcategory: {cat_data['name']} under {cat_data['parent']}")

        return categories

    async def create_demo_users(self) -> List[Any]:
        """Create diverse user personas"""
        user_personas = [
            {
                "email": "alex.tech@example.com",
                "username": "alex_tech",
                "first_name": "Alex",
                "last_name": "Johnson",
                "age": 28,
                "gender": "male",
                "location": "San Francisco, CA",
                "preferences": {
                    "preferred_categories": ["Electronics", "Gaming", "Books"],
                    "preferred_brands": ["Apple", "Sony", "Samsung"],
                    "price_range": "premium",
                    "style_preferences": ["modern", "minimalist", "tech-savvy"]
                }
            },
            {
                "email": "sarah.fashion@example.com",
                "username": "sarah_style",
                "first_name": "Sarah",
                "last_name": "Williams",
                "age": 32,
                "gender": "female",
                "location": "New York, NY",
                "preferences": {
                    "preferred_categories": ["Clothing", "Accessories",
                                             "Health & Beauty"],
                    "preferred_brands": ["Nike", "Adidas", "Zara"],
                    "price_range": "mid-range",
                    "style_preferences": ["trendy", "sporty", "elegant"]
                }
            },
            {
                "email": "mike.outdoor@example.com",
                "username": "mike_adventure",
                "first_name": "Mike",
                "last_name": "Davis",
                "age": 35,
                "gender": "male",
                "location": "Denver, CO",
                "preferences": {
                    "preferred_categories": ["Sports & Outdoors", "Automotive",
                                             "Health & Beauty"],
                    "preferred_brands": ["Patagonia", "North Face", "REI"],
                    "price_range": "mid-range",
                    "style_preferences": ["outdoor", "rugged", "practical"]
                }
            },
            {
                "email": "emily.home@example.com",
                "username": "emily_home",
                "first_name": "Emily",
                "last_name": "Chen",
                "age": 29,
                "gender": "female",
                "location": "Austin, TX",
                "preferences": {
                    "preferred_categories": ["Home & Garden", "Kitchen",
                                             "Books"],
                    "preferred_brands": ["KitchenAid", "IKEA",
                                         "Williams Sonoma"],
                    "price_range": "mid-range",
                    "style_preferences": ["cozy", "modern", "functional"]
                }
            },
            {
                "email": "james.budget@example.com",
                "username": "james_saver",
                "first_name": "James",
                "last_name": "Brown",
                "age": 23,
                "gender": "male",
                "location": "Phoenix, AZ",
                "preferences": {
                    "preferred_categories": ["Electronics", "Books",
                                             "Clothing"],
                    "preferred_brands": ["Amazon Basics", "Walmart", "Target"],
                    "price_range": "budget",
                    "style_preferences": ["practical", "value", "basic"]
                }
            },
            {
                "email": "lisa.luxury@example.com",
                "username": "lisa_luxury",
                "first_name": "Lisa",
                "last_name": "Martinez",
                "age": 38,
                "gender": "female",
                "location": "Miami, FL",
                "preferences": {
                    "preferred_categories": ["Clothing", "Health & Beauty",
                                             "Home & Garden"],
                    "preferred_brands": ["Gucci", "Prada", "Chanel"],
                    "price_range": "premium",
                    "style_preferences": ["luxury", "elegant", "sophisticated"]
                }
            },
            {
                "email": "david.fitness@example.com",
                "username": "david_fit",
                "first_name": "David",
                "last_name": "Wilson",
                "age": 31,
                "gender": "male",
                "location": "Los Angeles, CA",
                "preferences": {
                    "preferred_categories": ["Sports & Outdoors",
                                             "Health & Beauty", "Clothing"],
                    "preferred_brands": ["Nike", "Under Armour", "Fitbit"],
                    "price_range": "mid-range",
                    "style_preferences": ["athletic", "performance", "active"]
                }
            },
            {
                "email": "anna.creative@example.com",
                "username": "anna_artist",
                "first_name": "Anna",
                "last_name": "Taylor",
                "age": 27,
                "gender": "female",
                "location": "Portland, OR",
                "preferences": {
                    "preferred_categories": ["Books", "Home & Garden",
                                             "Clothing"],
                    "preferred_brands": ["Etsy", "Local Artisans", "Vintage"],
                    "price_range": "mid-range",
                    "style_preferences": ["artistic", "unique", "vintage"]
                }
            }
        ]

        # Add more users if not in quick mode
        if not self.quick_mode:
            additional_users = self.generate_random_users(20)
            user_personas.extend(additional_users)

        users = []
        for user_data in user_personas:
            user = await self.postgres.create_user(user_data)
            if user:
                # Generate user embedding
                user_embedding = await self.embedding_service.encode_user_preferences(
                    {
                        "id": user.id,
                        "age": user.age,
                        "gender": user.gender,
                        "location": user.location,
                        "preferences": user.preferences or {}
                    })

                await self.faiss.add_user_vector(user.id, user_embedding)
                users.append(user)

                if self.verbose:
                    logger.info(
                        f"✅ Created user: {user.first_name} {user.last_name}")

        return users

    def generate_random_users(self, count: int) -> List[Dict[str, Any]]:
        """Generate additional random users"""
        first_names = ["John", "Jane", "Bob", "Alice", "Charlie", "Diana",
                       "Eve", "Frank", "Grace", "Henry"]
        last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones",
                      "Garcia", "Miller", "Davis", "Rodriguez", "Martinez"]
        cities = ["Seattle, WA", "Chicago, IL", "Boston, MA", "Atlanta, GA",
                  "Dallas, TX", "Las Vegas, NV"]

        users = []
        for i in range(count):
            first_name = random.choice(first_names)
            last_name = random.choice(last_names)

            user = {
                "email": f"{first_name.lower()}.{last_name.lower()}{i}@example.com",
                "username": f"{first_name.lower()}_{last_name.lower()}{i}",
                "first_name": first_name,
                "last_name": last_name,
                "age": random.randint(18, 65),
                "gender": random.choice(["male", "female"]),
                "location": random.choice(cities),
                "preferences": {
                    "preferred_categories": random.sample(
                        ["Electronics", "Clothing", "Books", "Home & Garden",
                         "Sports & Outdoors"],
                        random.randint(1, 3)
                    ),
                    "price_range": random.choice(
                        ["budget", "mid-range", "premium"]),
                    "style_preferences": random.sample(
                        ["modern", "classic", "trendy", "practical", "luxury"],
                        random.randint(1, 2)
                    )
                }
            }
            users.append(user)

        return users

    async def create_demo_products(self, categories: List[Any]) -> List[Any]:
        """Create comprehensive product catalog"""

        # Detailed product data by category
        products_data = {
            "Smartphones": [
                {
                    "name": "iPhone 14 Pro",
                    "description": "The most advanced iPhone with A16 Bionic chip, Dynamic Island, and Pro camera system featuring 48MP main camera.",
                    "price": 999.99,
                    "original_price": 1099.99,
                    "brand": "Apple",
                    "sku": "IPHONE14PRO128",
                    "stock_quantity": 45,
                    "attributes": {"color": "Space Black", "storage": "128GB",
                                   "display": "6.1-inch",
                                   "camera": "48MP Pro"},
                    "tags": ["smartphone", "apple", "pro", "camera", "5g",
                             "premium"]
                },
                {
                    "name": "Samsung Galaxy S23 Ultra",
                    "description": "Ultimate Android flagship with S Pen, 200MP camera, and premium performance for power users.",
                    "price": 1199.99,
                    "brand": "Samsung",
                    "sku": "GALAXYS23ULTRA",
                    "stock_quantity": 32,
                    "attributes": {"color": "Phantom Black",
                                   "storage": "256GB", "display": "6.8-inch",
                                   "s_pen": "Yes"},
                    "tags": ["smartphone", "samsung", "android", "s-pen",
                             "camera", "premium"]
                },
                {
                    "name": "Google Pixel 7",
                    "description": "Pure Android experience with computational photography excellence and Google AI integration.",
                    "price": 599.99,
                    "brand": "Google",
                    "sku": "PIXEL7128",
                    "stock_quantity": 28,
                    "attributes": {"color": "Obsidian", "storage": "128GB",
                                   "display": "6.3-inch", "android": "Pure"},
                    "tags": ["smartphone", "google", "android", "camera", "ai",
                             "photography"]
                }
            ],
            "Laptops": [
                {
                    "name": "MacBook Pro 16-inch M2",
                    "description": "Professional laptop with M2 Pro chip, Liquid Retina XDR display, and all-day battery life.",
                    "price": 2499.99,
                    "brand": "Apple",
                    "sku": "MBP16M2PRO",
                    "stock_quantity": 15,
                    "attributes": {"processor": "M2 Pro", "ram": "16GB",
                                   "storage": "512GB SSD",
                                   "display": "16-inch Liquid Retina XDR"},
                    "tags": ["laptop", "apple", "m2", "professional",
                             "creative", "premium"]
                },
                {
                    "name": "Dell XPS 13 Plus",
                    "description": "Ultra-portable laptop with stunning 13.4-inch OLED display and premium build quality.",
                    "price": 1299.99,
                    "brand": "Dell",
                    "sku": "DELLXPS13PLUS",
                    "stock_quantity": 22,
                    "attributes": {"processor": "Intel i7", "ram": "16GB",
                                   "storage": "512GB SSD",
                                   "display": "13.4-inch OLED"},
                    "tags": ["laptop", "dell", "ultrabook", "oled", "portable",
                             "premium"]
                },
                {
                    "name": "ASUS ROG Strix G15",
                    "description": "Gaming laptop with AMD Ryzen 9, RTX 4060, and high-refresh display for competitive gaming.",
                    "price": 1599.99,
                    "brand": "ASUS",
                    "sku": "ROGSTRIXG15",
                    "stock_quantity": 18,
                    "attributes": {"processor": "AMD Ryzen 9",
                                   "gpu": "RTX 4060", "ram": "16GB",
                                   "display": "15.6-inch 144Hz"},
                    "tags": ["laptop", "gaming", "asus", "amd", "nvidia",
                             "high-performance"]
                }
            ],
            "Audio": [
                {
                    "name": "Sony WH-1000XM4",
                    "description": "Industry-leading noise canceling headphones with 30-hour battery and premium sound quality.",
                    "price": 349.99,
                    "original_price": 399.99,
                    "brand": "Sony",
                    "sku": "SONYWH1000XM4",
                    "stock_quantity": 67,
                    "attributes": {"type": "Over-ear",
                                   "noise_canceling": "Yes",
                                   "battery": "30 hours", "wireless": "Yes"},
                    "tags": ["headphones", "sony", "noise-canceling",
                             "wireless", "premium", "travel"]
                },
                {
                    "name": "AirPods Pro (2nd Gen)",
                    "description": "Apple's most advanced earbuds with adaptive transparency and personalized spatial audio.",
                    "price": 249.99,
                    "brand": "Apple",
                    "sku": "AIRPODSPRO2",
                    "stock_quantity": 89,
                    "attributes": {"type": "In-ear", "noise_canceling": "Yes",
                                   "case": "MagSafe", "chip": "H2"},
                    "tags": ["earbuds", "apple", "wireless", "noise-canceling",
                             "spatial-audio"]
                }
            ],
            "Men's Clothing": [
                {
                    "name": "Levi's 501 Original Jeans",
                    "description": "The original straight-leg jeans with authentic fit and timeless style since 1873.",
                    "price": 69.99,
                    "brand": "Levi's",
                    "sku": "LEVIS501BLUE32",
                    "stock_quantity": 145,
                    "attributes": {"size": "32x32", "color": "Blue",
                                   "fit": "Straight",
                                   "material": "100% Cotton"},
                    "tags": ["jeans", "denim", "levis", "classic",
                             "straight-fit", "cotton"]
                },
                {
                    "name": "Nike Dri-FIT T-Shirt",
                    "description": "Moisture-wicking performance t-shirt perfect for workouts and everyday wear.",
                    "price": 24.99,
                    "brand": "Nike",
                    "sku": "NIKEDRIFITL",
                    "stock_quantity": 200,
                    "attributes": {"size": "L", "color": "Black",
                                   "material": "Polyester",
                                   "technology": "Dri-FIT"},
                    "tags": ["t-shirt", "nike", "athletic", "moisture-wicking",
                             "performance"]
                }
            ],
            "Kitchen": [
                {
                    "name": "KitchenAid Artisan Stand Mixer",
                    "description": "Iconic stand mixer with 5-quart bowl, 10 speeds, and legendary durability for serious bakers.",
                    "price": 379.99,
                    "brand": "KitchenAid",
                    "sku": "KITCHENAIDARTISAN",
                    "stock_quantity": 34,
                    "attributes": {"capacity": "5 quart",
                                   "color": "Empire Red", "speeds": "10",
                                   "warranty": "1 year"},
                    "tags": ["mixer", "kitchen", "baking", "kitchenaid",
                             "stand-mixer", "professional"]
                },
                {
                    "name": "Instant Pot Duo 7-in-1",
                    "description": "Multi-functional pressure cooker that replaces 7 kitchen appliances in one convenient device.",
                    "price": 99.99,
                    "original_price": 129.99,
                    "brand": "Instant Pot",
                    "sku": "INSTANTPOTDUO6QT",
                    "stock_quantity": 78,
                    "attributes": {"capacity": "6 quart",
                                   "functions": "7-in-1",
                                   "pressure_cooking": "Yes",
                                   "slow_cooking": "Yes"},
                    "tags": ["pressure-cooker", "instant-pot", "multi-cooker",
                             "kitchen", "convenient"]
                }
            ]
        }

        # Add more product categories if not in quick mode
        if not self.quick_mode:
            products_data.update(self.get_additional_products())

        # Create category mapping
        category_map = {cat.name: cat.id for cat in categories}

        products = []
        for category_name, category_products in products_data.items():
            category_id = category_map.get(category_name)
            if not category_id:
                # Try to find parent category
                for cat in categories:
                    if category_name in cat.name or cat.name in category_name:
                        category_id = cat.id
                        break

            if category_id:
                for product_data in category_products:
                    product_data["category_id"] = category_id

                    # Create product in database
                    product = await self.postgres.create_product(product_data)

                    if product:
                        # Index in Elasticsearch
                        await self.elasticsearch.index_product({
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
                        product_embedding = await self.embedding_service.encode_product(
                            {
                                "id": product.id,
                                "name": product.name,
                                "description": product.description,
                                "brand": product.brand,
                                "category_name": product.category.name if product.category else None,
                                "attributes": product.attributes,
                                "tags": product.tags
                            })

                        await self.faiss.add_product_vector(product.id,
                                                            product_embedding)
                        products.append(product)

                        if self.verbose:
                            logger.info(f"✅ Created product: {product.name}")

        return products

    def get_additional_products(self) -> Dict[str, List[Dict[str, Any]]]:
        """Get additional products for comprehensive testing"""
        return {
            "Women's Clothing": [
                {
                    "name": "Adidas Ultraboost 22",
                    "description": "Revolutionary running shoes with responsive BOOST midsole and Primeknit upper.",
                    "price": 189.99,
                    "brand": "Adidas",
                    "sku": "ADIDASUB22W8",
                    "stock_quantity": 56,
                    "attributes": {"size": "8", "color": "Core Black",
                                   "type": "Running", "technology": "BOOST"},
                    "tags": ["shoes", "running", "adidas", "boost",
                             "performance"]
                },
                {
                    "name": "Zara Midi Dress",
                    "description": "Elegant midi dress perfect for office or evening wear with modern silhouette.",
                    "price": 79.99,
                    "brand": "Zara",
                    "sku": "ZARAMIDIM",
                    "stock_quantity": 42,
                    "attributes": {"size": "M", "color": "Navy",
                                   "length": "Midi",
                                   "occasion": "Business Casual"},
                    "tags": ["dress", "zara", "midi", "elegant", "office-wear"]
                }
            ],
            "Books": [
                {
                    "name": "Atomic Habits by James Clear",
                    "description": "Proven framework for improving every day with tiny changes that deliver remarkable results.",
                    "price": 18.99,
                    "original_price": 24.99,
                    "brand": "Avery",
                    "sku": "ATOMICHABITS",
                    "stock_quantity": 156,
                    "attributes": {"pages": 320, "format": "Hardcover",
                                   "genre": "Self-Help", "bestseller": "Yes"},
                    "tags": ["book", "self-help", "habits", "productivity",
                             "bestseller"]
                },
                {
                    "name": "The Psychology of Programming",
                    "description": "Classic book on software development psychology and programmer behavior patterns.",
                    "price": 29.99,
                    "brand": "Dorset House",
                    "sku": "PSYCHPROG",
                    "stock_quantity": 89,
                    "attributes": {"pages": 288, "format": "Paperback",
                                   "genre": "Technology",
                                   "level": "Professional"},
                    "tags": ["book", "programming", "psychology", "software",
                             "development"]
                }
            ],
            "Fitness": [
                {
                    "name": "Fitbit Charge 5",
                    "description": "Advanced fitness tracker with built-in GPS, stress management, and health insights.",
                    "price": 179.99,
                    "brand": "Fitbit",
                    "sku": "FITBITCHARGE5",
                    "stock_quantity": 67,
                    "attributes": {"display": "Color AMOLED", "gps": "Yes",
                                   "battery": "7 days", "sensors": "Multiple"},
                    "tags": ["fitness", "tracker", "fitbit", "health", "gps",
                             "wearable"]
                }
            ]
        }

    async def create_demo_purchases(self, users: List[Any],
                                    products: List[Any]) -> List[Any]:
        """Create realistic purchase history"""
        purchases = []

        # Create purchase patterns based on user preferences
        for user in users:
            user_prefs = user.preferences or {}
            preferred_categories = user_prefs.get("preferred_categories", [])
            price_range = user_prefs.get("price_range", "mid-range")

            # Determine number of purchases based on user profile
            if price_range == "premium":
                num_purchases = random.randint(5, 12)
            elif price_range == "budget":
                num_purchases = random.randint(8, 20)
            else:
                num_purchases = random.randint(6, 15)

            # Select products based on preferences
            suitable_products = []
            for product in products:
                category_name = product.category.name if product.category else ""

                # Check category preference
                category_match = any(
                    cat in category_name for cat in preferred_categories)

                # Check price range
                price_match = self.check_price_range(product.price,
                                                     price_range)

                if category_match or (
                        not preferred_categories and price_match):
                    suitable_products.append(product)

            # If no suitable products, use random selection
            if not suitable_products:
                suitable_products = random.sample(products, min(num_purchases,
                                                                len(products)))

            # Create purchases
            user_products = random.sample(suitable_products, min(num_purchases,
                                                                 len(suitable_products)))

            for product in user_products:
                # Create purchase with realistic timing
                days_ago = random.randint(1, 365)
                purchase_date = datetime.now() - timedelta(days=days_ago)

                # Apply random discount
                discount = random.uniform(0.8, 1.0)
                price_paid = product.price * discount

                purchase_data = {
                    "user_id": user.id,
                    "product_id": product.id,
                    "quantity": random.randint(1, 3),
                    "price_paid": price_paid,
                    "order_id": generate_order_id(),
                    "purchase_date": purchase_date
                }

                purchase = await self.postgres.add_purchase(purchase_data)
                if purchase:
                    purchases.append(purchase)

                    if self.verbose:
                        logger.info(
                            f"✅ Created purchase: {user.first_name} bought {product.name}")

        return purchases

    def check_price_range(self, price: float, price_range: str) -> bool:
        """Check if price fits the user's price range preference"""
        if price_range == "budget":
            return price < 100
        elif price_range == "mid-range":
            return 50 <= price <= 500
        elif price_range == "premium":
            return price > 200
        return True

    async def create_demo_interactions(self, users: List[Any],
                                       products: List[Any]) -> List[Any]:
        """Create realistic user interactions"""
        interactions = []
        interaction_types = ["view", "click", "cart_add", "wishlist_add"]

        for user in users:
            # Create more interactions than purchases (realistic behavior)
            num_interactions = random.randint(30, 100)

            for _ in range(num_interactions):
                # Weight interaction types realistically
                interaction_type = random.choices(
                    interaction_types,
                    weights=[70, 20, 7, 3],
                    # Views most common, purchases least
                    k=1
                )[0]

                # Select product (bias towards user preferences)
                product = self.select_product_for_user(user, products)

                # Create interaction with realistic timing
                days_ago = random.randint(0, 60)
                hours_ago = random.randint(0, 23)
                minutes_ago = random.randint(0, 59)

                timestamp = datetime.now() - timedelta(
                    days=days_ago,
                    hours=hours_ago,
                    minutes=minutes_ago
                )

                interaction_data = {
                    "user_id": user.id,
                    "product_id": product.id,
                    "interaction_type": interaction_type,
                    "session_id": f"session_{random.randint(1000, 9999)}",
                    "timestamp": timestamp,
                    "metadata": {
                        "page": random.choice(
                            ["product_page", "search_results", "category_page",
                             "recommendations"]),
                        "source": random.choice(
                            ["organic", "search", "recommendation",
                             "category_browse"]),
                        "device": random.choice(
                            ["desktop", "mobile", "tablet"])
                    }
                }

                interaction = await self.postgres.log_user_interaction(
                    interaction_data)
                if interaction:
                    interactions.append(interaction)

        return interactions

    def select_product_for_user(self, user: Any, products: List[Any]) -> Any:
        """Select a product based on user preferences"""
        user_prefs = user.preferences or {}
        preferred_categories = user_prefs.get("preferred_categories", [])

        # 70% chance to select from preferred categories
        if preferred_categories and random.random() < 0.7:
            suitable_products = [
                p for p in products
                if p.category and any(
                    cat in p.category.name for cat in preferred_categories)
            ]
            if suitable_products:
                return random.choice(suitable_products)

        # Fallback to random product
        return random.choice(products)

    async def create_demo_ratings(self, users: List[Any], products: List[Any],
                                  purchases: List[Any]) -> List[Any]:
        """Create realistic product ratings and reviews"""
        ratings = []

        # Create ratings for purchased products (80% of purchases get rated)
        for purchase in purchases:
            if random.random() < 0.8:  # 80% rating rate

                # Generate realistic rating based on product quality indicators
                base_rating = self.generate_realistic_rating(purchase.product)

                # Add user-specific variation
                user_variation = random.uniform(-0.3, 0.3)
                final_rating = max(1.0, min(5.0, base_rating + user_variation))

                # Generate review text based on rating
                review_text = self.generate_review_text(final_rating,
                                                        purchase.product)

                rating_data = {
                    "user_id": purchase.user_id,
                    "product_id": purchase.product_id,
                    "rating": round(final_rating, 1),
                    "review": review_text,
                    "created_at": purchase.purchase_date + timedelta(
                        days=random.randint(1, 30))
                }

                rating = await self.postgres.add_rating(rating_data)
                if rating:
                    ratings.append(rating)

                    if self.verbose:
                        logger.info(
                            f"✅ Created rating: {final_rating}⭐ for {purchase.product.name}")

        # Add some additional random ratings
        additional_ratings = min(len(products) // 2, 50)
        for _ in range(additional_ratings):
            user = random.choice(users)
            product = random.choice(products)

            # Check if this user already rated this product
            existing_ratings = await self.postgres.get_product_ratings(
                product.id)
            if any(r.user_id == user.id for r in existing_ratings):
                continue

            rating = self.generate_realistic_rating(product)
            review_text = self.generate_review_text(rating, product)

            rating_data = {
                "user_id": user.id,
                "product_id": product.id,
                "rating": round(rating, 1),
                "review": review_text
            }

            rating_obj = await self.postgres.add_rating(rating_data)
            if rating_obj:
                ratings.append(rating_obj)

        return ratings

    def generate_realistic_rating(self, product: Any) -> float:
        """Generate realistic rating based on product characteristics"""
        base_rating = 4.0  # Most products are decent

        # Adjust based on brand reputation
        premium_brands = ["Apple", "Sony", "KitchenAid", "Nike", "Adidas"]
        budget_brands = ["Amazon Basics", "Walmart", "Target"]

        if product.brand in premium_brands:
            base_rating += random.uniform(0.3, 0.8)
        elif product.brand in budget_brands:
            base_rating += random.uniform(-0.5, 0.2)

        # Adjust based on price (higher price often correlates with quality)
        if product.price > 500:
            base_rating += random.uniform(0.2, 0.5)
        elif product.price < 50:
            base_rating += random.uniform(-0.3, 0.1)

        # Add random variation
        variation = random.uniform(-0.5, 0.5)
        final_rating = base_rating + variation

        return max(1.0, min(5.0, final_rating))

    def generate_review_text(self, rating: float, product: Any) -> str:
        """Generate realistic review text based on rating"""
        if rating >= 4.5:
            positive_reviews = [
                "Excellent product! Highly recommend.",
                "Outstanding quality and fast delivery.",
                "Perfect! Exactly what I was looking for.",
                "Amazing product, exceeded my expectations!",
                "Top quality, worth every penny.",
                "Fantastic! Will definitely buy again."
            ]
            return random.choice(positive_reviews)

        elif rating >= 3.5:
            neutral_reviews = [
                "Good product overall, happy with purchase.",
                "Decent quality for the price.",
                "Works as expected, good value.",
                "Pretty good, minor issues but satisfied.",
                "Solid product, would recommend.",
                "Good quality, fast shipping."
            ]
            return random.choice(neutral_reviews)

        elif rating >= 2.5:
            mixed_reviews = [
                "Okay product, has some issues.",
                "Average quality, could be better.",
                "Mixed feelings about this purchase.",
                "It's okay, not great but not terrible.",
                "Acceptable but room for improvement.",
                "Decent but had higher expectations."
            ]
            return random.choice(mixed_reviews)

        else:
            negative_reviews = [
                "Not satisfied with this purchase.",
                "Poor quality, wouldn't recommend.",
                "Had issues with this product.",
                "Below expectations, disappointing.",
                "Quality issues, looking for alternatives.",
                "Not worth the money, poor value."
            ]
            return random.choice(negative_reviews)

    def print_demo_summary(self):
        """Print summary of created demo data"""
        logger.info("=" * 60)
        logger.info("🎉 DEMO DATA CREATION SUMMARY")
        logger.info("=" * 60)

        for key, value in self.stats.items():
            logger.info(f"📊 {key.title()}: {value:,}")

        logger.info("=" * 60)
        logger.info("✅ Demo data successfully created!")
        logger.info("🚀 Your e-commerce system is ready for testing!")
        logger.info("")
        logger.info("Next steps:")
        logger.info("1. Start the application: python run.py all")
        logger.info("2. Access Streamlit UI: http://localhost:8501")
        logger.info("3. Test API endpoints: http://localhost:8000/docs")
        logger.info("4. Try MCP tools through the UI")


async def main():
    """Main function to create demo data"""
    parser = argparse.ArgumentParser(
        description="Create demo data for e-commerce MCP server")
    parser.add_argument("--reset", action="store_true",
                        help="Reset database before creating demo data")
    parser.add_argument("--quick", action="store_true",
                        help="Create smaller dataset for faster testing")
    parser.add_argument("--verbose", "-v", action="store_true",
                        help="Show detailed progress information")

    args = parser.parse_args()

    logger.info("🛍️ E-commerce MCP Server - Demo Data Creator")
    logger.info("=" * 60)

    try:
        # Reset database if requested
        if args.reset:
            logger.warning(
                "⚠️ Resetting database - this will delete all existing data!")
            confirm = input("Are you sure? Type 'yes' to confirm: ")
            if confirm.lower() != 'yes':
                logger.info("❌ Demo data creation cancelled")
                return 1

            reset_database()
            logger.info("✅ Database reset completed")

        # Initialize database
        if not initialize_database():
            logger.error("❌ Failed to initialize database")
            return 1

        # Create demo data
        generator = DemoDataGenerator(quick_mode=args.quick,
                                      verbose=args.verbose)
        success = await generator.create_all_demo_data()

        if success:
            logger.info("🎉 Demo data creation completed successfully!")
            return 0
        else:
            logger.error("❌ Demo data creation failed")
            return 1

    except KeyboardInterrupt:
        logger.info("\n⚠️ Demo data creation interrupted by user")
        return 1
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))