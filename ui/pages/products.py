import streamlit as st
import asyncio
import httpx
import pandas as pd
from typing import Dict, Any, List

from config.settings import settings

# API base URL
API_BASE_URL = f"http://{settings.api_host}:{settings.api_port}"


async def search_products_api(search_data: Dict[str, Any]) -> Dict[str, Any]:
    """Search products via API"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(f"{API_BASE_URL}/products/search",
                                         json=search_data)
            if response.status_code == 200:
                return response.json()
            else:
                st.error(f"API Error: {response.status_code}")
                return {}
    except Exception as e:
        st.error(f"Connection error: {e}")
        return {}


async def get_product_suggestions_api(query: str) -> List[str]:
    """Get product suggestions via API"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{API_BASE_URL}/products/suggestions/{query}")
            if response.status_code == 200:
                data = response.json()
                return data.get("suggestions", [])
            else:
                return []
    except Exception as e:
        return []


def show_products_page():
    """Main products page"""
    st.title("🛍️ Product Catalog & Search")
    st.markdown("---")

    # Search section
    with st.container():
        st.header("🔍 Product Search")

        # Main search form
        with st.form("product_search_form"):
            col1, col2 = st.columns([4, 1])

            with col1:
                search_query = st.text_input(
                    "Search products:",
                    placeholder="Enter product name, brand, or description...",
                    help="Try searching for 'smartphone', 'nike shoes', or 'coffee maker'"
                )

            with col2:
                st.write("")  # Spacing
                search_button = st.form_submit_button("🔍 Search",
                                                      use_container_width=True)

        # Advanced filters
        with st.expander("⚙️ Advanced Filters", expanded=False):
            col1, col2, col3 = st.columns(3)

            with col1:
                st.subheader("Category & Brand")
                category_filter = st.selectbox(
                    "Category:",
                    ["All Categories", "Electronics", "Clothing", "Books",
                     "Home & Garden", "Sports & Outdoors", "Health & Beauty"]
                )
                brand_filter = st.text_input("Brand:",
                                             placeholder="Enter brand name...")

            with col2:
                st.subheader("Price Range")
                price_min = st.number_input("Minimum Price ($):",
                                            min_value=0.0, value=0.0,
                                            step=10.0)
                price_max = st.number_input("Maximum Price ($):",
                                            min_value=0.0, value=1000.0,
                                            step=10.0)

            with col3:
                st.subheader("Quality & Availability")
                min_rating = st.slider("Minimum Rating:", 0.0, 5.0, 0.0, 0.5)
                in_stock_only = st.checkbox("In Stock Only", value=True)

                search_type = st.selectbox(
                    "Search Type:",
                    ["Hybrid (Recommended)", "Keyword Only", "Semantic Only"],
                    help="Hybrid combines keyword and semantic search for best results"
                )

    # Search suggestions
    if search_query and len(search_query) > 2:
        with st.container():
            st.subheader("💡 Search Suggestions")
            suggestions = asyncio.run(
                get_product_suggestions_api(search_query))

            if suggestions:
                suggestion_cols = st.columns(min(len(suggestions), 5))
                for i, suggestion in enumerate(suggestions[:5]):
                    with suggestion_cols[i]:
                        if st.button(f"🔍 {suggestion}", key=f"suggestion_{i}"):
                            st.session_state.search_query = suggestion
                            st.experimental_rerun()

    # Execute search
    if search_button and search_query:
        st.markdown("---")
        st.header(f"🎯 Search Results for '{search_query}'")

        # Prepare search data
        search_data = {
            "query": search_query,
            "filters": {},
            "use_semantic_search": search_type != "Keyword Only",
            "limit": 20
        }

        # Add filters
        if category_filter != "All Categories":
            search_data["filters"]["category"] = category_filter

        if brand_filter:
            search_data["filters"]["brand"] = brand_filter

        if price_min > 0 or price_max < 1000:
            search_data["filters"]["price_range"] = {"min": price_min,
                                                     "max": price_max}

        if min_rating > 0:
            search_data["filters"]["rating_min"] = min_rating

        if in_stock_only:
            search_data["filters"]["in_stock"] = True

        # Perform search
        with st.spinner("Searching products..."):
            results = asyncio.run(search_products_api(search_data))

        if results and results.get("data"):
            products = results["data"]
            total_found = results.get("total", len(products))
            search_time = results.get("took", 0)

            # Search summary
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Products Found", total_found)
            with col2:
                st.metric("Search Time", f"{search_time}ms")
            with col3:
                st.metric("Showing", len(products))

            # Sort options
            sort_col1, sort_col2 = st.columns([3, 1])
            with sort_col2:
                sort_option = st.selectbox(
                    "Sort by:",
                    ["Relevance", "Price (Low to High)", "Price (High to Low)",
                     "Rating", "Newest"],
                    key="sort_products"
                )

            # Display products
            st.subheader("📦 Products")

            for i, product in enumerate(products):
                with st.container():
                    col1, col2, col3, col4 = st.columns([1, 3, 2, 1])

                    with col1:
                        # Product image placeholder
                        image_urls = product.get("image_urls", [])
                        if image_urls and image_urls[0]:
                            st.image(image_urls[0], width=100)
                        else:
                            st.image(
                                "https://via.placeholder.com/100x100?text=No+Image",
                                width=100)

                    with col2:
                        # Product details
                        st.markdown(f"### {product['name']}")

                        if product.get("description"):
                            description = product["description"]
                            if len(description) > 150:
                                description = description[:150] + "..."
                            st.write(description)

                        # Brand and category
                        details = []
                        if product.get("brand"):
                            details.append(f"🏷️ **{product['brand']}**")
                        if product.get("category"):
                            details.append(f"📂 {product['category']}")

                        if details:
                            st.write(" | ".join(details))

                    with col3:
                        # Price and rating
                        st.markdown(f"### 💰 ${product['price']:.2f}")

                        rating = product.get("average_rating", 0)
                        total_ratings = product.get("total_ratings", 0)

                        if rating > 0:
                            stars = "⭐" * int(rating)
                            if rating % 1 >= 0.5:
                                stars += "⭐"
                            st.write(f"{stars}")
                            st.write(
                                f"{rating:.1f}/5.0 ({total_ratings} reviews)")
                        else:
                            st.write("No ratings yet")

                        # Relevance score (if available)
                        if product.get("relevance_score"):
                            st.progress(product["relevance_score"])
                            st.caption(
                                f"Relevance: {product['relevance_score']:.3f}")

                    with col4:
                        # Action buttons
                        if st.button("👁️ View", key=f"view_product_{i}"):
                            st.session_state[
                                f"selected_product_{product['id']}"] = product
                            with st.expander(f"📋 {product['name']} Details",
                                             expanded=True):
                                display_product_details(product)

                        if st.button("🛒 Cart", key=f"cart_product_{i}"):
                            st.success(f"Added {product['name']} to cart!")

                        if st.button("❤️ Save", key=f"save_product_{i}"):
                            st.success(f"Saved {product['name']} to wishlist!")

                    st.markdown("---")

            # Pagination (if needed)
            if total_found > len(products):
                st.info(
                    f"Showing {len(products)} of {total_found} products. Use filters to narrow down results.")

        else:
            st.warning("No products found matching your search criteria.")
            st.info("💡 Try:")
            st.write("- Using different keywords")
            st.write("- Removing some filters")
            st.write("- Checking spelling")

    # Featured products section (when no search)
    if not search_query:
        st.markdown("---")
        show_featured_products()


def display_product_details(product: Dict[str, Any]):
    """Display detailed product information"""
    col1, col2 = st.columns(2)

    with col1:
        st.write("**Product Information:**")
        st.write(f"• **SKU:** {product.get('sku', 'N/A')}")
        st.write(f"• **Stock:** {product.get('stock_quantity', 0)} units")
        st.write(
            f"• **Status:** {'✅ Active' if product.get('is_active', True) else '❌ Inactive'}")

        if product.get("tags"):
            st.write("**Tags:**")
            tags_text = ", ".join(product["tags"])
            st.write(tags_text)

    with col2:
        if product.get("attributes"):
            st.write("**Attributes:**")
            for key, value in product["attributes"].items():
                st.write(f"• **{key.title()}:** {value}")

    # Full description
    if product.get("description"):
        st.write("**Full Description:**")
        st.write(product["description"])


def show_featured_products():
    """Show featured/popular products"""
    st.header("🌟 Featured Products")

    # Sample featured products (in real app, fetch from API)
    featured_products = [
        {
            "id": 1,
            "name": "iPhone 14 Pro",
            "price": 999.99,
            "rating": 4.8,
            "total_ratings": 1247,
            "brand": "Apple",
            "category": "Smartphones",
            "description": "Latest Apple smartphone with advanced camera system"
        },
        {
            "id": 2,
            "name": "Nike Air Max 270",
            "price": 129.99,
            "rating": 4.6,
            "total_ratings": 892,
            "brand": "Nike",
            "category": "Shoes",
            "description": "Comfortable running shoes with Max Air cushioning"
        },
        {
            "id": 3,
            "name": "MacBook Pro 16\"",
            "price": 2499.99,
            "rating": 4.9,
            "total_ratings": 456,
            "brand": "Apple",
            "category": "Laptops",
            "description": "Professional laptop with M2 Pro chip"
        }
    ]

    cols = st.columns(3)

    for i, product in enumerate(featured_products):
        with cols[i]:
            st.image(
                "https://via.placeholder.com/200x150?text=Featured+Product",
                width=200)
            st.markdown(f"### {product['name']}")
            st.write(f"💰 **${product['price']:.2f}**")

            rating = product["rating"]
            stars = "⭐" * int(rating)
            st.write(
                f"{stars} {rating}/5.0 ({product['total_ratings']} reviews)")

            st.write(f"🏷️ {product['brand']} | 📂 {product['category']}")

            if st.button(f"View Details", key=f"featured_{i}"):
                with st.expander(f"📋 {product['name']} Details",
                                 expanded=True):
                    st.write(product["description"])
                    st.write(f"**Brand:** {product['brand']}")
                    st.write(f"**Category:** {product['category']}")


if __name__ == "__main__":
    show_products_page()