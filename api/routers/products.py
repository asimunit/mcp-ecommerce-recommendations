from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends, Query, status
from sqlalchemy.orm import Session

from api.models.schemas import (
    Product, ProductCreate, ProductUpdate, ProductResponse, ProductsResponse,
    SearchRequest, SearchResponse, ProductSearchResult
)
from config.database import get_db
from connectors.postgres_connector import PostgresConnector
from connectors.elasticsearch_connector import ElasticsearchConnector
from connectors.faiss_connector import FaissConnector
from services.embedding_service import EmbeddingService
from services.search_service import SearchService
from utils.logger import logger

router = APIRouter()

# Initialize services
postgres = PostgresConnector()
elasticsearch = ElasticsearchConnector()
faiss = FaissConnector()
embedding_service = EmbeddingService()


@router.get("/", response_model=ProductsResponse)
async def get_products(
        skip: int = Query(0, ge=0, description="Number of products to skip"),
        limit: int = Query(20, ge=1, le=100,
                           description="Number of products to return"),
        category_id: Optional[int] = Query(None,
                                           description="Filter by category ID"),
        brand: Optional[str] = Query(None, description="Filter by brand"),
        min_price: Optional[float] = Query(None, ge=0,
                                           description="Minimum price filter"),
        max_price: Optional[float] = Query(None, ge=0,
                                           description="Maximum price filter"),
        min_rating: Optional[float] = Query(None, ge=0, le=5,
                                            description="Minimum rating filter"),
        in_stock: Optional[bool] = Query(None,
                                         description="Filter by stock availability")
):
    """Get products with optional filtering"""
    try:
        # Build filters
        filters = {}
        if category_id:
            filters["category_id"] = category_id
        if brand:
            filters["brand"] = brand
        if min_price is not None or max_price is not None:
            price_range = {}
            if min_price is not None:
                price_range["min"] = min_price
            if max_price is not None:
                price_range["max"] = max_price
            filters["price_range"] = price_range
        if min_rating is not None:
            filters["rating_min"] = min_rating
        if in_stock is not None:
            filters["in_stock"] = in_stock

        # Search using Elasticsearch for filtering
        search_result = await elasticsearch.search_products(
            query="",
            filters=filters,
            size=limit,
            from_=skip
        )

        products = []
        for product_data in search_result["products"]:
            product = await postgres.get_product(product_data["id"])
            if product:
                products.append(product)

        return ProductsResponse(
            data=products,
            total=search_result["total"]
        )

    except Exception as e:
        logger.error(f"Error getting products: {e}")
        raise HTTPException(status_code=500,
                            detail="Error retrieving products")


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(product_id: int):
    """Get a specific product by ID"""
    try:
        product = await postgres.get_product(product_id)
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")

        return ProductResponse(data=product)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting product {product_id}: {e}")
        raise HTTPException(status_code=500, detail="Error retrieving product")


@router.post("/", response_model=ProductResponse,
             status_code=status.HTTP_201_CREATED)
async def create_product(product: ProductCreate):
    """Create a new product"""
    try:
        # Create product in database
        product_data = product.dict()
        new_product = await postgres.create_product(product_data)

        if not new_product:
            raise HTTPException(status_code=400,
                                detail="Error creating product")

        # Index in Elasticsearch
        await elasticsearch.index_product({
            "id": new_product.id,
            "name": new_product.name,
            "description": new_product.description,
            "price": new_product.price,
            "original_price": new_product.original_price,
            "category_id": new_product.category_id,
            "category_name": new_product.category.name if new_product.category else None,
            "brand": new_product.brand,
            "sku": new_product.sku,
            "stock_quantity": new_product.stock_quantity,
            "is_active": new_product.is_active,
            "attributes": new_product.attributes,
            "tags": new_product.tags,
            "average_rating": new_product.average_rating,
            "total_ratings": new_product.total_ratings,
            "created_at": new_product.created_at.isoformat(),
            "updated_at": new_product.updated_at.isoformat() if new_product.updated_at else None
        })

        # Generate and store embedding
        product_embedding = await embedding_service.encode_product({
            "id": new_product.id,
            "name": new_product.name,
            "description": new_product.description,
            "brand": new_product.brand,
            "category_name": new_product.category.name if new_product.category else None,
            "attributes": new_product.attributes,
            "tags": new_product.tags
        })

        await faiss.add_product_vector(new_product.id, product_embedding)

        return ProductResponse(
            data=new_product,
            message="Product created successfully"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating product: {e}")
        raise HTTPException(status_code=500, detail="Error creating product")


@router.put("/{product_id}", response_model=ProductResponse)
async def update_product(product_id: int, product_update: ProductUpdate):
    """Update a product"""
    try:
        # Check if product exists
        existing_product = await postgres.get_product(product_id)
        if not existing_product:
            raise HTTPException(status_code=404, detail="Product not found")

        # Update product in database
        update_data = product_update.dict(exclude_unset=True)
        updated_product = await postgres.update_product(product_id,
                                                        update_data)

        if not updated_product:
            raise HTTPException(status_code=400,
                                detail="Error updating product")

        # Update in Elasticsearch
        await elasticsearch.index_product({
            "id": updated_product.id,
            "name": updated_product.name,
            "description": updated_product.description,
            "price": updated_product.price,
            "original_price": updated_product.original_price,
            "category_id": updated_product.category_id,
            "category_name": updated_product.category.name if updated_product.category else None,
            "brand": updated_product.brand,
            "sku": updated_product.sku,
            "stock_quantity": updated_product.stock_quantity,
            "is_active": updated_product.is_active,
            "attributes": updated_product.attributes,
            "tags": updated_product.tags,
            "average_rating": updated_product.average_rating,
            "total_ratings": updated_product.total_ratings,
            "created_at": updated_product.created_at.isoformat(),
            "updated_at": updated_product.updated_at.isoformat() if updated_product.updated_at else None
        })

        # Update embedding if content changed
        content_fields = ["name", "description", "brand", "attributes", "tags"]
        if any(field in update_data for field in content_fields):
            product_embedding = await embedding_service.encode_product({
                "id": updated_product.id,
                "name": updated_product.name,
                "description": updated_product.description,
                "brand": updated_product.brand,
                "category_name": updated_product.category.name if updated_product.category else None,
                "attributes": updated_product.attributes,
                "tags": updated_product.tags
            })

            await faiss.add_product_vector(updated_product.id,
                                           product_embedding)

        return ProductResponse(
            data=updated_product,
            message="Product updated successfully"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating product {product_id}: {e}")
        raise HTTPException(status_code=500, detail="Error updating product")


@router.delete("/{product_id}")
async def delete_product(product_id: int):
    """Delete a product (soft delete)"""
    try:
        # Check if product exists
        existing_product = await postgres.get_product(product_id)
        if not existing_product:
            raise HTTPException(status_code=404, detail="Product not found")

        # Soft delete (set is_active to False)
        success = await postgres.soft_delete_product(product_id)

        if not success:
            raise HTTPException(status_code=400,
                                detail="Error deleting product")

        # Update in Elasticsearch
        await elasticsearch.index_product({
            "id": existing_product.id,
            "name": existing_product.name,
            "description": existing_product.description,
            "price": existing_product.price,
            "original_price": existing_product.original_price,
            "category_id": existing_product.category_id,
            "category_name": existing_product.category.name if existing_product.category else None,
            "brand": existing_product.brand,
            "sku": existing_product.sku,
            "stock_quantity": existing_product.stock_quantity,
            "is_active": False,  # Mark as inactive
            "attributes": existing_product.attributes,
            "tags": existing_product.tags,
            "average_rating": existing_product.average_rating,
            "total_ratings": existing_product.total_ratings,
            "created_at": existing_product.created_at.isoformat(),
            "updated_at": existing_product.updated_at.isoformat() if existing_product.updated_at else None
        })

        return {"message": "Product deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting product {product_id}: {e}")
        raise HTTPException(status_code=500, detail="Error deleting product")


@router.post("/search", response_model=SearchResponse)
async def search_products(search_request: SearchRequest):
    """Search products with advanced filtering and sorting"""
    try:
        # Convert Pydantic models to dict
        filters = {}
        if search_request.filters:
            if search_request.filters.category_id:
                filters["category_id"] = search_request.filters.category_id
            if search_request.filters.brand:
                filters["brand"] = search_request.filters.brand
            if search_request.filters.price_range:
                price_range = {}
                if search_request.filters.price_range.min is not None:
                    price_range["min"] = search_request.filters.price_range.min
                if search_request.filters.price_range.max is not None:
                    price_range["max"] = search_request.filters.price_range.max
                if price_range:
                    filters["price_range"] = price_range
            if search_request.filters.rating_min is not None:
                filters["rating_min"] = search_request.filters.rating_min
            if search_request.filters.in_stock is not None:
                filters["in_stock"] = search_request.filters.in_stock

        if search_request.use_semantic_search and search_request.query:
            # Use hybrid search
            search_result = await _hybrid_search(
                query=search_request.query,
                filters=filters,
                sort_by=search_request.sort_by,
                limit=search_request.limit,
                offset=search_request.offset
            )
        else:
            # Use regular Elasticsearch search
            search_result = await elasticsearch.search_products(
                query=search_request.query,
                filters=filters,
                sort_by=search_request.sort_by,
                size=search_request.limit,
                from_=search_request.offset
            )

        # Convert to ProductSearchResult objects
        products = []
        for product_data in search_result["products"]:
            products.append(ProductSearchResult(
                id=product_data["id"],
                name=product_data["name"],
                description=product_data.get("description"),
                price=product_data["price"],
                brand=product_data.get("brand"),
                category=product_data.get("category", {}).get(
                    "name") if isinstance(product_data.get("category"),
                                          dict) else product_data.get(
                    "category"),
                average_rating=product_data.get("average_rating", 0),
                total_ratings=product_data.get("total_ratings", 0),
                image_urls=product_data.get("image_urls"),
                relevance_score=product_data.get("combined_score"),
                similarity_score=product_data.get("semantic_score")
            ))

        return SearchResponse(
            data=products,
            total=search_result["total"],
            took=search_result.get("took", 0),
            aggregations=search_result.get("aggregations")
        )

    except Exception as e:
        logger.error(f"Error searching products: {e}")
        raise HTTPException(status_code=500, detail="Error searching products")


@router.get("/{product_id}/similar", response_model=SearchResponse)
async def get_similar_products(
        product_id: int,
        limit: int = Query(10, ge=1, le=50,
                           description="Number of similar products to return")
):
    """Get products similar to a specific product"""
    try:
        # Get the target product
        target_product = await postgres.get_product(product_id)
        if not target_product:
            raise HTTPException(status_code=404, detail="Product not found")

        # Generate product embedding
        product_embedding = await embedding_service.encode_product({
            "id": target_product.id,
            "name": target_product.name,
            "description": target_product.description,
            "brand": target_product.brand,
            "category_name": target_product.category.name if target_product.category else None,
            "attributes": target_product.attributes,
            "tags": target_product.tags
        })

        # Find similar products
        similar_products = await faiss.search_similar_products(
            product_embedding,
            k=limit + 1,  # +1 to account for the product itself
            exclude_ids=[product_id]
        )

        # Get product details and format results
        products = []
        for similar_product_id, similarity_score in similar_products:
            product = await postgres.get_product(similar_product_id)
            if product and product.is_active:
                products.append(ProductSearchResult(
                    id=product.id,
                    name=product.name,
                    description=product.description,
                    price=product.price,
                    brand=product.brand,
                    category=product.category.name if product.category else None,
                    average_rating=product.average_rating,
                    total_ratings=product.total_ratings,
                    image_urls=product.image_urls,
                    similarity_score=similarity_score
                ))

        return SearchResponse(
            data=products[:limit],
            total=len(products),
            took=0
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting similar products for {product_id}: {e}")
        raise HTTPException(status_code=500,
                            detail="Error getting similar products")


@router.get("/suggestions/{query}")
async def get_product_suggestions(
        query: str,
        limit: int = Query(10, ge=1, le=20,
                           description="Number of suggestions to return")
):
    """Get autocomplete suggestions for product search"""
    try:
        suggestions = await elasticsearch.get_product_suggestions(query, limit)

        return {
            "suggestions": suggestions,
            "query": query,
            "total": len(suggestions)
        }

    except Exception as e:
        logger.error(f"Error getting product suggestions for '{query}': {e}")
        raise HTTPException(status_code=500,
                            detail="Error getting product suggestions")


async def _hybrid_search(query: str, filters: dict, sort_by: str, limit: int,
                         offset: int):
    """Perform hybrid search combining keyword and semantic search"""
    try:
        # Perform keyword search
        keyword_results = await elasticsearch.search_products(
            query=query,
            filters=filters,
            sort_by=sort_by,
            size=limit * 2,  # Get more results for combination
            from_=offset
        )

        # Perform semantic search
        query_embedding = await embedding_service.encode_search_query(query)
        similar_products = await faiss.search_similar_products(
            query_embedding,
            k=limit * 2
        )

        # Combine results
        combined_results = await _combine_search_results(
            keyword_results["products"],
            similar_products,
            semantic_weight=0.6,
            limit=limit
        )

        return {
            "products": combined_results,
            "total": len(combined_results),
            "aggregations": keyword_results.get("aggregations", {}),
            "took": keyword_results.get("took", 0)
        }

    except Exception as e:
        logger.error(f"Error in hybrid search: {e}")
        return {"products": [], "total": 0, "aggregations": {}, "took": 0}


async def _combine_search_results(keyword_results: list,
                                  semantic_results: list,
                                  semantic_weight: float, limit: int):
    """Combine keyword and semantic search results"""
    try:
        # Create score maps
        keyword_scores = {product["id"]: idx for idx, product in
                          enumerate(keyword_results)}
        semantic_scores = {product_id: similarity for product_id, similarity in
                           semantic_results}

        # Get all unique product IDs
        all_product_ids = set(keyword_scores.keys()) | set(
            semantic_scores.keys())

        # Calculate combined scores
        combined_products = []
        for product_id in all_product_ids:
            # Get product details
            product = await postgres.get_product(product_id)
            if not product or not product.is_active:
                continue

            # Calculate combined score
            keyword_score = 1.0 - (keyword_scores.get(product_id,
                                                      len(keyword_results)) / len(
                keyword_results))
            semantic_score = semantic_scores.get(product_id, 0.0)

            combined_score = (
                                         1 - semantic_weight) * keyword_score + semantic_weight * semantic_score

            combined_products.append({
                "id": product.id,
                "name": product.name,
                "description": product.description,
                "price": product.price,
                "brand": product.brand,
                "category": {
                    "name": product.category.name} if product.category else None,
                "average_rating": product.average_rating,
                "total_ratings": product.total_ratings,
                "image_urls": product.image_urls,
                "combined_score": combined_score,
                "keyword_score": keyword_score,
                "semantic_score": semantic_score
            })

        # Sort by combined score and return top results
        combined_products.sort(key=lambda x: x["combined_score"], reverse=True)
        return combined_products[:limit]

    except Exception as e:
        logger.error(f"Error combining search results: {e}")
        return []