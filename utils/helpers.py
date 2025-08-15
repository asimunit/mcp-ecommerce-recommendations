import re
import hashlib
import secrets
import string
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import json
from urllib.parse import urlparse


def generate_session_id() -> str:
    """Generate a secure session ID"""
    return secrets.token_urlsafe(32)


def generate_order_id() -> str:
    """Generate a unique order ID"""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    random_suffix = secrets.token_hex(4).upper()
    return f"ORD-{timestamp}-{random_suffix}"


def hash_password(password: str) -> str:
    """Hash a password using SHA256"""
    return hashlib.sha256(password.encode()).hexdigest()


def validate_email(email: str) -> bool:
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_url(url: str) -> bool:
    """Validate URL format"""
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except Exception:
        return False


def clean_text(text: str) -> str:
    """Clean and normalize text"""
    if not text:
        return ""

    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)

    # Remove special characters but keep basic punctuation
    text = re.sub(r'[^\w\s\-.,!?()"]', '', text)

    return text.strip()


def truncate_text(text: str, max_length: int = 100,
                  suffix: str = "...") -> str:
    """Truncate text to specified length"""
    if not text or len(text) <= max_length:
        return text

    return text[:max_length - len(suffix)] + suffix


def format_price(price: float) -> str:
    """Format price for display"""
    return f"${price:.2f}"


def calculate_discount_percentage(original_price: float,
                                  sale_price: float) -> float:
    """Calculate discount percentage"""
    if original_price <= 0:
        return 0.0

    discount = ((original_price - sale_price) / original_price) * 100
    return round(discount, 2)


def parse_price_range(price_range_str: str) -> Dict[str, Optional[float]]:
    """Parse price range string into min/max values"""
    if not price_range_str:
        return {"min": None, "max": None}

    # Handle formats like "10-50", "10+", "-50", "under 50", "over 100"
    price_range_str = price_range_str.lower().strip()

    # Pattern for "min-max"
    range_match = re.match(r'(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)',
                           price_range_str)
    if range_match:
        return {
            "min": float(range_match.group(1)),
            "max": float(range_match.group(2))
        }

    # Pattern for "min+"
    min_match = re.match(r'(\d+(?:\.\d+)?)\s*\+', price_range_str)
    if min_match:
        return {"min": float(min_match.group(1)), "max": None}

    # Pattern for "-max" or "under max"
    max_match = re.match(r'(?:under\s+|-)(\d+(?:\.\d+)?)', price_range_str)
    if max_match:
        return {"min": None, "max": float(max_match.group(1))}

    # Pattern for "over min"
    over_match = re.match(r'over\s+(\d+(?:\.\d+)?)', price_range_str)
    if over_match:
        return {"min": float(over_match.group(1)), "max": None}

    return {"min": None, "max": None}


def normalize_category_name(category: str) -> str:
    """Normalize category name for consistency"""
    if not category:
        return ""

    # Convert to title case and clean
    category = category.strip().title()

    # Replace common variations
    replacements = {
        "Tshirt": "T-Shirt",
        "Tshirts": "T-Shirts",
        "Cellphone": "Cell Phone",
        "Smartphone": "Smart Phone",
        "Headphone": "Headphones",
        "Earphone": "Earphones"
    }

    for old, new in replacements.items():
        category = category.replace(old, new)

    return category


def extract_keywords(text: str, min_length: int = 3) -> List[str]:
    """Extract keywords from text"""
    if not text:
        return []

    # Clean and split text
    text = clean_text(text.lower())
    words = re.findall(r'\b\w+\b', text)

    # Filter by length and remove common stop words
    stop_words = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have',
        'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should',
        'this', 'that', 'these', 'those', 'it', 'its', 'they', 'them', 'their'
    }

    keywords = []
    for word in words:
        if len(word) >= min_length and word not in stop_words:
            keywords.append(word)

    return list(set(keywords))  # Remove duplicates


def calculate_similarity_score(keywords1: List[str],
                               keywords2: List[str]) -> float:
    """Calculate similarity score between two keyword lists"""
    if not keywords1 or not keywords2:
        return 0.0

    set1 = set(keywords1)
    set2 = set(keywords2)

    intersection = len(set1.intersection(set2))
    union = len(set1.union(set2))

    return intersection / union if union > 0 else 0.0


def format_time_ago(timestamp: datetime) -> str:
    """Format timestamp as human-readable time ago"""
    now = datetime.now()

    if timestamp.tzinfo:
        from datetime import timezone
        now = now.replace(tzinfo=timezone.utc)

    delta = now - timestamp

    if delta.days > 365:
        years = delta.days // 365
        return f"{years} year{'s' if years != 1 else ''} ago"
    elif delta.days > 30:
        months = delta.days // 30
        return f"{months} month{'s' if months != 1 else ''} ago"
    elif delta.days > 0:
        return f"{delta.days} day{'s' if delta.days != 1 else ''} ago"
    elif delta.seconds > 3600:
        hours = delta.seconds // 3600
        return f"{hours} hour{'s' if hours != 1 else ''} ago"
    elif delta.seconds > 60:
        minutes = delta.seconds // 60
        return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
    else:
        return "Just now"


def safe_json_loads(json_str: str, default: Any = None) -> Any:
    """Safely parse JSON string"""
    try:
        return json.loads(json_str)
    except (json.JSONDecodeError, TypeError):
        return default


def safe_json_dumps(obj: Any, default: str = "{}") -> str:
    """Safely serialize object to JSON"""
    try:
        return json.dumps(obj, default=str)
    except (TypeError, ValueError):
        return default


def batch_list(items: List[Any], batch_size: int) -> List[List[Any]]:
    """Split list into batches"""
    for i in range(0, len(items), batch_size):
        yield items[i:i + batch_size]


def flatten_dict(d: Dict[str, Any], parent_key: str = '', sep: str = '.') -> \
Dict[str, Any]:
    """Flatten nested dictionary"""
    items = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        else:
            items.append((new_key, v))
    return dict(items)


def generate_slug(text: str) -> str:
    """Generate URL-friendly slug from text"""
    if not text:
        return ""

    # Convert to lowercase and replace spaces/special chars with hyphens
    slug = re.sub(r'[^\w\s-]', '', text.lower())
    slug = re.sub(r'[-\s]+', '-', slug)

    return slug.strip('-')


def calculate_rating_distribution(ratings: List[float]) -> Dict[int, int]:
    """Calculate rating distribution (1-5 stars)"""
    distribution = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}

    for rating in ratings:
        star_rating = int(round(rating))
        if 1 <= star_rating <= 5:
            distribution[star_rating] += 1

    return distribution


def format_number(number: float, compact: bool = False) -> str:
    """Format number for display"""
    if not compact:
        return f"{number:,.2f}".rstrip('0').rstrip('.')

    # Compact format (1K, 1M, etc.)
    if number >= 1_000_000:
        return f"{number / 1_000_000:.1f}M"
    elif number >= 1_000:
        return f"{number / 1_000:.1f}K"
    else:
        return str(int(number))


def validate_product_data(product_data: Dict[str, Any]) -> List[str]:
    """Validate product data and return list of errors"""
    errors = []

    # Required fields
    required_fields = ['name', 'price', 'category_id']
    for field in required_fields:
        if not product_data.get(field):
            errors.append(f"Missing required field: {field}")

    # Price validation
    if 'price' in product_data:
        try:
            price = float(product_data['price'])
            if price < 0:
                errors.append("Price must be non-negative")
        except (ValueError, TypeError):
            errors.append("Price must be a valid number")

    # Name length validation
    if 'name' in product_data:
        name = product_data['name']
        if len(name) > 255:
            errors.append("Product name too long (max 255 characters)")
        if len(name) < 1:
            errors.append("Product name cannot be empty")

    # SKU validation
    if 'sku' in product_data and product_data['sku']:
        sku = product_data['sku']
        if not re.match(r'^[A-Za-z0-9\-_]+$', sku):
            errors.append(
                "SKU can only contain letters, numbers, hyphens, and underscores")

    # Image URLs validation
    if 'image_urls' in product_data and product_data['image_urls']:
        for url in product_data['image_urls']:
            if not validate_url(url):
                errors.append(f"Invalid image URL: {url}")

    return errors


def validate_user_data(user_data: Dict[str, Any]) -> List[str]:
    """Validate user data and return list of errors"""
    errors = []

    # Required fields
    required_fields = ['email', 'username', 'first_name', 'last_name']
    for field in required_fields:
        if not user_data.get(field):
            errors.append(f"Missing required field: {field}")

    # Email validation
    if 'email' in user_data and not validate_email(user_data['email']):
        errors.append("Invalid email format")

    # Username validation
    if 'username' in user_data:
        username = user_data['username']
        if len(username) < 3:
            errors.append("Username must be at least 3 characters long")
        if len(username) > 50:
            errors.append("Username too long (max 50 characters)")
        if not re.match(r'^[A-Za-z0-9_]+$', username):
            errors.append(
                "Username can only contain letters, numbers, and underscores")

    # Age validation
    if 'age' in user_data and user_data['age'] is not None:
        try:
            age = int(user_data['age'])
            if age < 13 or age > 120:
                errors.append("Age must be between 13 and 120")
        except (ValueError, TypeError):
            errors.append("Age must be a valid number")

    return errors