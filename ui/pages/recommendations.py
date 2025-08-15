import streamlit as st
import asyncio
import httpx
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, Any, List

from config.settings import settings

# API base URL
API_BASE_URL = f"http://{settings.api_host}:{settings.api_port}"


async def get_recommendations_api(endpoint: str,
                                  params: Dict[str, Any] = None) -> Dict[
    str, Any]:
    """Get recommendations from API"""
    try:
        async with httpx.AsyncClient() as client:
            if params:
                response = await client.get(
                    f"{API_BASE_URL}/recommendations/{endpoint}",
                    params=params)
            else:
                response = await client.get(
                    f"{API_BASE_URL}/recommendations/{endpoint}")

            if response.status_code == 200:
                return response.json()
            else:
                st.error(f"API Error: {response.status_code}")
                return {}
    except Exception as e:
        st.error(f"Connection error: {e}")
        return {}


async def get_recommendation_explanation_api(user_id: int, product_id: int) -> \
Dict[str, Any]:
    """Get recommendation explanation from API"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{API_BASE_URL}/recommendations/explain/{user_id}/{product_id}")

            if response.status_code == 200:
                return response.json()
            else:
                return {}
    except Exception as e:
        return {}


def show_recommendations_page():
    """Main recommendations page"""
    st.title("🎯 AI-Powered Recommendations")
    st.markdown(
        "Experience personalized product recommendations powered by advanced machine learning algorithms.")
    st.markdown("---")

    # Recommendation type tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "👤 Personalized",
        "🔗 Similar Products",
        "👥 Collaborative",
        "🔥 Trending",
        "🔀 Hybrid"
    ])

    with tab1:
        show_personalized_recommendations()

    with tab2:
        show_similar_products()

    with tab3:
        show_collaborative_recommendations()

    with tab4:
        show_trending_products()

    with tab5:
        show_hybrid_recommendations()


def show_personalized_recommendations():
    """Show personalized recommendations interface"""
    st.header("👤 Personalized Recommendations")
    st.write(
        "Get tailored product recommendations based on user preferences, purchase history, and behavior patterns.")

    # User selection and parameters
    col1, col2, col3 = st.columns(3)

    with col1:
        user_id = st.selectbox(
            "Select User:",
            options=[1, 2, 3, 4, 5],
            format_func=lambda x: f"User {x}",
            help="Choose a user to generate personalized recommendations"
        )

    with col2:
        num_recommendations = st.number_input(
            "Number of Recommendations:",
            min_value=1,
            max_value=20,
            value=10,
            help="How many recommendations to generate"
        )

    with col3:
        exclude_purchased = st.checkbox(
            "Exclude Previously Purchased",
            value=True,
            help="Filter out products the user has already bought"
        )

    # Generate recommendations button
    if st.button("🎯 Generate Personalized Recommendations",
                 use_container_width=True):
        with st.spinner(
                "Analyzing user preferences and generating recommendations..."):
            # Get recommendations
            params = {
                "num_recommendations": num_recommendations,
                "exclude_purchased": exclude_purchased
            }

            recommendations = asyncio.run(
                get_recommendations_api(f"personalized/{user_id}", params)
            )

        if recommendations and recommendations.get("data"):
            st.success(
                f"✨ Generated {len(recommendations['data'])} personalized recommendations!")

            # Display user context
            with st.expander("👤 User Context", expanded=False):
                st.write(f"**User ID:** {user_id}")
                st.write(f"**Recommendation Type:** Personalized")
                st.write(
                    f"**Generated At:** {recommendations.get('generated_at', 'Unknown')}")
                st.info(
                    "💡 These recommendations are based on the user's preferences, purchase history, and similar users' behavior.")

            # Display recommendations
            display_recommendation_list(recommendations["data"],
                                        show_explanations=True,
                                        user_id=user_id)

            # Recommendation analytics
            show_recommendation_analytics(recommendations["data"])

        else:
            st.warning("No personalized recommendations found for this user.")
            st.info("💡 This might happen if:")
            st.write("- The user has no purchase history or preferences")
            st.write("- All suitable products have been excluded")
            st.write("- The user ID doesn't exist")


def show_similar_products():
    """Show similar products interface"""
    st.header("🔗 Similar Products")
    st.write(
        "Find products similar to a specific item using advanced vector similarity matching.")

    # Product selection
    col1, col2 = st.columns(2)

    with col1:
        product_id = st.number_input(
            "Product ID:",
            min_value=1,
            value=1,
            help="Enter the ID of the product to find similar items for"
        )

    with col2:
        num_similar = st.number_input(
            "Number of Similar Products:",
            min_value=1,
            max_value=20,
            value=8,
            help="How many similar products to find"
        )

    # Options
    include_cross_category = st.checkbox(
        "Include Cross-Category Products",
        value=True,
        help="Allow similar products from different categories"
    )

    if st.button("🔍 Find Similar Products", use_container_width=True):
        with st.spinner(
                "Analyzing product features and finding similar items..."):
            params = {"num_recommendations": num_similar}
            similar_products = asyncio.run(
                get_recommendations_api(f"similar/{product_id}", params)
            )

        if similar_products and similar_products.get("data"):
            st.success(
                f"🔗 Found {len(similar_products['data'])} similar products!")

            # Display target product info
            with st.expander("🎯 Target Product", expanded=False):
                st.write(f"**Product ID:** {product_id}")
                st.info(
                    "The recommendations below are similar to this product based on features, category, and user behavior.")

            # Display similar products
            display_recommendation_list(similar_products["data"],
                                        show_similarity=True)

            # Similarity distribution chart
            if len(similar_products["data"]) > 1:
                show_similarity_distribution(similar_products["data"])

        else:
            st.warning("No similar products found.")
            st.info("💡 Try:")
            st.write("- Using a different product ID")
            st.write("- Enabling cross-category search")


def show_collaborative_recommendations():
    """Show collaborative filtering recommendations"""
    st.header("👥 Collaborative Filtering")
    st.write(
        "Discover products based on what similar users have purchased - 'Users like you also bought'.")

    # User selection
    col1, col2 = st.columns(2)

    with col1:
        user_id = st.selectbox(
            "Select User:",
            options=[1, 2, 3, 4, 5],
            format_func=lambda x: f"User {x}",
            key="collab_user"
        )

    with col2:
        num_recommendations = st.number_input(
            "Number of Recommendations:",
            min_value=1,
            max_value=20,
            value=10,
            key="collab_num"
        )

    if st.button("👥 Get Collaborative Recommendations",
                 use_container_width=True):
        with st.spinner(
                "Finding users with similar preferences and analyzing their purchases..."):
            params = {"num_recommendations": num_recommendations}
            collab_recs = asyncio.run(
                get_recommendations_api(f"collaborative/{user_id}", params)
            )

        if collab_recs and collab_recs.get("data"):
            st.success(
                f"👥 Found {len(collab_recs['data'])} collaborative recommendations!")

            # Display collaborative info
            with st.expander("🤝 How Collaborative Filtering Works",
                             expanded=False):
                st.write("**Method:** User-Based Collaborative Filtering")
                st.write("**Process:**")
                st.write("1. Find users with similar purchase patterns")
                st.write("2. Identify products they bought that you haven't")
                st.write("3. Rank products by popularity among similar users")
                st.info(
                    "💡 This method excels at discovering new products you might not find through content-based recommendations.")

            # Display recommendations
            display_recommendation_list(collab_recs["data"],
                                        show_collaborative_score=True)

        else:
            st.warning("No collaborative recommendations found.")
            st.info(
                "This happens when there aren't enough similar users or shared purchase patterns.")


def show_trending_products():
    """Show trending products"""
    st.header("🔥 Trending Products")
    st.write(
        "Discover what's popular right now based on recent sales, views, and user engagement.")

    # Trending parameters
    col1, col2 = st.columns(2)

    with col1:
        num_trending = st.number_input(
            "Number of Trending Products:",
            min_value=1,
            max_value=50,
            value=15,
            key="trending_num"
        )

    with col2:
        time_period = st.selectbox(
            "Time Period:",
            ["Last 7 days", "Last 30 days", "Last 90 days"],
            index=1
        )

    if st.button("🔥 Get Trending Products", use_container_width=True):
        with st.spinner("Analyzing trending products..."):
            params = {"num_recommendations": num_trending}
            trending = asyncio.run(get_recommendations_api("trending", params))

        if trending and trending.get("data"):
            st.success(f"🔥 Found {len(trending['data'])} trending products!")

            # Trending metrics
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("🔥 Hot Products", len(trending["data"]))
            with col2:
                avg_rating = sum(p.get("average_rating", 0) for p in
                                 trending["data"]) / len(trending["data"])
                st.metric("⭐ Avg Rating", f"{avg_rating:.1f}")
            with col3:
                avg_price = sum(
                    p.get("price", 0) for p in trending["data"]) / len(
                    trending["data"])
                st.metric("💰 Avg Price", f"${avg_price:.2f}")

            # Display trending products with ranking
            display_trending_products(trending["data"])

            # Trending categories chart
            show_trending_categories_chart(trending["data"])

        else:
            st.warning("No trending products found.")


def show_hybrid_recommendations():
    """Show hybrid recommendations"""
    st.header("🔀 Hybrid Recommendations")
    st.write(
        "Get the best of all worlds - combines personalized, collaborative, and trending recommendations.")

    # Hybrid parameters
    col1, col2 = st.columns(2)

    with col1:
        user_id = st.selectbox(
            "Select User:",
            options=[1, 2, 3, 4, 5],
            format_func=lambda x: f"User {x}",
            key="hybrid_user"
        )

    with col2:
        num_recommendations = st.number_input(
            "Number of Recommendations:",
            min_value=1,
            max_value=20,
            value=12,
            key="hybrid_num"
        )

    # Algorithm weights
    with st.expander("⚙️ Algorithm Weights", expanded=False):
        st.write(
            "Adjust how much each recommendation algorithm contributes to the final results:")

        col1, col2, col3 = st.columns(3)
        with col1:
            personalized_weight = st.slider("Personalized", 0.0, 1.0, 0.5, 0.1)
        with col2:
            collaborative_weight = st.slider("Collaborative", 0.0, 1.0, 0.3,
                                             0.1)
        with col3:
            trending_weight = st.slider("Trending", 0.0, 1.0, 0.2, 0.1)

        total_weight = personalized_weight + collaborative_weight + trending_weight
        if total_weight != 1.0:
            st.warning(
                f"⚠️ Weights sum to {total_weight:.1f}. They should sum to 1.0 for optimal results.")

    if st.button("🔀 Generate Hybrid Recommendations",
                 use_container_width=True):
        with st.spinner("Combining multiple recommendation algorithms..."):
            params = {"num_recommendations": num_recommendations}
            hybrid_recs = asyncio.run(
                get_recommendations_api(f"hybrid/{user_id}", params)
            )

        if hybrid_recs and hybrid_recs.get("data"):
            st.success(
                f"🔀 Generated {len(hybrid_recs['data'])} hybrid recommendations!")

            # Algorithm breakdown
            with st.expander("🧠 Algorithm Breakdown", expanded=False):
                st.write(
                    "**Hybrid Method:** Weighted combination of multiple algorithms")
                st.write("**Components:**")
                st.write(
                    "- 🎯 Personalized recommendations (user preferences & history)")
                st.write("- 👥 Collaborative filtering (similar users)")
                st.write("- 🔥 Trending products (current popularity)")
                st.info(
                    "💡 Hybrid recommendations often provide the most diverse and accurate results.")

            # Display recommendations
            display_recommendation_list(hybrid_recs["data"],
                                        show_hybrid_score=True,
                                        user_id=user_id)

            # Recommendation diversity analysis
            show_recommendation_diversity(hybrid_recs["data"])

        else:
            st.warning("No hybrid recommendations found.")


def display_recommendation_list(
        recommendations: List[Dict[str, Any]],
        show_explanations: bool = False,
        show_similarity: bool = False,
        show_collaborative_score: bool = False,
        show_hybrid_score: bool = False,
        user_id: int = None
):
    """Display a list of recommendations with details"""

    for i, rec in enumerate(recommendations, 1):
        with st.container():
            col1, col2, col3, col4 = st.columns([1, 3, 2, 1])

            with col1:
                # Ranking
                st.markdown(f"### #{i}")

                # Product image placeholder
                image_urls = rec.get("image_urls", [])
                if image_urls and image_urls[0]:
                    st.image(image_urls[0], width=80)
                else:
                    st.image("https://via.placeholder.com/80x80?text=Product",
                             width=80)

            with col2:
                # Product details
                st.markdown(f"**{rec['name']}**")

                # Brand and category
                details = []
                if rec.get("brand"):
                    details.append(f"🏷️ {rec['brand']}")
                if rec.get("category"):
                    details.append(f"📂 {rec['category']}")

                if details:
                    st.write(" | ".join(details))

                # Description
                if rec.get("description"):
                    description = rec["description"]
                    if len(description) > 100:
                        description = description[:100] + "..."
                    st.write(description)

                # Recommendation reason
                if rec.get("reason"):
                    st.info(f"💡 {rec['reason']}")

            with col3:
                # Price and rating
                st.markdown(f"### 💰 ${rec['price']:.2f}")

                rating = rec.get("average_rating", 0)
                total_ratings = rec.get("total_ratings", 0)

                if rating > 0:
                    stars = "⭐" * int(rating)
                    st.write(f"{stars} {rating:.1f}/5.0")
                    st.caption(f"({total_ratings} reviews)")
                else:
                    st.write("No ratings yet")

                # Recommendation scores
                if show_similarity and rec.get("similarity_score"):
                    st.progress(rec["similarity_score"])
                    st.caption(f"Similarity: {rec['similarity_score']:.3f}")

                if show_collaborative_score and rec.get(
                        "recommendation_score"):
                    score = min(rec["recommendation_score"] / 10,
                                1.0)  # Normalize for display
                    st.progress(score)
                    st.caption(f"Collab Score: {rec['recommendation_score']}")

                if show_hybrid_score and rec.get("recommendation_score"):
                    st.progress(rec["recommendation_score"])
                    st.caption(
                        f"Hybrid Score: {rec['recommendation_score']:.3f}")

                if rec.get("recommendation_score") and not (
                        show_similarity or show_collaborative_score or show_hybrid_score):
                    st.progress(rec["recommendation_score"])
                    st.caption(f"Match: {rec['recommendation_score']:.3f}")

            with col4:
                # Action buttons
                if st.button("👁️ View",
                             key=f"rec_view_{i}_{rec.get('product_id', 'unknown')}"):
                    st.session_state[f"selected_rec_{rec['product_id']}"] = rec

                if show_explanations and user_id:
                    if st.button("💡 Explain",
                                 key=f"rec_explain_{i}_{rec.get('product_id', 'unknown')}"):
                        show_recommendation_explanation(user_id,
                                                        rec['product_id'],
                                                        rec['name'])

            st.markdown("---")


def display_trending_products(trending_products: List[Dict[str, Any]]):
    """Display trending products with special formatting"""

    # Top 3 trending with special highlighting
    st.subheader("🏆 Top 3 Trending")
    top_3_cols = st.columns(3)

    for i, product in enumerate(trending_products[:3]):
        with top_3_cols[i]:
            medal = ["🥇", "🥈", "🥉"][i]
            st.markdown(f"### {medal} #{i + 1}")

            st.image("https://via.placeholder.com/150x150?text=Trending",
                     width=150)
            st.markdown(f"**{product['name']}**")
            st.write(f"💰 ${product['price']:.2f}")

            rating = product.get("average_rating", 0)
            if rating > 0:
                stars = "⭐" * int(rating)
                st.write(f"{stars} {rating:.1f}/5.0")

    # Rest of trending products
    if len(trending_products) > 3:
        st.subheader("📈 More Trending Products")

        for i, product in enumerate(trending_products[3:], 4):
            with st.container():
                col1, col2, col3 = st.columns([1, 4, 1])

                with col1:
                    st.markdown(f"**#{i}**")

                with col2:
                    st.write(
                        f"**{product['name']}** - ${product['price']:.2f}")
                    if product.get("brand"):
                        st.caption(f"🏷️ {product['brand']}")

                with col3:
                    rating = product.get("average_rating", 0)
                    if rating > 0:
                        st.write(f"⭐ {rating:.1f}")


def show_recommendation_explanation(user_id: int, product_id: int,
                                    product_name: str):
    """Show detailed recommendation explanation"""
    with st.expander(f"💡 Why recommend '{product_name}'?", expanded=True):
        explanation = asyncio.run(
            get_recommendation_explanation_api(user_id, product_id))

        if explanation:
            st.write(
                f"**User:** {explanation.get('user_name', f'User {user_id}')}")
            st.write(
                f"**Product:** {explanation.get('product_name', product_name)}")
            st.markdown("---")
            st.write("**Explanation:**")
            st.write(explanation.get('explanation',
                                     'No detailed explanation available.'))
        else:
            st.write(
                "🤖 This product was recommended based on our AI analysis of user preferences and behavior patterns.")
            st.write("**Factors considered:**")
            st.write("- User purchase history")
            st.write("- Similar user preferences")
            st.write("- Product popularity and ratings")
            st.write("- Category and brand preferences")


def show_recommendation_analytics(recommendations: List[Dict[str, Any]]):
    """Show analytics for recommendations"""
    if not recommendations:
        return

    st.subheader("📊 Recommendation Analytics")

    col1, col2 = st.columns(2)

    with col1:
        # Price distribution
        prices = [rec["price"] for rec in recommendations]
        price_ranges = ["<$25", "$25-$50", "$50-$100", "$100-$200", ">$200"]
        price_counts = [0] * 5

        for price in prices:
            if price < 25:
                price_counts[0] += 1
            elif price < 50:
                price_counts[1] += 1
            elif price < 100:
                price_counts[2] += 1
            elif price < 200:
                price_counts[3] += 1
            else:
                price_counts[4] += 1

        fig = px.bar(
            x=price_ranges,
            y=price_counts,
            title="Price Distribution of Recommendations",
            labels={"x": "Price Range", "y": "Number of Products"}
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Category distribution
        categories = [rec.get("category", "Unknown") for rec in
                      recommendations]
        category_counts = pd.Series(categories).value_counts()

        fig = px.pie(
            values=category_counts.values,
            names=category_counts.index,
            title="Category Distribution"
        )
        st.plotly_chart(fig, use_container_width=True)


def show_similarity_distribution(similar_products: List[Dict[str, Any]]):
    """Show similarity score distribution"""
    st.subheader("🔍 Similarity Analysis")

    similarity_scores = [p.get("similarity_score", 0) for p in similar_products
                         if p.get("similarity_score")]

    if similarity_scores:
        fig = px.histogram(
            x=similarity_scores,
            nbins=10,
            title="Similarity Score Distribution",
            labels={"x": "Similarity Score", "y": "Number of Products"}
        )
        st.plotly_chart(fig, use_container_width=True)

        # Stats
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Highest Similarity", f"{max(similarity_scores):.3f}")
        with col2:
            st.metric("Average Similarity",
                      f"{sum(similarity_scores) / len(similarity_scores):.3f}")
        with col3:
            st.metric("Lowest Similarity", f"{min(similarity_scores):.3f}")


def show_trending_categories_chart(trending_products: List[Dict[str, Any]]):
    """Show trending categories chart"""
    st.subheader("📊 Trending Categories")

    categories = [p.get("category", "Unknown") for p in trending_products]
    category_counts = pd.Series(categories).value_counts()

    fig = px.bar(
        x=category_counts.index,
        y=category_counts.values,
        title="Products by Category in Trending",
        labels={"x": "Category", "y": "Number of Products"}
    )
    st.plotly_chart(fig, use_container_width=True)


def show_recommendation_diversity(recommendations: List[Dict[str, Any]]):
    """Show recommendation diversity analysis"""
    st.subheader("🌈 Recommendation Diversity")

    # Category diversity
    categories = [rec.get("category", "Unknown") for rec in recommendations]
    unique_categories = len(set(categories))

    # Brand diversity
    brands = [rec.get("brand", "Unknown") for rec in recommendations if
              rec.get("brand")]
    unique_brands = len(set(brands))

    # Price range diversity
    prices = [rec["price"] for rec in recommendations]
    price_std = pd.Series(prices).std()

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Unique Categories", unique_categories)

    with col2:
        st.metric("Unique Brands", unique_brands)

    with col3:
        st.metric("Price Std Dev", f"${price_std:.2f}")

    # Diversity score
    total_items = len(recommendations)
    diversity_score = (unique_categories / total_items + unique_brands / max(
        total_items, 1)) / 2

    st.progress(diversity_score)
    st.caption(
        f"Diversity Score: {diversity_score:.2f} (higher is more diverse)")


if __name__ == "__main__":
    show_recommendations_page()