import numpy as np
from typing import List, Dict, Any, Union, Optional
from sentence_transformers import SentenceTransformer
import torch
from config.settings import settings
from utils.logger import logger


class EmbeddingService:
    def __init__(self):
        self.model_name = settings.embedding_model
        self.batch_size = settings.embedding_batch_size
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = None
        self.dimension = settings.faiss_dimension

        self._load_model()

    def _load_model(self):
        """Load the embedding model"""
        try:
            logger.info(f"Loading embedding model: {self.model_name}")
            self.model = SentenceTransformer(self.model_name,
                                             device=self.device)

            # Verify model dimension matches configuration
            test_embedding = self.model.encode(["test"], convert_to_numpy=True)
            actual_dimension = test_embedding.shape[1]

            if actual_dimension != self.dimension:
                logger.warning(
                    f"Model dimension ({actual_dimension}) differs from config ({self.dimension})")
                # Update configuration to match model
                self.dimension = actual_dimension

            logger.info(
                f"Embedding model loaded successfully. Dimension: {self.dimension}, Device: {self.device}")
        except Exception as e:
            logger.error(f"Error loading embedding model: {e}")
            raise

    async def encode_text(self, texts: Union[str, List[str]],
                          normalize: bool = True) -> np.ndarray:
        """Encode text(s) into embeddings"""
        try:
            if isinstance(texts, str):
                texts = [texts]

            # Encode texts in batches
            embeddings = []
            for i in range(0, len(texts), self.batch_size):
                batch = texts[i:i + self.batch_size]
                batch_embeddings = self.model.encode(
                    batch,
                    convert_to_numpy=True,
                    normalize_embeddings=normalize,
                    show_progress_bar=False
                )
                embeddings.append(batch_embeddings)

            if embeddings:
                return np.vstack(embeddings)
            else:
                return np.array([]).reshape(0, self.dimension)

        except Exception as e:
            logger.error(f"Error encoding texts: {e}")
            raise

    async def encode_product(self, product_data: Dict[str, Any]) -> np.ndarray:
        """Generate embedding for a product"""
        try:
            # Create comprehensive product text
            product_text = self._create_product_text(product_data)
            embedding = await self.encode_text(product_text)
            return embedding[0] if len(embedding) > 0 else np.zeros(
                self.dimension)
        except Exception as e:
            logger.error(
                f"Error encoding product {product_data.get('id', 'unknown')}: {e}")
            return np.zeros(self.dimension)

    def _create_product_text(self, product_data: Dict[str, Any]) -> str:
        """Create comprehensive text representation of a product"""
        text_parts = []

        # Product name (most important)
        if product_data.get("name"):
            text_parts.append(f"Product: {product_data['name']}")

        # Brand
        if product_data.get("brand"):
            text_parts.append(f"Brand: {product_data['brand']}")

        # Category
        if product_data.get("category_name"):
            text_parts.append(f"Category: {product_data['category_name']}")

        # Description
        if product_data.get("description"):
            # Clean and truncate description
            description = product_data["description"].strip()
            if len(description) > 500:
                description = description[:500] + "..."
            text_parts.append(f"Description: {description}")

        # Attributes
        if product_data.get("attributes"):
            attr_text = []
            for key, value in product_data["attributes"].items():
                if value:
                    attr_text.append(f"{key}: {value}")
            if attr_text:
                text_parts.append("Attributes: " + ", ".join(attr_text))

        # Tags
        if product_data.get("tags"):
            tags = [str(tag) for tag in product_data["tags"] if tag]
            if tags:
                text_parts.append(f"Tags: {', '.join(tags)}")

        # Price information (categorical)
        if product_data.get("price"):
            price = float(product_data["price"])
            if price < 25:
                price_category = "budget-friendly"
            elif price < 100:
                price_category = "mid-range"
            elif price < 500:
                price_category = "premium"
            else:
                price_category = "luxury"
            text_parts.append(f"Price range: {price_category}")

        return " ".join(text_parts)

    async def encode_user_preferences(self,
                                      user_data: Dict[str, Any]) -> np.ndarray:
        """Generate embedding for user preferences"""
        try:
            user_text = self._create_user_preference_text(user_data)
            embedding = await self.encode_text(user_text)
            return embedding[0] if len(embedding) > 0 else np.zeros(
                self.dimension)
        except Exception as e:
            logger.error(
                f"Error encoding user preferences for user {user_data.get('id', 'unknown')}: {e}")
            return np.zeros(self.dimension)

    def _create_user_preference_text(self, user_data: Dict[str, Any]) -> str:
        """Create text representation of user preferences"""
        text_parts = []

        # Demographics
        if user_data.get("age"):
            age = user_data["age"]
            if age < 25:
                age_group = "young adult"
            elif age < 35:
                age_group = "millennial"
            elif age < 50:
                age_group = "middle-aged"
            else:
                age_group = "mature"
            text_parts.append(f"Age group: {age_group}")

        if user_data.get("gender"):
            text_parts.append(f"Gender: {user_data['gender']}")

        if user_data.get("location"):
            text_parts.append(f"Location: {user_data['location']}")

        # Explicit preferences
        if user_data.get("preferences"):
            prefs = user_data["preferences"]

            # Preferred categories
            if prefs.get("preferred_categories"):
                categories = ", ".join(prefs["preferred_categories"])
                text_parts.append(f"Preferred categories: {categories}")

            # Preferred brands
            if prefs.get("preferred_brands"):
                brands = ", ".join(prefs["preferred_brands"])
                text_parts.append(f"Preferred brands: {brands}")

            # Price preferences
            if prefs.get("price_range"):
                price_range = prefs["price_range"]
                text_parts.append(f"Price preference: {price_range}")

            # Style preferences
            if prefs.get("style_preferences"):
                styles = ", ".join(prefs["style_preferences"])
                text_parts.append(f"Style preferences: {styles}")

            # Other preferences
            for key, value in prefs.items():
                if key not in ["preferred_categories", "preferred_brands",
                               "price_range", "style_preferences"] and value:
                    text_parts.append(f"{key}: {value}")

        return " ".join(
            text_parts) if text_parts else "general user preferences"

    async def encode_purchase_history(self, purchase_history: List[
        Dict[str, Any]]) -> np.ndarray:
        """Generate embedding from user's purchase history"""
        try:
            if not purchase_history:
                return np.zeros(self.dimension)

            # Create text from purchase history
            purchased_items = []
            for purchase in purchase_history[-20:]:  # Use last 20 purchases
                if purchase.get("product_name"):
                    purchased_items.append(purchase["product_name"])
                if purchase.get("category_name"):
                    purchased_items.append(purchase["category_name"])
                if purchase.get("brand"):
                    purchased_items.append(purchase["brand"])

            if purchased_items:
                history_text = f"Previously purchased: {', '.join(set(purchased_items))}"
                embedding = await self.encode_text(history_text)
                return embedding[0]
            else:
                return np.zeros(self.dimension)

        except Exception as e:
            logger.error(f"Error encoding purchase history: {e}")
            return np.zeros(self.dimension)

    async def compute_user_profile_embedding(
            self,
            user_data: Dict[str, Any],
            purchase_history: List[Dict[str, Any]] = None,
            interaction_history: List[Dict[str, Any]] = None
    ) -> np.ndarray:
        """Compute comprehensive user profile embedding"""
        try:
            embeddings = []
            weights = []

            # User preferences embedding (weight: 0.4)
            pref_embedding = await self.encode_user_preferences(user_data)
            embeddings.append(pref_embedding)
            weights.append(0.4)

            # Purchase history embedding (weight: 0.5)
            if purchase_history:
                purchase_embedding = await self.encode_purchase_history(
                    purchase_history)
                embeddings.append(purchase_embedding)
                weights.append(0.5)

            # Interaction history embedding (weight: 0.1)
            if interaction_history:
                interaction_embedding = await self.encode_interaction_history(
                    interaction_history)
                embeddings.append(interaction_embedding)
                weights.append(0.1)

            if embeddings:
                # Weighted average of embeddings
                weighted_embeddings = [emb * weight for emb, weight in
                                       zip(embeddings, weights)]
                combined_embedding = np.sum(weighted_embeddings, axis=0)

                # Normalize the result
                norm = np.linalg.norm(combined_embedding)
                if norm > 0:
                    combined_embedding = combined_embedding / norm

                return combined_embedding
            else:
                return np.zeros(self.dimension)

        except Exception as e:
            logger.error(f"Error computing user profile embedding: {e}")
            return np.zeros(self.dimension)

    async def encode_interaction_history(self, interaction_history: List[
        Dict[str, Any]]) -> np.ndarray:
        """Generate embedding from user's interaction history"""
        try:
            if not interaction_history:
                return np.zeros(self.dimension)

            # Analyze interaction patterns
            viewed_items = []
            clicked_items = []

            for interaction in interaction_history[
                               -50:]:  # Use last 50 interactions
                if interaction.get("product_name"):
                    if interaction.get("interaction_type") == "view":
                        viewed_items.append(interaction["product_name"])
                    elif interaction.get("interaction_type") == "click":
                        clicked_items.append(interaction["product_name"])

            interaction_text_parts = []
            if viewed_items:
                interaction_text_parts.append(
                    f"Recently viewed: {', '.join(set(viewed_items[-10:]))}")
            if clicked_items:
                interaction_text_parts.append(
                    f"Recently clicked: {', '.join(set(clicked_items[-5:]))}")

            if interaction_text_parts:
                interaction_text = " ".join(interaction_text_parts)
                embedding = await self.encode_text(interaction_text)
                return embedding[0]
            else:
                return np.zeros(self.dimension)

        except Exception as e:
            logger.error(f"Error encoding interaction history: {e}")
            return np.zeros(self.dimension)

    async def encode_search_query(self, query: str, context: Optional[
        Dict[str, Any]] = None) -> np.ndarray:
        """Encode search query with optional context"""
        try:
            query_parts = [query]

            # Add context if provided
            if context:
                if context.get("category"):
                    query_parts.append(f"in {context['category']} category")
                if context.get("brand"):
                    query_parts.append(f"from {context['brand']} brand")
                if context.get("price_range"):
                    query_parts.append(
                        f"in {context['price_range']} price range")

            enhanced_query = " ".join(query_parts)
            embedding = await self.encode_text(enhanced_query)
            return embedding[0] if len(embedding) > 0 else np.zeros(
                self.dimension)

        except Exception as e:
            logger.error(f"Error encoding search query '{query}': {e}")
            return np.zeros(self.dimension)

    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the embedding model"""
        return {
            "model_name": self.model_name,
            "dimension": self.dimension,
            "device": self.device,
            "batch_size": self.batch_size
        }