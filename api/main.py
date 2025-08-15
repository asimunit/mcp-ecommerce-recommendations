import traceback
from sqlalchemy import text


from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
import asyncio
import time
from contextlib import asynccontextmanager

from api.routers import products, users, recommendations
from api.models.schemas import HealthCheck, ErrorResponse
from config.settings import settings
from utils.logger import logger
from config.database import create_tables


# Lifespan context manager for startup and shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan events"""
    # Startup
    logger.info("Starting up E-commerce MCP API...")

    try:
        # Initialize database
        create_tables()
        logger.info("Database tables created/verified")

        # Initialize search indices
        from connectors.elasticsearch_connector import ElasticsearchConnector
        elasticsearch = ElasticsearchConnector()
        await elasticsearch.initialize_indices()
        logger.info("Elasticsearch indices initialized")

        # Initialize FastMCP server
        from mcp_server.server import initialize_server
        mcp_initialized = await initialize_server()
        if mcp_initialized:
            logger.info("FastMCP server initialized successfully")

        logger.info("API startup complete")

    except Exception as e:
        logger.error(f"Error during startup: {e}")
        raise

    yield

    # Shutdown
    logger.info("Shutting down E-commerce MCP API...")

    try:
        # Cleanup Elasticsearch connections
        elasticsearch = ElasticsearchConnector()
        await elasticsearch.close()

        # Save FAISS indices
        from connectors.faiss_connector import FaissConnector
        faiss = FaissConnector()
        await faiss.save_indices()

        # Shutdown FastMCP server
        from mcp_server.server import shutdown_server
        await shutdown_server()

        logger.info("API shutdown complete")

    except Exception as e:
        logger.error(f"Error during shutdown: {e}")


# Create FastAPI application
app = FastAPI(
    title="E-commerce Recommendation Engine API",
    description="A comprehensive e-commerce API with AI-powered recommendations using Elasticsearch, FAISS, and PostgreSQL",
    version=settings.mcp_server_version,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(GZipMiddleware, minimum_size=1000)


# Custom middleware for request timing
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response


# Exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            message=exc.detail,
            errors=[{"message": exc.detail, "code": str(exc.status_code)}]
        ).dict()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=ErrorResponse(
            message="Internal server error",
            errors=[{"message": str(exc), "code": "500"}]
        ).dict()
    )


# Health check endpoint
@app.get("/health", response_model=HealthCheck)
async def health_check():
    """Health check endpoint"""
    try:
        # Check database connection
        from config.database import engine
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_status = "healthy"
    except Exception as e:
        logger.error(
            f"Database health check failed: {e}\n{traceback.format_exc()}")
        db_status = "unhealthy"

    # Check Elasticsearch connection
    try:
        from connectors.elasticsearch_connector import ElasticsearchConnector
        es = ElasticsearchConnector()
        es.client.cluster.health()
        es_status = "healthy"
    except Exception as e:
        logger.error(f"Elasticsearch health check failed: {e}")
        es_status = "unhealthy"

    # Check FAISS indices
    try:
        from connectors.faiss_connector import FaissConnector
        faiss = FaissConnector()
        stats = await faiss.get_stats()
        faiss_status = "healthy" if stats[
                                        "product_vectors"] >= 0 else "unhealthy"
    except Exception as e:
        logger.error(f"FAISS health check failed: {e}")
        faiss_status = "unhealthy"

    overall_status = "healthy" if all([
        db_status == "healthy",
        es_status == "healthy",
        faiss_status == "healthy"
    ]) else "unhealthy"

    return HealthCheck(
        status=overall_status,
        version=settings.mcp_server_version,
        services={
            "database": db_status,
            "elasticsearch": es_status,
            "faiss": faiss_status,
            "api": "healthy"
        }
    )


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "E-commerce Recommendation Engine API",
        "version": settings.mcp_server_version,
        "description": "AI-powered e-commerce API with product search and personalized recommendations",
        "features": [
            "Product search with Elasticsearch",
            "Vector similarity search with FAISS",
            "Personalized recommendations",
            "User behavior tracking",
            "Real-time analytics",
            "MCP server integration"
        ],
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "products": "/products",
            "users": "/users",
            "recommendations": "/recommendations"
        }
    }


# API Info endpoint
@app.get("/info")
async def api_info():
    """Detailed API information"""
    return {
        "api": {
            "name": "E-commerce Recommendation Engine",
            "version": settings.mcp_server_version,
            "description": "Comprehensive e-commerce API with AI-powered features"
        },
        "technologies": {
            "backend": "FastAPI",
            "database": "PostgreSQL",
            "search": "Elasticsearch",
            "vector_db": "FAISS",
            "embeddings": "mixedbread-ai/mxbai-embed-large-v1",
            "llm": "Google Gemini",
            "mcp": "Model Context Protocol"
        },
        "capabilities": {
            "search": {
                "full_text": True,
                "semantic": True,
                "hybrid": True,
                "faceted": True,
                "autocomplete": True
            },
            "recommendations": {
                "personalized": True,
                "collaborative": True,
                "content_based": True,
                "hybrid": True,
                "real_time": True,
                "explainable": True
            },
            "analytics": {
                "user_behavior": True,
                "product_performance": True,
                "recommendation_metrics": True,
                "real_time_stats": True
            }
        },
        "data_sources": [
            "User profiles and preferences",
            "Product catalog and inventory",
            "Purchase history and transactions",
            "User interactions and behavior",
            "Product ratings and reviews"
        ]
    }


# Include routers
app.include_router(
    products.router,
    prefix="/products",
    tags=["products"]
)

app.include_router(
    users.router,
    prefix="/users",
    tags=["users"]
)

app.include_router(
    recommendations.router,
    prefix="/recommendations",
    tags=["recommendations"]
)


# FastMCP Server endpoint
@app.get("/mcp/info")
async def mcp_info():
    """Get FastMCP server information"""
    try:
        return {
            "name": settings.mcp_server_name,
            "version": settings.mcp_server_version,
            "description": "E-commerce recommendation engine FastMCP server with Elasticsearch, FAISS, and PostgreSQL",
            "framework": "FastMCP",
            "capabilities": {
                "tools": [
                    "search_products",
                    "search_similar_products",
                    "get_product_suggestions",
                    "get_personalized_recommendations",
                    "get_collaborative_recommendations",
                    "get_trending_products",
                    "get_hybrid_recommendations",
                    "get_user_profile",
                    "get_user_purchase_history",
                    "analyze_user_preferences"
                ],
                "resources": [
                    "ecommerce://products",
                    "ecommerce://recommendations",
                    "ecommerce://users"
                ]
            },
            "features": [
                "AI-powered product search",
                "Personalized recommendations",
                "Vector similarity search",
                "User behavior analysis",
                "Real-time analytics"
            ]
        }
    except Exception as e:
        logger.error(f"Error getting FastMCP info: {e}")
        raise HTTPException(status_code=500,
                            detail="Error getting FastMCP server information")


@app.get("/mcp/tools")
async def mcp_tools():
    """List available FastMCP tools"""
    try:
        tools = [
            {
                "name": "search_products",
                "description": "Search for products using text query, filters, and semantic similarity",
                "parameters": ["query", "filters", "sort_by", "limit",
                               "use_semantic_search"]
            },
            {
                "name": "search_similar_products",
                "description": "Find products similar to a given product using vector similarity",
                "parameters": ["product_id", "limit"]
            },
            {
                "name": "get_product_suggestions",
                "description": "Get autocomplete suggestions for product search",
                "parameters": ["query", "limit"]
            },
            {
                "name": "get_personalized_recommendations",
                "description": "Get personalized product recommendations for a specific user",
                "parameters": ["user_id", "num_recommendations",
                               "exclude_purchased"]
            },
            {
                "name": "get_collaborative_recommendations",
                "description": "Get recommendations based on collaborative filtering",
                "parameters": ["user_id", "num_recommendations"]
            },
            {
                "name": "get_trending_products",
                "description": "Get currently trending products based on recent activity",
                "parameters": ["num_recommendations"]
            },
            {
                "name": "get_hybrid_recommendations",
                "description": "Get hybrid recommendations combining multiple approaches",
                "parameters": ["user_id", "num_recommendations"]
            },
            {
                "name": "get_user_profile",
                "description": "Get detailed user profile information",
                "parameters": ["user_id"]
            },
            {
                "name": "get_user_purchase_history",
                "description": "Get user's purchase history",
                "parameters": ["user_id", "limit"]
            },
            {
                "name": "analyze_user_preferences",
                "description": "Analyze user preferences based on purchase and interaction history",
                "parameters": ["user_id"]
            }
        ]

        return {
            "tools": tools,
            "total": len(tools),
            "framework": "FastMCP"
        }
    except Exception as e:
        logger.error(f"Error listing FastMCP tools: {e}")
        raise HTTPException(status_code=500,
                            detail="Error listing FastMCP tools")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )