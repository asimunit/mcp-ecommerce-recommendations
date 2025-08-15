"""
Utilities package.
Contains helper functions, logging setup, and common utilities.
"""

from .logger import logger
from .helpers import (
    generate_session_id,
    generate_order_id,
    hash_password,
    validate_email,
    validate_url,
    clean_text,
    truncate_text,
    format_price,
    calculate_discount_percentage,
    parse_price_range,
    normalize_category_name,
    extract_keywords,
    calculate_similarity_score,
    format_time_ago,
    safe_json_loads,
    safe_json_dumps,
    batch_list,
    flatten_dict,
    generate_slug,
    calculate_rating_distribution,
    format_number,
    validate_product_data,
    validate_user_data
)

__all__ = [
    # Logger
    "logger",

    # ID and security helpers
    "generate_session_id",
    "generate_order_id",
    "hash_password",

    # Validation helpers
    "validate_email",
    "validate_url",
    "validate_product_data",
    "validate_user_data",

    # Text processing helpers
    "clean_text",
    "truncate_text",
    "normalize_category_name",
    "extract_keywords",
    "calculate_similarity_score",
    "generate_slug",

    # Formatting helpers
    "format_price",
    "calculate_discount_percentage",
    "parse_price_range",
    "format_time_ago",
    "format_number",
    "calculate_rating_distribution",

    # Data helpers
    "safe_json_loads",
    "safe_json_dumps",
    "batch_list",
    "flatten_dict"
]