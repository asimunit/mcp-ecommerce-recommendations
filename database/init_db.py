import asyncio
from sqlalchemy import create_engine, text
from config.settings import settings
from config.database import Base, engine, create_tables
from utils.logger import logger


def create_database_if_not_exists():
    """Create database if it doesn't exist"""
    try:
        # Connect to postgres database to create our target database
        postgres_url = settings.postgres_url.replace(
            f"/{settings.postgres_db}", "/postgres")
        temp_engine = create_engine(postgres_url)

        with temp_engine.connect() as conn:
            # Use autocommit mode for CREATE DATABASE
            conn.execute(text("COMMIT"))

            # Check if database exists
            result = conn.execute(text(
                f"SELECT 1 FROM pg_database WHERE datname = '{settings.postgres_db}'"
            ))

            if not result.fetchone():
                # Create database
                conn.execute(text(f"CREATE DATABASE {settings.postgres_db}"))
                logger.info(f"Created database: {settings.postgres_db}")
            else:
                logger.info(f"Database {settings.postgres_db} already exists")

        temp_engine.dispose()

    except Exception as e:
        logger.error(f"Error creating database: {e}")
        raise


def initialize_database():
    """Initialize database with tables and constraints"""
    try:
        logger.info("Initializing database...")

        # Create database if it doesn't exist
        create_database_if_not_exists()

        # Create all tables
        create_tables()
        logger.info("Database tables created successfully")

        # Create indexes for better performance
        create_indexes()
        logger.info("Database indexes created successfully")

        return True

    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        return False


def create_indexes():
    """Create database indexes for performance optimization"""
    try:
        with engine.connect() as conn:
            indexes = [
                # User indexes
                "CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);",
                "CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);",
                "CREATE INDEX IF NOT EXISTS idx_users_created_at ON users(created_at);",
                "CREATE INDEX IF NOT EXISTS idx_users_is_active ON users(is_active);",

                # Product indexes
                "CREATE INDEX IF NOT EXISTS idx_products_name ON products(name);",
                "CREATE INDEX IF NOT EXISTS idx_products_category_id ON products(category_id);",
                "CREATE INDEX IF NOT EXISTS idx_products_brand ON products(brand);",
                "CREATE INDEX IF NOT EXISTS idx_products_price ON products(price);",
                "CREATE INDEX IF NOT EXISTS idx_products_rating ON products(average_rating);",
                "CREATE INDEX IF NOT EXISTS idx_products_created_at ON products(created_at);",
                "CREATE INDEX IF NOT EXISTS idx_products_is_active ON products(is_active);",
                "CREATE INDEX IF NOT EXISTS idx_products_sku ON products(sku);",

                # Category indexes
                "CREATE INDEX IF NOT EXISTS idx_categories_name ON categories(name);",
                "CREATE INDEX IF NOT EXISTS idx_categories_parent_id ON categories(parent_id);",

                # Purchase indexes
                "CREATE INDEX IF NOT EXISTS idx_purchases_user_id ON purchases(user_id);",
                "CREATE INDEX IF NOT EXISTS idx_purchases_product_id ON purchases(product_id);",
                "CREATE INDEX IF NOT EXISTS idx_purchases_date ON purchases(purchase_date);",
                "CREATE INDEX IF NOT EXISTS idx_purchases_order_id ON purchases(order_id);",

                # Rating indexes
                "CREATE INDEX IF NOT EXISTS idx_ratings_user_id ON ratings(user_id);",
                "CREATE INDEX IF NOT EXISTS idx_ratings_product_id ON ratings(product_id);",
                "CREATE INDEX IF NOT EXISTS idx_ratings_rating ON ratings(rating);",
                "CREATE INDEX IF NOT EXISTS idx_ratings_created_at ON ratings(created_at);",

                # User interaction indexes
                "CREATE INDEX IF NOT EXISTS idx_interactions_user_id ON user_interactions(user_id);",
                "CREATE INDEX IF NOT EXISTS idx_interactions_product_id ON user_interactions(product_id);",
                "CREATE INDEX IF NOT EXISTS idx_interactions_type ON user_interactions(interaction_type);",
                "CREATE INDEX IF NOT EXISTS idx_interactions_timestamp ON user_interactions(timestamp);",
                "CREATE INDEX IF NOT EXISTS idx_interactions_session_id ON user_interactions(session_id);",

                # Composite indexes for common queries
                "CREATE INDEX IF NOT EXISTS idx_products_category_active ON products(category_id, is_active);",
                "CREATE INDEX IF NOT EXISTS idx_products_brand_active ON products(brand, is_active);",
                "CREATE INDEX IF NOT EXISTS idx_products_price_active ON products(price, is_active);",
                "CREATE INDEX IF NOT EXISTS idx_purchases_user_date ON purchases(user_id, purchase_date);",
                "CREATE INDEX IF NOT EXISTS idx_interactions_user_type ON user_interactions(user_id, interaction_type);",
            ]

            for index_sql in indexes:
                conn.execute(text(index_sql))

            conn.commit()

    except Exception as e:
        logger.error(f"Error creating indexes: {e}")
        raise


def create_views():
    """Create useful database views for analytics"""
    try:
        with engine.connect() as conn:
            views = [
                # Product analytics view
                """
                CREATE OR REPLACE VIEW product_analytics AS
                SELECT 
                    p.id,
                    p.name,
                    p.category_id,
                    c.name as category_name,
                    p.brand,
                    p.price,
                    p.average_rating,
                    p.total_ratings,
                    COUNT(DISTINCT pu.id) as total_purchases,
                    COUNT(DISTINCT pu.user_id) as unique_buyers,
                    SUM(pu.quantity * pu.price_paid) as total_revenue,
                    COUNT(DISTINCT CASE WHEN ui.interaction_type = 'view' THEN ui.id END) as total_views,
                    COUNT(DISTINCT CASE WHEN ui.interaction_type = 'click' THEN ui.id END) as total_clicks,
                    CASE 
                        WHEN COUNT(DISTINCT CASE WHEN ui.interaction_type = 'view' THEN ui.id END) > 0 
                        THEN COUNT(DISTINCT pu.id)::float / COUNT(DISTINCT CASE WHEN ui.interaction_type = 'view' THEN ui.id END) * 100
                        ELSE 0 
                    END as conversion_rate
                FROM products p
                LEFT JOIN categories c ON p.category_id = c.id
                LEFT JOIN purchases pu ON p.id = pu.product_id
                LEFT JOIN user_interactions ui ON p.id = ui.product_id
                WHERE p.is_active = true
                GROUP BY p.id, p.name, p.category_id, c.name, p.brand, p.price, p.average_rating, p.total_ratings;
                """,

                # User analytics view
                """
                CREATE OR REPLACE VIEW user_analytics AS
                SELECT 
                    u.id,
                    u.username,
                    u.first_name,
                    u.last_name,
                    u.age,
                    u.gender,
                    u.location,
                    u.created_at as registration_date,
                    COUNT(DISTINCT p.id) as total_purchases,
                    SUM(p.quantity * p.price_paid) as total_spent,
                    AVG(p.price_paid) as avg_order_value,
                    COUNT(DISTINCT p.product_id) as unique_products_bought,
                    COUNT(DISTINCT ui.id) as total_interactions,
                    MAX(COALESCE(p.purchase_date, ui.timestamp)) as last_activity,
                    COUNT(DISTINCT r.id) as total_ratings,
                    AVG(r.rating) as avg_rating_given
                FROM users u
                LEFT JOIN purchases p ON u.id = p.user_id
                LEFT JOIN user_interactions ui ON u.id = ui.user_id
                LEFT JOIN ratings r ON u.id = r.user_id
                WHERE u.is_active = true
                GROUP BY u.id, u.username, u.first_name, u.last_name, u.age, u.gender, u.location, u.created_at;
                """,

                # Category performance view
                """
                CREATE OR REPLACE VIEW category_performance AS
                SELECT 
                    c.id,
                    c.name,
                    c.parent_id,
                    COUNT(DISTINCT p.id) as total_products,
                    COUNT(DISTINCT CASE WHEN p.is_active THEN p.id END) as active_products,
                    AVG(p.price) as avg_price,
                    AVG(p.average_rating) as avg_rating,
                    COUNT(DISTINCT pu.id) as total_purchases,
                    SUM(pu.quantity * pu.price_paid) as total_revenue,
                    COUNT(DISTINCT ui.id) as total_interactions
                FROM categories c
                LEFT JOIN products p ON c.id = p.category_id
                LEFT JOIN purchases pu ON p.id = pu.product_id
                LEFT JOIN user_interactions ui ON p.id = ui.product_id
                GROUP BY c.id, c.name, c.parent_id;
                """
            ]

            for view_sql in views:
                conn.execute(text(view_sql))

            conn.commit()
            logger.info("Database views created successfully")

    except Exception as e:
        logger.error(f"Error creating views: {e}")
        raise


def create_functions():
    """Create useful database functions"""
    try:
        with engine.connect() as conn:
            functions = [
                # Function to update product rating
                """
                CREATE OR REPLACE FUNCTION update_product_rating()
                RETURNS TRIGGER AS $$
                BEGIN
                    UPDATE products 
                    SET 
                        average_rating = (
                            SELECT AVG(rating) 
                            FROM ratings 
                            WHERE product_id = COALESCE(NEW.product_id, OLD.product_id)
                        ),
                        total_ratings = (
                            SELECT COUNT(*) 
                            FROM ratings 
                            WHERE product_id = COALESCE(NEW.product_id, OLD.product_id)
                        ),
                        updated_at = NOW()
                    WHERE id = COALESCE(NEW.product_id, OLD.product_id);

                    RETURN COALESCE(NEW, OLD);
                END;
                $$ LANGUAGE plpgsql;
                """,

                # Function to get user recommendations
                """
                CREATE OR REPLACE FUNCTION get_user_purchase_categories(user_id_param INTEGER)
                RETURNS TABLE(category_id INTEGER, category_name TEXT, purchase_count BIGINT) AS $$
                BEGIN
                    RETURN QUERY
                    SELECT 
                        p.category_id,
                        c.name::TEXT as category_name,
                        COUNT(*)::BIGINT as purchase_count
                    FROM purchases pu
                    JOIN products p ON pu.product_id = p.id
                    JOIN categories c ON p.category_id = c.id
                    WHERE pu.user_id = user_id_param
                    GROUP BY p.category_id, c.name
                    ORDER BY purchase_count DESC;
                END;
                $$ LANGUAGE plpgsql;
                """
            ]

            for function_sql in functions:
                conn.execute(text(function_sql))

            conn.commit()
            logger.info("Database functions created successfully")

    except Exception as e:
        logger.error(f"Error creating functions: {e}")
        raise


def create_triggers():
    """Create database triggers"""
    try:
        with engine.connect() as conn:
            triggers = [
                # Trigger to automatically update product rating when ratings change
                """
                DROP TRIGGER IF EXISTS trigger_update_product_rating_insert ON ratings;
                CREATE TRIGGER trigger_update_product_rating_insert
                    AFTER INSERT ON ratings
                    FOR EACH ROW
                    EXECUTE FUNCTION update_product_rating();
                """,

                """
                DROP TRIGGER IF EXISTS trigger_update_product_rating_update ON ratings;
                CREATE TRIGGER trigger_update_product_rating_update
                    AFTER UPDATE ON ratings
                    FOR EACH ROW
                    EXECUTE FUNCTION update_product_rating();
                """,

                """
                DROP TRIGGER IF EXISTS trigger_update_product_rating_delete ON ratings;
                CREATE TRIGGER trigger_update_product_rating_delete
                    AFTER DELETE ON ratings
                    FOR EACH ROW
                    EXECUTE FUNCTION update_product_rating();
                """
            ]

            for trigger_sql in triggers:
                conn.execute(text(trigger_sql))

            conn.commit()
            logger.info("Database triggers created successfully")

    except Exception as e:
        logger.error(f"Error creating triggers: {e}")
        raise


async def setup_complete_database():
    """Setup complete database with tables, indexes, views, functions, and triggers"""
    try:
        logger.info("Starting complete database setup...")

        # Initialize basic database and tables
        if not initialize_database():
            raise Exception("Failed to initialize database")

        # Create views
        create_views()

        # Create functions
        create_functions()

        # Create triggers
        create_triggers()

        # Seed with sample data
        logger.info("Seeding database with sample data...")
        from database.seed_data import seed_database
        await seed_database()

        logger.info("Database setup completed successfully!")
        return True

    except Exception as e:
        logger.error(f"Error in complete database setup: {e}")
        return False


def reset_database():
    """Reset database by dropping and recreating all tables"""
    try:
        logger.warning("Resetting database - this will delete all data!")

        # Drop all tables
        Base.metadata.drop_all(bind=engine)
        logger.info("All tables dropped")

        # Recreate tables
        Base.metadata.create_all(bind=engine)
        logger.info("All tables recreated")

        # Recreate indexes, views, functions, and triggers
        create_indexes()
        create_views()
        create_functions()
        create_triggers()

        logger.info("Database reset completed successfully")
        return True

    except Exception as e:
        logger.error(f"Error resetting database: {e}")
        return False


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "reset":
        reset_database()
    else:
        asyncio.run(setup_complete_database())