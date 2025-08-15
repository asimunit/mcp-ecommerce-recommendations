import streamlit as st
import asyncio
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import httpx
from typing import List, Dict, Any

from config.settings import settings
from ui.components.ui_components import (
    display_product_card, display_user_card, display_recommendation_card,
    create_metrics_dashboard, create_search_filters
)

# Configure Streamlit page
st.set_page_config(
    page_title="E-commerce Recommendation Engine",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API base URL
API_BASE_URL = f"http://{settings.api_host}:{settings.api_port}"


class StreamlitApp:
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)

    async def close(self):
        await self.client.aclose()


@st.cache_data
def load_sample_data():
    """Load sample data for the demo"""
    return {
        "users": [
            {"id": 1, "name": "John Doe", "email": "john@example.com"},
            {"id": 2, "name": "Jane Smith", "email": "jane@example.com"},
            {"id": 3, "name": "Mike Johnson", "email": "mike@example.com"}
        ]
    }


async def get_api_data(endpoint: str) -> Dict[str, Any]:
    """Fetch data from API"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{API_BASE_URL}/{endpoint}")
            if response.status_code == 200:
                return response.json()
            else:
                st.error(f"API Error: {response.status_code}")
                return {}
    except Exception as e:
        st.error(f"Connection error: {e}")
        return {}


async def post_api_data(endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """Post data to API"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(f"{API_BASE_URL}/{endpoint}",
                                         json=data)
            if response.status_code in [200, 201]:
                return response.json()
            else:
                st.error(f"API Error: {response.status_code}")
                return {}
    except Exception as e:
        st.error(f"Connection error: {e}")
        return {}


def main():
    """Main Streamlit application"""
    st.title("🛍️ E-commerce Recommendation Engine")
    st.markdown("---")

    # Sidebar navigation
    with st.sidebar:
        st.header("Navigation")
        page = st.selectbox(
            "Choose a page:",
            ["Dashboard", "Product Search", "User Management",
             "Recommendations", "Analytics", "MCP Tools"]
        )

        st.markdown("---")
        st.header("System Status")

        # Health check
        try:
            health_data = asyncio.run(get_api_data("health"))
            if health_data.get("status") == "healthy":
                st.success("✅ System Healthy")
            else:
                st.error("❌ System Issues")

            # Show service statuses
            services = health_data.get("services", {})
            for service, status in services.items():
                if status == "healthy":
                    st.success(f"✅ {service.title()}")
                else:
                    st.error(f"❌ {service.title()}")
        except:
            st.error("❌ Cannot connect to API")

    # Main content based on selected page
    if page == "Dashboard":
        show_dashboard()
    elif page == "Product Search":
        show_product_search()
    elif page == "User Management":
        show_user_management()
    elif page == "Recommendations":
        show_recommendations()
    elif page == "Analytics":
        show_analytics()
    elif page == "MCP Tools":
        show_mcp_tools()


def show_dashboard():
    """Show main dashboard"""
    st.header("📊 Dashboard")

    # Metrics row
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Products", "1,234", "+12%")

    with col2:
        st.metric("Active Users", "567", "+5%")

    with col3:
        st.metric("Orders Today", "89", "+15%")

    with col4:
        st.metric("Revenue", "$12,345", "+8%")

    st.markdown("---")

    # Charts row
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("📈 Sales Trend")
        # Sample data for demo
        dates = pd.date_range(start='2024-01-01', end='2024-01-30', freq='D')
        sales = [100 + i * 5 + (i % 7) * 20 for i in range(len(dates))]

        chart_data = pd.DataFrame({
            'Date': dates,
            'Sales': sales
        })

        fig = px.line(chart_data, x='Date', y='Sales', title="Daily Sales")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("🏷️ Top Categories")
        categories = ['Electronics', 'Clothing', 'Books', 'Home & Garden']
        values = [35, 25, 20, 20]

        fig = px.pie(values=values, names=categories,
                     title="Sales by Category")
        st.plotly_chart(fig, use_container_width=True)

    # Recent activity
    st.subheader("📋 Recent Activity")
    activity_data = pd.DataFrame({
        'Time': ['2 min ago', '5 min ago', '10 min ago', '15 min ago'],
        'Activity': [
            'New order #ORD-001',
            'User John Doe logged in',
            'Product iPhone 14 viewed',
            'New rating submitted'
        ],
        'Status': ['Success', 'Info', 'Info', 'Success']
    })

    st.dataframe(activity_data, use_container_width=True)


def show_product_search():
    """Show product search interface"""
    st.header("🔍 Product Search")

    # Search form
    with st.form("search_form"):
        col1, col2, col3 = st.columns([3, 1, 1])

        with col1:
            query = st.text_input("Search products:",
                                  placeholder="Enter product name, brand, or description...")

        with col2:
            search_type = st.selectbox("Search Type:",
                                       ["Hybrid", "Keyword", "Semantic"])

        with col3:
            st.write("")  # Spacing
            st.write("")  # Spacing
            search_button = st.form_submit_button("🔍 Search",
                                                  use_container_width=True)

    # Filters
    with st.expander("🎛️ Advanced Filters"):
        col1, col2, col3 = st.columns(3)

        with col1:
            category = st.selectbox("Category:",
                                    ["All", "Electronics", "Clothing", "Books",
                                     "Home & Garden"])
            brand = st.text_input("Brand:")

        with col2:
            min_price = st.number_input("Min Price:", min_value=0.0, value=0.0)
            max_price = st.number_input("Max Price:", min_value=0.0,
                                        value=1000.0)

        with col3:
            min_rating = st.slider("Min Rating:", 0.0, 5.0, 0.0, 0.5)
            in_stock = st.checkbox("In Stock Only", value=True)

    # Search results
    if search_button and query:
        st.subheader(f"🎯 Search Results for '{query}'")

        # Simulate search results
        with st.spinner("Searching..."):
            search_data = {
                "query": query,
                "filters": {
                    "category": category if category != "All" else None,
                    "brand": brand if brand else None,
                    "price_range": {"min": min_price,
                                    "max": max_price} if min_price or max_price else None,
                    "rating_min": min_rating if min_rating > 0 else None,
                    "in_stock": in_stock
                },
                "use_semantic_search": search_type in ["Hybrid", "Semantic"]
            }

            results = asyncio.run(
                post_api_data("products/search", search_data))

        if results.get("data"):
            st.success(f"Found {len(results['data'])} products")

            # Display results
            for i, product in enumerate(results["data"]):
                with st.container():
                    col1, col2, col3 = st.columns([1, 3, 1])

                    with col1:
                        st.image("https://via.placeholder.com/150x150",
                                 width=150)

                    with col2:
                        st.subheader(product["name"])
                        st.write(product.get("description",
                                             "No description available"))

                        # Product details
                        col_price, col_rating = st.columns(2)
                        with col_price:
                            st.write(f"💰 **${product['price']:.2f}**")
                        with col_rating:
                            rating = product.get("average_rating", 0)
                            if rating > 0:
                                st.write(
                                    f"⭐ {rating:.1f}/5.0 ({product.get('total_ratings', 0)} reviews)")

                    with col3:
                        if st.button(f"View Details", key=f"view_{i}"):
                            st.session_state[
                                f"product_{product['id']}"] = product
                            st.experimental_rerun()

                    st.markdown("---")
        else:
            st.warning("No products found matching your criteria.")


def show_user_management():
    """Show user management interface"""
    st.header("👥 User Management")

    tab1, tab2, tab3 = st.tabs(["User List", "User Analytics", "Create User"])

    with tab1:
        st.subheader("📋 All Users")

        # Sample user data
        users_data = asyncio.run(get_api_data("users"))

        if users_data.get("data"):
            users_df = pd.DataFrame(users_data["data"])

            # Search and filter
            col1, col2 = st.columns([2, 1])
            with col1:
                search_users = st.text_input("Search users:",
                                             placeholder="Search by name or email...")
            with col2:
                active_only = st.checkbox("Active users only", value=True)

            # Display users table
            st.dataframe(users_df, use_container_width=True)
        else:
            st.info("No users found")

    with tab2:
        st.subheader("📊 User Analytics")

        # User selection
        user_id = st.selectbox("Select User:", [1, 2, 3, 4, 5])

        if st.button("Load Analytics"):
            analytics_data = asyncio.run(
                get_api_data(f"users/{user_id}/analytics"))

            if analytics_data.get("data"):
                analytics = analytics_data["data"]

                # Metrics
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total Purchases",
                              analytics.get("total_purchases", 0))
                with col2:
                    st.metric("Total Spent",
                              f"${analytics.get('total_spent', 0):.2f}")
                with col3:
                    st.metric("Avg Order Value",
                              f"${analytics.get('average_order_value', 0):.2f}")
                with col4:
                    st.metric("Interactions",
                              len(analytics.get("interaction_stats", {})))

                # Favorite categories
                if analytics.get("favorite_categories"):
                    st.subheader("🏷️ Favorite Categories")
                    cats_df = pd.DataFrame(analytics["favorite_categories"])
                    fig = px.bar(cats_df, x="name", y="count",
                                 title="Purchase Count by Category")
                    st.plotly_chart(fig, use_container_width=True)

    with tab3:
        st.subheader("➕ Create New User")

        with st.form("create_user_form"):
            col1, col2 = st.columns(2)

            with col1:
                email = st.text_input("Email*:")
                first_name = st.text_input("First Name*:")
                age = st.number_input("Age:", min_value=13, max_value=120,
                                      value=25)
                location = st.text_input("Location:")

            with col2:
                username = st.text_input("Username*:")
                last_name = st.text_input("Last Name*:")
                gender = st.selectbox("Gender:",
                                      ["", "male", "female", "other"])

            st.subheader("Preferences")
            preferred_categories = st.multiselect("Preferred Categories:",
                                                  ["Electronics", "Clothing",
                                                   "Books", "Home & Garden",
                                                   "Sports & Outdoors"])
            price_range = st.selectbox("Price Range:",
                                       ["", "budget", "mid-range", "premium"])

            submitted = st.form_submit_button("Create User")

            if submitted:
                user_data = {
                    "email": email,
                    "username": username,
                    "first_name": first_name,
                    "last_name": last_name,
                    "age": age if age else None,
                    "gender": gender if gender else None,
                    "location": location if location else None,
                    "preferences": {
                        "preferred_categories": preferred_categories,
                        "price_range": price_range if price_range else None
                    }
                }

                result = asyncio.run(post_api_data("users", user_data))

                if result.get("success"):
                    st.success("✅ User created successfully!")
                else:
                    st.error("❌ Failed to create user")


def show_recommendations():
    """Show recommendations interface"""
    st.header("🎯 Product Recommendations")

    tab1, tab2, tab3 = st.tabs(
        ["Personalized", "Similar Products", "Trending"])

    with tab1:
        st.subheader("👤 Personalized Recommendations")

        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            user_id = st.selectbox("Select User:", [1, 2, 3, 4, 5])
        with col2:
            num_recs = st.number_input("Number of recommendations:", 1, 20, 10)
        with col3:
            exclude_purchased = st.checkbox("Exclude purchased", value=True)

        if st.button("Get Recommendations"):
            with st.spinner("Generating recommendations..."):
                recs_data = asyncio.run(get_api_data(
                    f"recommendations/personalized/{user_id}?num_recommendations={num_recs}&exclude_purchased={exclude_purchased}"))

            if recs_data.get("data"):
                st.success(
                    f"Generated {len(recs_data['data'])} recommendations")

                for i, rec in enumerate(recs_data["data"]):
                    with st.container():
                        col1, col2, col3 = st.columns([1, 3, 1])

                        with col1:
                            st.image("https://via.placeholder.com/100x100",
                                     width=100)

                        with col2:
                            st.write(f"**{rec['name']}**")
                            st.write(f"💰 ${rec['price']:.2f}")
                            if rec.get("reason"):
                                st.write(f"💡 {rec['reason']}")
                            if rec.get("recommendation_score"):
                                st.progress(rec["recommendation_score"])

                        with col3:
                            if st.button("View", key=f"rec_{i}"):
                                st.info(f"Product ID: {rec['product_id']}")

                        st.markdown("---")
            else:
                st.warning("No recommendations found")

    with tab2:
        st.subheader("🔗 Similar Products")

        product_id = st.number_input("Product ID:", min_value=1, value=1)

        if st.button("Find Similar Products"):
            similar_data = asyncio.run(
                get_api_data(f"recommendations/similar/{product_id}"))

            if similar_data.get("data"):
                st.success(
                    f"Found {len(similar_data['data'])} similar products")

                for product in similar_data["data"]:
                    with st.container():
                        col1, col2 = st.columns([3, 1])

                        with col1:
                            st.write(f"**{product['name']}**")
                            st.write(f"💰 ${product['price']:.2f}")
                            if product.get("similarity_score"):
                                st.write(
                                    f"🔗 Similarity: {product['similarity_score']:.3f}")

                        with col2:
                            st.image("https://via.placeholder.com/80x80",
                                     width=80)

                        st.markdown("---")

    with tab3:
        st.subheader("🔥 Trending Products")

        if st.button("Get Trending Products"):
            trending_data = asyncio.run(
                get_api_data("recommendations/trending"))

            if trending_data.get("data"):
                st.success(
                    f"Found {len(trending_data['data'])} trending products")

                for i, product in enumerate(trending_data["data"], 1):
                    with st.container():
                        col1, col2, col3 = st.columns([1, 4, 1])

                        with col1:
                            st.write(f"**#{i}**")

                        with col2:
                            st.write(f"**{product['name']}**")
                            st.write(
                                f"💰 ${product['price']:.2f} | ⭐ {product.get('average_rating', 0):.1f}")

                        with col3:
                            st.image("https://via.placeholder.com/60x60",
                                     width=60)

                        st.markdown("---")


def show_analytics():
    """Show analytics dashboard"""
    st.header("📈 Analytics Dashboard")

    tab1, tab2, tab3 = st.tabs(
        ["Sales Analytics", "User Analytics", "Product Analytics"])

    with tab1:
        st.subheader("💰 Sales Analytics")

        # Time range selector
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input("Start Date:",
                                       datetime.now() - timedelta(days=30))
        with col2:
            end_date = st.date_input("End Date:", datetime.now())

        # Sample sales data
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        sales = [100 + i * 5 + (i % 7) * 20 for i in range(len(dates))]
        revenue = [s * 15.5 for s in sales]

        sales_df = pd.DataFrame({
            'Date': dates,
            'Orders': sales,
            'Revenue': revenue
        })

        # Metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Orders", sales_df['Orders'].sum())
        with col2:
            st.metric("Total Revenue", f"${sales_df['Revenue'].sum():,.2f}")
        with col3:
            st.metric("Avg Order Value", f"${sales_df['Revenue'].mean():.2f}")
        with col4:
            st.metric("Growth Rate", "+12.5%")

        # Charts
        col1, col2 = st.columns(2)

        with col1:
            fig = px.line(sales_df, x='Date', y='Orders', title="Daily Orders")
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            fig = px.line(sales_df, x='Date', y='Revenue',
                          title="Daily Revenue")
            st.plotly_chart(fig, use_container_width=True)

    with tab2:
        st.subheader("👥 User Analytics")

        # Sample user metrics
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Active Users", "1,234", "+5.2%")
        with col2:
            st.metric("New Signups", "89", "+12%")
        with col3:
            st.metric("User Retention", "68%", "+3%")

        # User activity heatmap
        st.subheader("📊 User Activity Heatmap")

        # Sample heatmap data
        hours = list(range(24))
        days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        activity_data = [[random.randint(10, 100) for _ in hours] for _ in
                         days]

        import random
        fig = go.Figure(data=go.Heatmap(
            z=activity_data,
            x=hours,
            y=days,
            colorscale='Viridis'
        ))
        fig.update_layout(title="User Activity by Hour and Day")
        st.plotly_chart(fig, use_container_width=True)

    with tab3:
        st.subheader("🛍️ Product Analytics")

        # Top products
        st.subheader("🏆 Top Performing Products")

        top_products = pd.DataFrame({
            'Product': ['iPhone 14 Pro', 'Samsung Galaxy S23', 'MacBook Pro',
                        'Nike Air Max', 'KitchenAid Mixer'],
            'Sales': [450, 380, 120, 320, 180],
            'Revenue': [449550, 303620, 299880, 41600, 68400],
            'Rating': [4.8, 4.6, 4.9, 4.4, 4.7]
        })

        col1, col2 = st.columns(2)

        with col1:
            fig = px.bar(top_products, x='Product', y='Sales',
                         title="Sales by Product")
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            fig = px.scatter(top_products, x='Sales', y='Rating',
                             size='Revenue',
                             hover_name='Product', title="Sales vs Rating")
            st.plotly_chart(fig, use_container_width=True)


def show_mcp_tools():
    """Show FastMCP tools interface"""
    st.header("🔧 FastMCP Tools")

    tab1, tab2, tab3 = st.tabs(
        ["FastMCP Info", "Available Tools", "Test Tools"])

    with tab1:
        st.subheader("ℹ️ FastMCP Server Information")

        if st.button("Get FastMCP Info"):
            mcp_info = asyncio.run(get_api_data("mcp/info"))

            if mcp_info:
                st.json(mcp_info)
            else:
                st.error("Failed to get FastMCP information")

    with tab2:
        st.subheader("🛠️ Available FastMCP Tools")

        if st.button("List Tools"):
            tools_data = asyncio.run(get_api_data("mcp/tools"))

            if tools_data.get("tools"):
                for tool in tools_data["tools"]:
                    with st.expander(f"🔧 {tool['name']}"):
                        st.write(f"**Description:** {tool['description']}")
                        st.write("**Parameters:**")
                        for param in tool.get("parameters", []):
                            st.write(f"• {param}")
            else:
                st.error("Failed to get FastMCP tools")

    with tab3:
        st.subheader("🧪 Test FastMCP Tools")

        # Tool testing interface
        tool_name = st.selectbox("Select Tool:", [
            "search_products",
            "get_personalized_recommendations",
            "get_user_profile",
            "search_similar_products"
        ])

        st.write("**Tool Parameters:**")

        if tool_name == "search_products":
            query = st.text_input("Query:", value="smartphone")
            limit = st.number_input("Limit:", 1, 50, 10)
            params = {"query": query, "limit": limit}

        elif tool_name == "get_personalized_recommendations":
            user_id = st.number_input("User ID:", 1, 100, 1)
            num_recs = st.number_input("Number of recommendations:", 1, 20, 5)
            params = {"user_id": user_id, "num_recommendations": num_recs}

        elif tool_name == "get_user_profile":
            user_id = st.number_input("User ID:", 1, 100, 1)
            params = {"user_id": user_id}

        elif tool_name == "search_similar_products":
            product_id = st.number_input("Product ID:", 1, 100, 1)
            limit = st.number_input("Limit:", 1, 20, 5)
            params = {"product_id": product_id, "limit": limit}

        if st.button("Execute Tool"):
            st.write("**Executing FastMCP tool...**")
            st.json({"tool": tool_name, "parameters": params})
            st.info(
                "Tool execution simulation - integrate with actual FastMCP server for real results")


if __name__ == "__main__":
    main()