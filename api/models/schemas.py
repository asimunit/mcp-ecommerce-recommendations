from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from enum import Enum

# Enums
class InteractionType(str, Enum):
    VIEW = "view"
    CLICK = "click"
    CART_ADD = "cart_add"
    WISHLIST_ADD = "wishlist_add"
    PURCHASE = "purchase"

class SortBy(str, Enum):
    SCORE = "_score"
    PRICE_ASC = "price_asc"
    PRICE_DESC = "price_desc"
    RATING = "rating"
    NEWEST = "newest"
    POPULAR = "popular"

class RecommendationType(str, Enum):
    PERSONALIZED = "personalized"
    SIMILAR = "similar"
    COLLABORATIVE = "collaborative"
    TRENDING = "trending"
    HYBRID = "hybrid"

# Base Models
class BaseResponse(BaseModel):
    success: bool = True
    message: str = "Operation successful"
    timestamp: datetime = Field(default_factory=datetime.now)

# User Schemas
class UserBase(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    age: Optional[int] = Field(None, ge=13, le=120)
    gender: Optional[str] = Field(None, max_length=10)
    location: Optional[str] = Field(None, max_length=200)

class UserCreate(UserBase):
    preferences: Optional[Dict[str, Any]] = None

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    age: Optional[int] = Field(None, ge=13, le=120)
    gender: Optional[str] = Field(None, max_length=10)
    location: Optional[str] = Field(None, max_length=200)
    preferences: Optional[Dict[str, Any]] = None

class User(UserBase):
    id: int
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]
    preferences: Optional[Dict[str, Any]]

    class Config:
        from_attributes = True

class UserResponse(BaseResponse):
    data: User

class UsersResponse(BaseResponse):
    data: List[User]
    total: int

# Product Schemas
class ProductBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    price: float = Field(..., gt=0)
    original_price: Optional[float] = Field(None, gt=0)
    category_id: int
    brand: Optional[str] = Field(None, max_length=100)
    sku: Optional[str] = Field(None, max_length=100)
    stock_quantity: int = Field(default=0, ge=0)
    attributes: Optional[Dict[str, Any]] = None
    image_urls: Optional[List[str]] = None
    tags: Optional[List[str]] = None

class ProductCreate(ProductBase):
    pass

class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    price: Optional[float] = Field(None, gt=0)
    original_price: Optional[float] = Field(None, gt=0)
    category_id: Optional[int] = None
    brand: Optional[str] = Field(None, max_length=100)
    sku: Optional[str] = Field(None, max_length=100)
    stock_quantity: Optional[int] = Field(None, ge=0)
    is_active: Optional[bool] = None
    attributes: Optional[Dict[str, Any]] = None
    image_urls: Optional[List[str]] = None
    tags: Optional[List[str]] = None

class Product(ProductBase):
    id: int
    is_active: bool
    average_rating: float
    total_ratings: int
    created_at: datetime
    updated_at: Optional[datetime]
    category: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True

class ProductResponse(BaseResponse):
    data: Product

class ProductsResponse(BaseResponse):
    data: List[Product]
    total: int

# Search Schemas
class PriceRange(BaseModel):
    min: Optional[float] = Field(None, ge=0)
    max: Optional[float] = Field(None, ge=0)

class SearchFilters(BaseModel):
    category_id: Optional[int] = None
    brand: Optional[str] = None
    price_range: Optional[PriceRange] = None
    rating_min: Optional[float] = Field(None, ge=0, le=5)
    in_stock: Optional[bool] = None

class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    filters: Optional[SearchFilters] = None
    sort_by: SortBy = SortBy.SCORE
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
    use_semantic_search: bool = True

class ProductSearchResult(BaseModel):
    id: int
    name: str
    description: Optional[str]
    price: float
    brand: Optional[str]
    category: Optional[str]
    average_rating: float
    total_ratings: int
    image_urls: Optional[List[str]]
    relevance_score: Optional[float]
    similarity_score: Optional[float]

class SearchResponse(BaseResponse):
    data: List[ProductSearchResult]
    total: int
    took: int
    aggregations: Optional[Dict[str, Any]]

# Recommendation Schemas
class RecommendationRequest(BaseModel):
    user_id: Optional[int] = None
    product_id: Optional[int] = None
    recommendation_type: RecommendationType = RecommendationType.PERSONALIZED
    num_recommendations: int = Field(default=10, ge=1, le=50)
    exclude_purchased: bool = True

class RecommendationItem(BaseModel):
    product_id: int
    name: str
    description: Optional[str]
    price: float
    brand: Optional[str]
    category: Optional[str]
    average_rating: float
    total_ratings: int
    image_urls: Optional[List[str]]
    recommendation_score: Optional[float]
    similarity_score: Optional[float] = None  # <-- Make it optional
    reason: Optional[str]

class RecommendationResponse(BaseResponse):
    data: List[RecommendationItem]
    recommendation_type: RecommendationType
    user_id: Optional[int]
    generated_at: datetime = Field(default_factory=datetime.now)

# Interaction Schemas
class InteractionCreate(BaseModel):
    user_id: int
    product_id: int
    interaction_type: InteractionType
    session_id: Optional[str] = None
    extra_data: Optional[Dict[str, Any]] = None

class Interaction(BaseModel):
    id: int
    user_id: int
    product_id: int
    interaction_type: InteractionType
    timestamp: datetime
    session_id: Optional[str]
    extra_data: Optional[Dict[str, Any]]

    class Config:
        from_attributes = True

class InteractionResponse(BaseResponse):
    data: Interaction

class InteractionsResponse(BaseResponse):
    data: List[Interaction]
    total: int

# Purchase Schemas
class PurchaseCreate(BaseModel):
    user_id: int
    product_id: int
    quantity: int = Field(..., ge=1)
    price_paid: float = Field(..., gt=0)
    order_id: Optional[str] = None

class Purchase(BaseModel):
    id: int
    user_id: int
    product_id: int
    quantity: int
    price_paid: float
    purchase_date: datetime
    order_id: Optional[str]
    product: Optional[Dict[str, Any]]

    class Config:
        from_attributes = True

class PurchaseResponse(BaseResponse):
    data: Purchase

class PurchasesResponse(BaseResponse):
    data: List[Purchase]
    total: int

# Rating Schemas
class RatingCreate(BaseModel):
    user_id: int
    product_id: int
    rating: float = Field(..., ge=1, le=5)
    review: Optional[str] = Field(None, max_length=2000)

class Rating(BaseModel):
    id: int
    user_id: int
    product_id: int
    rating: float
    review: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

class RatingResponse(BaseResponse):
    data: Rating

class RatingsResponse(BaseResponse):
    data: List[Rating]
    average_rating: float
    total_ratings: int

# Analytics Schemas
class UserAnalytics(BaseModel):
    user_id: int
    total_purchases: int
    total_spent: float
    average_order_value: float
    favorite_categories: List[Dict[str, Any]]
    favorite_brands: List[Dict[str, Any]]
    interaction_stats: Dict[str, int]
    last_activity: Optional[datetime]

class ProductAnalytics(BaseModel):
    product_id: int
    total_views: int
    total_purchases: int
    conversion_rate: float
    average_rating: float
    total_ratings: int
    revenue: float

class AnalyticsResponse(BaseResponse):
    data: Union[UserAnalytics, ProductAnalytics, Dict[str, Any]]

# Preference Schemas
class UserPreferences(BaseModel):
    preferred_categories: Optional[List[str]] = None
    preferred_brands: Optional[List[str]] = None
    price_range: Optional[str] = Field(None, pattern="^(budget|mid-range|premium)$")
    style_preferences: Optional[List[str]] = None
    notification_preferences: Optional[Dict[str, bool]] = None

class PreferencesUpdate(BaseModel):
    preferences: UserPreferences

class PreferencesResponse(BaseResponse):
    data: UserPreferences

# Health Check Schema
class HealthCheck(BaseModel):
    status: str = "healthy"
    timestamp: datetime = Field(default_factory=datetime.now)
    version: str
    services: Dict[str, str]  # service_name -> status

# Error Schemas
class ErrorDetail(BaseModel):
    field: Optional[str] = None
    message: str
    code: Optional[str] = None

class ErrorResponse(BaseModel):
    success: bool = False
    message: str
    timestamp: datetime = Field(default_factory=datetime.now)
    errors: Optional[List[ErrorDetail]] = None