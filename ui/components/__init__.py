"""
UI components package.
Contains reusable UI components for the Streamlit application.
"""

from .ui_components import (
    display_product_card,
    display_user_card,
    display_recommendation_card,
    create_metrics_dashboard,
    create_search_filters,
    create_sales_chart,
    create_category_pie_chart,
    create_rating_distribution,
    create_user_activity_heatmap,
    display_product_comparison,
    create_recommendation_explanation,
    display_error_message,
    display_success_message
)

__all__ = [
    "display_product_card",
    "display_user_card",
    "display_recommendation_card",
    "create_metrics_dashboard",
    "create_search_filters",
    "create_sales_chart",
    "create_category_pie_chart",
    "create_rating_distribution",
    "create_user_activity_heatmap",
    "display_product_comparison",
    "create_recommendation_explanation",
    "display_error_message",
    "display_success_message"
]