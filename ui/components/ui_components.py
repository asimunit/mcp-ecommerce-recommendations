import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, Any, List, Optional
import pandas as pd
from datetime import datetime


def display_product_card(product: Dict[str, Any],
                         show_actions: bool = True) -> None:
    """Display a product card with details and actions"""
    with st.container():
        col1, col2, col3 = st.columns([1, 3, 1])

        with col1:
            # Product image placeholder
            image_url = product.get('image_urls', [None])[0] if product.get(
                'image_urls') else None
            if image_url:
                st.image(image_url, width=120)
            else:
                st.image("https://via.placeholder.com/120x120?text=No+Image",
                         width=120)

        with col2:
            # Product details
            st.subheader(product.get('name', 'Unknown Product'))

            if product.get('description'):
                description = product['description']
                if len(description) > 150:
                    description = description[:150] + "..."
                st.write(description)

            # Product metadata
            col_price, col_rating, col_brand = st.columns(3)

            with col_price:
                price = product.get('price', 0)
                original_price = product.get('original_price')
                if original_price and original_price > price:
                    st.markdown(
                        f"💰 **${price:.2f}** ~~${original_price:.2f}~~")
                else:
                    st.markdown(f"💰 **${price:.2f}**")

            with col_rating:
                rating = product.get('average_rating', 0)
                total_ratings = product.get('total_ratings', 0)
                if rating > 0:
                    stars = "⭐" * int(rating)
                    st.write(f"{stars} {rating:.1f} ({total_ratings})")
                else:
                    st.write("No ratings yet")

            with col_brand:
                if product.get('brand'):
                    st.write(f"🏷️ {product['brand']}")
                if product.get('category'):
                    category_name = product['category']['name'] if isinstance(
                        product['category'], dict) else product['category']
                    st.write(f"📂 {category_name}")

        with col3:
            if show_actions:
                if st.button("👁️ View",
                             key=f"view_{product.get('id', 'unknown')}"):
                    st.session_state[f"selected_product"] = product

                if st.button("🛒 Add to Cart",
                             key=f"cart_{product.get('id', 'unknown')}"):
                    st.success("Added to cart!")

                if st.button("❤️ Wishlist",
                             key=f"wish_{product.get('id', 'unknown')}"):
                    st.success("Added to wishlist!")

        # Additional product info in expander
        with st.expander("📋 More Details"):
            col1, col2 = st.columns(2)

            with col1:
                st.write(f"**SKU:** {product.get('sku', 'N/A')}")
                st.write(
                    f"**Stock:** {product.get('stock_quantity', 0)} units")
                st.write(
                    f"**Active:** {'Yes' if product.get('is_active', True) else 'No'}")

            with col2:
                if product.get('attributes'):
                    st.write("**Attributes:**")
                    for key, value in product['attributes'].items():
                        st.write(f"• {key}: {value}")

                if product.get('tags'):
                    st.write("**Tags:**")
                    tags_str = ", ".join(product['tags'])
                    st.write(tags_str)


def display_user_card(user: Dict[str, Any],
                      show_analytics: bool = False) -> None:
    """Display a user card with profile information"""
    with st.container():
        col1, col2, col3 = st.columns([1, 3, 1])

        with col1:
            # User avatar placeholder
            st.image("https://via.placeholder.com/100x100?text=User",
                     width=100)

        with col2:
            # User details
            name = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip()
            st.subheader(name or user.get('username', 'Unknown User'))

            st.write(f"📧 {user.get('email', 'No email')}")
            st.write(f"👤 @{user.get('username', 'unknown')}")

            # User metadata
            col_age, col_location = st.columns(2)

            with col_age:
                if user.get('age'):
                    st.write(f"🎂 Age: {user['age']}")
                if user.get('gender'):
                    st.write(f"⚧️ Gender: {user['gender'].title()}")

            with col_location:
                if user.get('location'):
                    st.write(f"📍 {user['location']}")

                created_at = user.get('created_at')
                if created_at:
                    if isinstance(created_at, str):
                        created_at = datetime.fromisoformat(
                            created_at.replace('Z', '+00:00'))
                    st.write(f"📅 Joined: {created_at.strftime('%Y-%m-%d')}")

        with col3:
            status = "🟢 Active" if user.get('is_active',
                                            True) else "🔴 Inactive"
            st.write(status)

            if st.button("👁️ View Profile",
                         key=f"user_{user.get('id', 'unknown')}"):
                st.session_state[f"selected_user"] = user

        # User preferences
        if user.get('preferences'):
            with st.expander("🎯 Preferences"):
                prefs = user['preferences']

                if prefs.get('preferred_categories'):
                    st.write("**Preferred Categories:**")
                    st.write(", ".join(prefs['preferred_categories']))

                if prefs.get('preferred_brands'):
                    st.write("**Preferred Brands:**")
                    st.write(", ".join(prefs['preferred_brands']))

                if prefs.get('price_range'):
                    st.write(
                        f"**Price Range:** {prefs['price_range'].title()}")


def display_recommendation_card(recommendation: Dict[str, Any],
                                rank: int = None) -> None:
    """Display a recommendation card with reasoning"""
    with st.container():
        col1, col2, col3 = st.columns([1, 4, 1])

        with col1:
            if rank:
                st.markdown(f"### #{rank}")

            # Product image
            image_url = recommendation.get('image_urls', [None])[
                0] if recommendation.get('image_urls') else None
            if image_url:
                st.image(image_url, width=80)
            else:
                st.image("https://via.placeholder.com/80x80?text=Product",
                         width=80)

        with col2:
            # Recommendation details
            st.markdown(f"**{recommendation.get('name', 'Unknown Product')}**")

            # Price and rating
            col_price, col_rating = st.columns(2)
            with col_price:
                st.write(f"💰 ${recommendation.get('price', 0):.2f}")
            with col_rating:
                rating = recommendation.get('average_rating', 0)
                if rating > 0:
                    st.write(f"⭐ {rating:.1f}/5.0")

            # Recommendation reason
            if recommendation.get('reason'):
                st.info(f"💡 {recommendation['reason']}")

            # Recommendation scores
            scores_to_show = []
            if recommendation.get('recommendation_score'):
                scores_to_show.append(
                    f"Match: {recommendation['recommendation_score']:.3f}")
            if recommendation.get('similarity_score'):
                scores_to_show.append(
                    f"Similarity: {recommendation['similarity_score']:.3f}")

            if scores_to_show:
                st.caption(" | ".join(scores_to_show))

        with col3:
            if st.button("👁️ View",
                         key=f"rec_view_{recommendation.get('product_id', 'unknown')}"):
                st.session_state[f"selected_recommendation"] = recommendation


def create_metrics_dashboard(metrics: Dict[str, Any]) -> None:
    """Create a metrics dashboard with key KPIs"""
    st.subheader("📊 Key Metrics")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        total_products = metrics.get('total_products', 0)
        products_change = metrics.get('products_change', 0)
        st.metric(
            "Total Products",
            f"{total_products:,}",
            f"{products_change:+.1f}%" if products_change else None
        )

    with col2:
        active_users = metrics.get('active_users', 0)
        users_change = metrics.get('users_change', 0)
        st.metric(
            "Active Users",
            f"{active_users:,}",
            f"{users_change:+.1f}%" if users_change else None
        )

    with col3:
        total_orders = metrics.get('total_orders', 0)
        orders_change = metrics.get('orders_change', 0)
        st.metric(
            "Total Orders",
            f"{total_orders:,}",
            f"{orders_change:+.1f}%" if orders_change else None
        )

    with col4:
        revenue = metrics.get('revenue', 0)
        revenue_change = metrics.get('revenue_change', 0)
        st.metric(
            "Revenue",
            f"${revenue:,.2f}",
            f"{revenue_change:+.1f}%" if revenue_change else None
        )


def create_search_filters() -> Dict[str, Any]:
    """Create search filters UI and return filter values"""
    with st.expander("🎛️ Search Filters", expanded=False):
        col1, col2, col3 = st.columns(3)

        with col1:
            st.write("**Category & Brand**")
            category = st.selectbox("Category:",
                                    ["All", "Electronics", "Clothing", "Books",
                                     "Home & Garden", "Sports & Outdoors"])
            brand = st.text_input("Brand:", placeholder="Enter brand name...")

        with col2:
            st.write("**Price Range**")
            price_min = st.number_input("Min Price ($):", min_value=0.0,
                                        value=0.0, step=10.0)
            price_max = st.number_input("Max Price ($):", min_value=0.0,
                                        value=1000.0, step=10.0)

        with col3:
            st.write("**Rating & Stock**")
            min_rating = st.slider("Minimum Rating:", 0.0, 5.0, 0.0, 0.5)
            in_stock_only = st.checkbox("In Stock Only", value=True)
            on_sale_only = st.checkbox("On Sale Only", value=False)

    # Return filter values
    filters = {}

    if category != "All":
        filters["category"] = category

    if brand:
        filters["brand"] = brand

    if price_min > 0 or price_max < 1000:
        filters["price_range"] = {"min": price_min, "max": price_max}

    if min_rating > 0:
        filters["rating_min"] = min_rating

    if in_stock_only:
        filters["in_stock"] = True

    if on_sale_only:
        filters["on_sale"] = True

    return filters


def create_sales_chart(sales_data: List[Dict[str, Any]],
                       chart_type: str = "line") -> None:
    """Create sales visualization chart"""
    if not sales_data:
        st.warning("No sales data available")
        return

    df = pd.DataFrame(sales_data)

    if chart_type == "line":
        fig = px.line(df, x='date', y='sales', title="Sales Trend Over Time")
    elif chart_type == "bar":
        fig = px.bar(df, x='date', y='sales', title="Daily Sales")
    elif chart_type == "area":
        fig = px.area(df, x='date', y='sales', title="Sales Area Chart")
    else:
        fig = px.line(df, x='date', y='sales', title="Sales Data")

    fig.update_layout(
        xaxis_title="Date",
        yaxis_title="Sales ($)",
        hovermode="x unified"
    )

    st.plotly_chart(fig, use_container_width=True)


def create_category_pie_chart(category_data: List[Dict[str, Any]]) -> None:
    """Create category distribution pie chart"""
    if not category_data:
        st.warning("No category data available")
        return

    df = pd.DataFrame(category_data)

    fig = px.pie(
        df,
        values='sales',
        names='category',
        title="Sales by Category"
    )

    fig.update_traces(textposition='inside', textinfo='percent+label')

    st.plotly_chart(fig, use_container_width=True)


def create_rating_distribution(ratings: List[float]) -> None:
    """Create rating distribution chart"""
    if not ratings:
        st.warning("No rating data available")
        return

    # Count ratings by star level
    rating_counts = {i: 0 for i in range(1, 6)}
    for rating in ratings:
        star_rating = int(round(rating))
        if 1 <= star_rating <= 5:
            rating_counts[star_rating] += 1

    df = pd.DataFrame([
        {"Stars": f"{stars} ⭐", "Count": count}
        for stars, count in rating_counts.items()
    ])

    fig = px.bar(
        df,
        x='Stars',
        y='Count',
        title="Rating Distribution",
        color='Count',
        color_continuous_scale='Viridis'
    )

    st.plotly_chart(fig, use_container_width=True)


def create_user_activity_heatmap(
        activity_data: Dict[str, Dict[str, int]]) -> None:
    """Create user activity heatmap"""
    if not activity_data:
        st.warning("No activity data available")
        return

    # Convert activity data to matrix format
    hours = list(range(24))
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday',
            'Sunday']

    activity_matrix = []
    for day in days:
        day_activity = []
        for hour in hours:
            activity_count = activity_data.get(day, {}).get(str(hour), 0)
            day_activity.append(activity_count)
        activity_matrix.append(day_activity)

    fig = go.Figure(data=go.Heatmap(
        z=activity_matrix,
        x=[f"{h}:00" for h in hours],
        y=days,
        colorscale='Viridis',
        hoverongaps=False
    ))

    fig.update_layout(
        title="User Activity Heatmap",
        xaxis_title="Hour of Day",
        yaxis_title="Day of Week"
    )

    st.plotly_chart(fig, use_container_width=True)


def display_product_comparison(products: List[Dict[str, Any]]) -> None:
    """Display product comparison table"""
    if not products:
        st.warning("No products to compare")
        return

    st.subheader("🔍 Product Comparison")

    # Create comparison dataframe
    comparison_data = []
    for product in products:
        comparison_data.append({
            "Product": product.get('name', 'Unknown'),
            "Price": f"${product.get('price', 0):.2f}",
            "Rating": f"{product.get('average_rating', 0):.1f}/5.0",
            "Reviews": product.get('total_ratings', 0),
            "Brand": product.get('brand', 'N/A'),
            "Category": product.get('category', {}).get('name',
                                                        'N/A') if isinstance(
                product.get('category'), dict) else product.get('category',
                                                                'N/A'),
            "Stock": product.get('stock_quantity', 0)
        })

    df = pd.DataFrame(comparison_data)
    st.dataframe(df, use_container_width=True)


def create_recommendation_explanation(recommendation: Dict[str, Any],
                                      user: Dict[str, Any] = None) -> None:
    """Create detailed recommendation explanation"""
    st.subheader("💡 Why This Recommendation?")

    explanation_parts = []

    # Basic recommendation reason
    if recommendation.get('reason'):
        explanation_parts.append(
            f"🎯 **Primary Reason:** {recommendation['reason']}")

    # Score-based explanations
    if recommendation.get('similarity_score'):
        score = recommendation['similarity_score']
        if score > 0.8:
            explanation_parts.append(
                "🔥 **High Similarity:** This product is very similar to your interests")
        elif score > 0.6:
            explanation_parts.append(
                "✨ **Good Match:** This product matches well with your preferences")
        else:
            explanation_parts.append(
                "🤔 **Potential Interest:** This product might interest you")

    # User-specific explanations
    if user:
        if user.get('preferences'):
            prefs = user['preferences']
            product_category = recommendation.get('category')
            product_brand = recommendation.get('brand')

            if prefs.get('preferred_categories') and product_category in prefs[
                'preferred_categories']:
                explanation_parts.append(
                    f"📂 **Category Match:** You prefer {product_category} products")

            if prefs.get('preferred_brands') and product_brand in prefs[
                'preferred_brands']:
                explanation_parts.append(
                    f"🏷️ **Brand Preference:** You like {product_brand} products")

            if prefs.get('price_range'):
                price_range = prefs['price_range']
                product_price = recommendation.get('price', 0)

                if price_range == 'budget' and product_price < 50:
                    explanation_parts.append(
                        "💰 **Budget Friendly:** Fits your budget preference")
                elif price_range == 'premium' and product_price > 200:
                    explanation_parts.append(
                        "💎 **Premium Quality:** Matches your premium preference")
                elif price_range == 'mid-range' and 50 <= product_price <= 200:
                    explanation_parts.append(
                        "⚖️ **Mid-Range:** Good balance of price and quality")

    # Product quality indicators
    rating = recommendation.get('average_rating', 0)
    if rating >= 4.5:
        explanation_parts.append(
            "⭐ **Highly Rated:** This product has excellent reviews")
    elif rating >= 4.0:
        explanation_parts.append(
            "👍 **Well Rated:** This product has good reviews")

    total_ratings = recommendation.get('total_ratings', 0)
    if total_ratings > 100:
        explanation_parts.append(
            "📊 **Popular Choice:** Many customers have reviewed this product")

    # Display explanations
    if explanation_parts:
        for explanation in explanation_parts:
            st.write(explanation)
    else:
        st.write(
            "🤖 This product was recommended based on our AI analysis of your preferences and behavior.")


def display_error_message(error_type: str, message: str = None) -> None:
    """Display formatted error messages"""
    error_messages = {
        "connection": "🔌 **Connection Error:** Unable to connect to the server. Please check your connection and try again.",
        "not_found": "🔍 **Not Found:** The requested item could not be found.",
        "permission": "🔒 **Permission Denied:** You don't have permission to access this resource.",
        "validation": "⚠️ **Validation Error:** Please check your input and try again.",
        "server": "🔧 **Server Error:** Something went wrong on our end. Please try again later.",
        "timeout": "⏱️ **Timeout:** The request took too long to complete. Please try again."
    }

    display_message = error_messages.get(error_type,
                                         "❌ **Error:** An unexpected error occurred.")

    if message:
        display_message += f"\n\n**Details:** {message}"

    st.error(display_message)


def display_success_message(action: str, details: str = None) -> None:
    """Display formatted success messages"""
    success_messages = {
        "created": "✅ **Created Successfully:** The item has been created.",
        "updated": "✅ **Updated Successfully:** The item has been updated.",
        "deleted": "✅ **Deleted Successfully:** The item has been deleted.",
        "saved": "✅ **Saved Successfully:** Your changes have been saved.",
        "sent": "✅ **Sent Successfully:** The message has been sent.",
        "completed": "✅ **Completed Successfully:** The operation has been completed."
    }

    display_message = success_messages.get(action,
                                           "✅ **Success:** The operation completed successfully.")

    if details:
        display_message += f"\n\n**Details:** {details}"

    st.success(display_message)