from typing import Any, Dict, List
from fastmcp.tools import Tool
from mcp import types
from connectors.postgres_connector import PostgresConnector
from utils.logger import logger


class UserTools:
    def __init__(self):
        self.postgres = PostgresConnector()

    def get_tools(self) -> List[Tool]:
        """Return list of user-related MCP tools"""
        return [
            Tool(
                name="get_user_profile",
                description="Get detailed user profile information",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "user_id": {
                            "type": "integer",
                            "description": "ID of the user to get profile for"
                        }
                    },
                    "required": ["user_id"]
                }
            ),
            Tool(
                name="get_user_purchase_history",
                description="Get user's purchase history",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "user_id": {
                            "type": "integer",
                            "description": "ID of the user"
                        },
                        "limit": {
                            "type": "integer",
                            "default": 20,
                            "minimum": 1,
                            "maximum": 100,
                            "description": "Number of recent purchases to return"
                        }
                    },
                    "required": ["user_id"]
                }
            ),
            Tool(
                name="get_user_interactions",
                description="Get user's interaction history (views, clicks, etc.)",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "user_id": {
                            "type": "integer",
                            "description": "ID of the user"
                        },
                        "interaction_type": {
                            "type": "string",
                            "enum": ["view", "click", "cart_add",
                                     "wishlist_add", "all"],
                            "default": "all",
                            "description": "Type of interactions to filter by"
                        },
                        "limit": {
                            "type": "integer",
                            "default": 50,
                            "minimum": 1,
                            "maximum": 200
                        }
                    },
                    "required": ["user_id"]
                }
            ),
            Tool(
                name="analyze_user_preferences",
                description="Analyze user preferences based on purchase and interaction history",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "user_id": {
                            "type": "integer",
                            "description": "ID of the user to analyze"
                        }
                    },
                    "required": ["user_id"]
                }
            ),
            Tool(
                name="get_user_spending_analysis",
                description="Get analysis of user's spending patterns",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "user_id": {
                            "type": "integer",
                            "description": "ID of the user"
                        }
                    },
                    "required": ["user_id"]
                }
            ),
            Tool(
                name="update_user_preferences",
                description="Update user preferences",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "user_id": {
                            "type": "integer",
                            "description": "ID of the user"
                        },
                        "preferences": {
                            "type": "object",
                            "description": "User preferences to update",
                            "properties": {
                                "preferred_categories": {
                                    "type": "array",
                                    "items": {"type": "string"}
                                },
                                "preferred_brands": {
                                    "type": "array",
                                    "items": {"type": "string"}
                                },
                                "price_range": {
                                    "type": "string",
                                    "enum": ["budget", "mid-range", "premium"]
                                },
                                "style_preferences": {
                                    "type": "array",
                                    "items": {"type": "string"}
                                }
                            }
                        }
                    },
                    "required": ["user_id", "preferences"]
                }
            )
        ]

    async def handle_get_user_profile(self, arguments: Dict[str, Any]) -> List[
        types.TextContent]:
        """Handle user profile request"""
        try:
            user_id = arguments.get("user_id")

            user = await self.postgres.get_user(user_id)
            if not user:
                return [types.TextContent(
                    type="text",
                    text=f"User with ID {user_id} not found"
                )]

            profile_text = self._format_user_profile(user)
            return [types.TextContent(type="text", text=profile_text)]

        except Exception as e:
            logger.error(f"Error in get_user_profile: {e}")
            return [types.TextContent(
                type="text",
                text=f"Error getting user profile: {str(e)}"
            )]

    async def handle_get_user_purchase_history(self,
                                               arguments: Dict[str, Any]) -> \
    List[types.TextContent]:
        """Handle user purchase history request"""
        try:
            user_id = arguments.get("user_id")
            limit = arguments.get("limit", 20)

            purchases = await self.postgres.get_user_purchase_history(user_id,
                                                                      limit)

            if purchases:
                history_text = self._format_purchase_history(purchases)
                return [types.TextContent(type="text", text=history_text)]
            else:
                return [types.TextContent(
                    type="text",
                    text=f"No purchase history found for user {user_id}"
                )]

        except Exception as e:
            logger.error(f"Error in get_user_purchase_history: {e}")
            return [types.TextContent(
                type="text",
                text=f"Error getting purchase history: {str(e)}"
            )]

    async def handle_get_user_interactions(self, arguments: Dict[str, Any]) -> \
    List[types.TextContent]:
        """Handle user interactions request"""
        try:
            user_id = arguments.get("user_id")
            interaction_type = arguments.get("interaction_type", "all")
            limit = arguments.get("limit", 50)

            interactions = await self.postgres.get_user_interactions(user_id,
                                                                     limit)

            # Filter by interaction type if specified
            if interaction_type != "all":
                interactions = [i for i in interactions if
                                i.interaction_type == interaction_type]

            if interactions:
                interactions_text = self._format_user_interactions(
                    interactions, interaction_type)
                return [types.TextContent(type="text", text=interactions_text)]
            else:
                filter_text = f" of type '{interaction_type}'" if interaction_type != "all" else ""
                return [types.TextContent(
                    type="text",
                    text=f"No interactions{filter_text} found for user {user_id}"
                )]

        except Exception as e:
            logger.error(f"Error in get_user_interactions: {e}")
            return [types.TextContent(
                type="text",
                text=f"Error getting user interactions: {str(e)}"
            )]

    async def handle_analyze_user_preferences(self,
                                              arguments: Dict[str, Any]) -> \
    List[types.TextContent]:
        """Handle user preference analysis request"""
        try:
            user_id = arguments.get("user_id")

            # Get user data
            user = await self.postgres.get_user(user_id)
            if not user:
                return [types.TextContent(
                    type="text",
                    text=f"User with ID {user_id} not found"
                )]

            # Get purchase and interaction history
            purchases = await self.postgres.get_user_purchase_history(user_id,
                                                                      limit=100)
            interactions = await self.postgres.get_user_interactions(user_id,
                                                                     limit=200)

            analysis = await self._analyze_preferences(user, purchases,
                                                       interactions)

            return [types.TextContent(type="text", text=analysis)]

        except Exception as e:
            logger.error(f"Error in analyze_user_preferences: {e}")
            return [types.TextContent(
                type="text",
                text=f"Error analyzing user preferences: {str(e)}"
            )]

    async def handle_get_user_spending_analysis(self,
                                                arguments: Dict[str, Any]) -> \
    List[types.TextContent]:
        """Handle user spending analysis request"""
        try:
            user_id = arguments.get("user_id")

            purchases = await self.postgres.get_user_purchase_history(user_id,
                                                                      limit=200)

            if not purchases:
                return [types.TextContent(
                    type="text",
                    text=f"No purchase data found for user {user_id}"
                )]

            spending_analysis = self._analyze_spending_patterns(purchases)

            return [types.TextContent(type="text", text=spending_analysis)]

        except Exception as e:
            logger.error(f"Error in get_user_spending_analysis: {e}")
            return [types.TextContent(
                type="text",
                text=f"Error analyzing spending patterns: {str(e)}"
            )]

    async def handle_update_user_preferences(self,
                                             arguments: Dict[str, Any]) -> \
    List[types.TextContent]:
        """Handle user preference update request"""
        try:
            user_id = arguments.get("user_id")
            new_preferences = arguments.get("preferences", {})

            # Get current user
            user = await self.postgres.get_user(user_id)
            if not user:
                return [types.TextContent(
                    type="text",
                    text=f"User with ID {user_id} not found"
                )]

            # Update preferences
            current_prefs = user.preferences or {}
            current_prefs.update(new_preferences)

            # Save to database (you'll need to implement this method in PostgresConnector)
            success = await self._update_user_preferences(user_id,
                                                          current_prefs)

            if success:
                return [types.TextContent(
                    type="text",
                    text=f"✅ Successfully updated preferences for user {user_id}"
                )]
            else:
                return [types.TextContent(
                    type="text",
                    text=f"❌ Failed to update preferences for user {user_id}"
                )]

        except Exception as e:
            logger.error(f"Error in update_user_preferences: {e}")
            return [types.TextContent(
                type="text",
                text=f"Error updating user preferences: {str(e)}"
            )]

    def _format_user_profile(self, user) -> str:
        """Format user profile for display"""
        lines = [f"👤 **User Profile: {user.first_name} {user.last_name}**"]
        lines.append("=" * 40)
        lines.append("")

        lines.append(f"🆔 User ID: {user.id}")
        lines.append(f"📧 Email: {user.email}")
        lines.append(f"👤 Username: {user.username}")

        if user.age:
            lines.append(f"🎂 Age: {user.age}")

        if user.gender:
            lines.append(f"⚧️ Gender: {user.gender}")

        if user.location:
            lines.append(f"📍 Location: {user.location}")

        lines.append(f"📅 Member Since: {user.created_at.strftime('%Y-%m-%d')}")
        lines.append(f"✅ Active: {'Yes' if user.is_active else 'No'}")

        # Preferences
        if user.preferences:
            lines.append("")
            lines.append("🎯 **Preferences:**")
            for key, value in user.preferences.items():
                if value:
                    if isinstance(value, list):
                        lines.append(
                            f"   • {key}: {', '.join(map(str, value))}")
                    else:
                        lines.append(f"   • {key}: {value}")

        return "\n".join(lines)

    def _format_purchase_history(self, purchases) -> str:
        """Format purchase history for display"""
        lines = [f"🛒 **Purchase History** ({len(purchases)} recent purchases)"]
        lines.append("=" * 50)
        lines.append("")

        total_spent = sum(
            purchase.price_paid * purchase.quantity for purchase in purchases)
        total_items = sum(purchase.quantity for purchase in purchases)

        lines.append(f"💰 Total Spent: ${total_spent:.2f}")
        lines.append(f"📦 Total Items: {total_items}")
        lines.append("")

        for i, purchase in enumerate(purchases[:20], 1):  # Show top 20
            lines.append(f"{i}. **{purchase.product.name}**")
            lines.append(
                f"   🏷️ Price: ${purchase.price_paid:.2f} x{purchase.quantity}")
            lines.append(
                f"   📅 Date: {purchase.purchase_date.strftime('%Y-%m-%d %H:%M')}")

            if purchase.product.brand:
                lines.append(f"   🏪 Brand: {purchase.product.brand}")

            if purchase.product.category:
                lines.append(
                    f"   📂 Category: {purchase.product.category.name}")

            if purchase.order_id:
                lines.append(f"   📋 Order: {purchase.order_id}")

            lines.append("")

        return "\n".join(lines)

    def _format_user_interactions(self, interactions,
                                  interaction_type: str) -> str:
        """Format user interactions for display"""
        type_text = f" ({interaction_type})" if interaction_type != "all" else ""
        lines = [
            f"👆 **User Interactions{type_text}** ({len(interactions)} interactions)"]
        lines.append("=" * 50)
        lines.append("")

        # Group by interaction type
        interaction_counts = {}
        for interaction in interactions:
            interaction_counts[
                interaction.interaction_type] = interaction_counts.get(
                interaction.interaction_type, 0) + 1

        lines.append("📊 **Interaction Summary:**")
        for itype, count in interaction_counts.items():
            emoji = {"view": "👀", "click": "👆", "cart_add": "🛒",
                     "wishlist_add": "❤️"}.get(itype, "📱")
            lines.append(f"   {emoji} {itype}: {count}")
        lines.append("")

        # Show recent interactions
        lines.append("📋 **Recent Activity:**")
        for i, interaction in enumerate(interactions[:15], 1):  # Show top 15
            emoji = {"view": "👀", "click": "👆", "cart_add": "🛒",
                     "wishlist_add": "❤️"}.get(interaction.interaction_type,
                                               "📱")
            lines.append(
                f"{i}. {emoji} {interaction.interaction_type.title()}")

            if hasattr(interaction, 'product') and interaction.product:
                lines.append(f"   🛍️ Product: {interaction.product.name}")
            elif interaction.product_id:
                lines.append(f"   🛍️ Product ID: {interaction.product_id}")

            lines.append(
                f"   🕐 Time: {interaction.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")

            if interaction.session_id:
                lines.append(f"   🔗 Session: {interaction.session_id[:8]}...")

            lines.append("")

        return "\n".join(lines)

    async def _analyze_preferences(self, user, purchases, interactions) -> str:
        """Analyze user preferences based on behavior"""
        lines = [
            f"🔍 **Preference Analysis for {user.first_name} {user.last_name}**"]
        lines.append("=" * 60)
        lines.append("")

        # Analyze purchase patterns
        if purchases:
            lines.append("🛒 **Purchase Pattern Analysis:**")

            # Category preferences
            category_counts = {}
            brand_counts = {}
            price_sum = 0

            for purchase in purchases:
                if purchase.product.category:
                    cat_name = purchase.product.category.name
                    category_counts[cat_name] = category_counts.get(cat_name,
                                                                    0) + purchase.quantity

                if purchase.product.brand:
                    brand_counts[purchase.product.brand] = brand_counts.get(
                        purchase.product.brand, 0) + purchase.quantity

                price_sum += purchase.price_paid * purchase.quantity

            # Top categories
            if category_counts:
                top_categories = sorted(category_counts.items(),
                                        key=lambda x: x[1], reverse=True)[:5]
                lines.append("   📂 **Preferred Categories:**")
                for cat, count in top_categories:
                    percentage = (count / sum(category_counts.values())) * 100
                    lines.append(
                        f"      • {cat}: {count} items ({percentage:.1f}%)")

            # Top brands
            if brand_counts:
                top_brands = sorted(brand_counts.items(), key=lambda x: x[1],
                                    reverse=True)[:5]
                lines.append("   🏪 **Preferred Brands:**")
                for brand, count in top_brands:
                    percentage = (count / sum(brand_counts.values())) * 100
                    lines.append(
                        f"      • {brand}: {count} items ({percentage:.1f}%)")

            # Spending analysis
            avg_order_value = price_sum / len(purchases) if purchases else 0
            lines.append(
                f"   💰 **Average Order Value:** ${avg_order_value:.2f}")

            # Price range preference
            prices = [p.price_paid for p in purchases]
            if prices:
                min_price, max_price = min(prices), max(prices)
                avg_price = sum(prices) / len(prices)
                lines.append(
                    f"   💸 **Price Range:** ${min_price:.2f} - ${max_price:.2f} (avg: ${avg_price:.2f})")

        lines.append("")

        # Analyze interaction patterns
        if interactions:
            lines.append("👆 **Interaction Pattern Analysis:**")

            interaction_counts = {}
            for interaction in interactions:
                interaction_counts[
                    interaction.interaction_type] = interaction_counts.get(
                    interaction.interaction_type, 0) + 1

            total_interactions = sum(interaction_counts.values())
            for itype, count in interaction_counts.items():
                percentage = (count / total_interactions) * 100
                lines.append(
                    f"   • {itype.title()}: {count} ({percentage:.1f}%)")

        lines.append("")

        # Current explicit preferences
        if user.preferences:
            lines.append("🎯 **Current Explicit Preferences:**")
            for key, value in user.preferences.items():
                if value:
                    if isinstance(value, list):
                        lines.append(
                            f"   • {key}: {', '.join(map(str, value))}")
                    else:
                        lines.append(f"   • {key}: {value}")

        # Recommendations for preference updates
        lines.append("")
        lines.append("💡 **Suggested Preference Updates:**")

        if purchases and category_counts:
            top_category = max(category_counts, key=category_counts.get)
            lines.append(
                f"   • Consider adding '{top_category}' to preferred categories")

        if purchases and brand_counts:
            top_brand = max(brand_counts, key=brand_counts.get)
            lines.append(
                f"   • Consider adding '{top_brand}' to preferred brands")

        return "\n".join(lines)

    def _analyze_spending_patterns(self, purchases) -> str:
        """Analyze user spending patterns"""
        lines = [f"💰 **Spending Analysis** ({len(purchases)} purchases)"]
        lines.append("=" * 40)
        lines.append("")

        # Calculate basic statistics
        total_spent = sum(p.price_paid * p.quantity for p in purchases)
        total_items = sum(p.quantity for p in purchases)
        avg_order_value = total_spent / len(purchases) if purchases else 0

        lines.append(f"💸 **Total Spent:** ${total_spent:.2f}")
        lines.append(f"📦 **Total Items:** {total_items}")
        lines.append(f"📊 **Average Order Value:** ${avg_order_value:.2f}")
        lines.append("")

        # Price distribution
        prices = [p.price_paid for p in purchases]
        if prices:
            lines.append("📈 **Price Distribution:**")
            lines.append(f"   • Minimum: ${min(prices):.2f}")
            lines.append(f"   • Maximum: ${max(prices):.2f}")
            lines.append(f"   • Average: ${sum(prices) / len(prices):.2f}")

            # Price ranges
            budget_count = sum(1 for p in prices if p < 25)
            mid_count = sum(1 for p in prices if 25 <= p < 100)
            premium_count = sum(1 for p in prices if p >= 100)

            lines.append("")
            lines.append("💎 **Spending Preferences:**")
            lines.append(
                f"   • Budget items (<$25): {budget_count} ({budget_count / len(prices) * 100:.1f}%)")
            lines.append(
                f"   • Mid-range ($25-$100): {mid_count} ({mid_count / len(prices) * 100:.1f}%)")
            lines.append(
                f"   • Premium (>$100): {premium_count} ({premium_count / len(prices) * 100:.1f}%)")

        # Monthly spending trend (if we have dates)
        from collections import defaultdict
        monthly_spending = defaultdict(float)

        for purchase in purchases:
            month_key = purchase.purchase_date.strftime('%Y-%m')
            monthly_spending[
                month_key] += purchase.price_paid * purchase.quantity

        if len(monthly_spending) > 1:
            lines.append("")
            lines.append("📅 **Monthly Spending Trend:**")
            for month in sorted(monthly_spending.keys())[-6:]:  # Last 6 months
                lines.append(f"   • {month}: ${monthly_spending[month]:.2f}")

        return "\n".join(lines)

    async def _update_user_preferences(self, user_id: int,
                                       preferences: Dict[str, Any]) -> bool:
        """Update user preferences in database"""
        try:
            session = self.postgres.get_session()
            user = session.query(self.postgres.User).filter(
                self.postgres.User.id == user_id).first()

            if user:
                user.preferences = preferences
                session.commit()
                return True
            return False
        except Exception as e:
            logger.error(f"Error updating user preferences: {e}")
            session.rollback()
            return False