import os
import pickle
import numpy as np
import faiss
from typing import List, Dict, Any, Tuple, Optional
from config.settings import settings
from utils.logger import logger


class FaissConnector:
    def __init__(self):
        self.dimension = settings.faiss_dimension
        self.index_path = settings.faiss_index_path
        self.product_index = None
        self.user_index = None
        self.product_id_map = {}  # Maps internal FAISS IDs to product IDs
        self.user_id_map = {}  # Maps internal FAISS IDs to user IDs

        # Ensure index directory exists
        os.makedirs(self.index_path, exist_ok=True)

        self._initialize_indices()

    def _initialize_indices(self):
        """Initialize FAISS indices"""
        try:
            # Load existing indices or create new ones
            self._load_or_create_product_index()
            self._load_or_create_user_index()
            logger.info("FAISS indices initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing FAISS indices: {e}")

    def _load_or_create_product_index(self):
        """Load existing product index or create new one"""
        product_index_file = os.path.join(self.index_path,
                                          "product_index.faiss")
        product_map_file = os.path.join(self.index_path, "product_id_map.pkl")

        if os.path.exists(product_index_file) and os.path.exists(
                product_map_file):
            try:
                self.product_index = faiss.read_index(product_index_file)
                with open(product_map_file, 'rb') as f:
                    self.product_id_map = pickle.load(f)
                logger.info(
                    f"Loaded existing product index with {self.product_index.ntotal} vectors")
            except Exception as e:
                logger.error(f"Error loading product index: {e}")
                self._create_new_product_index()
        else:
            self._create_new_product_index()

    def _create_new_product_index(self):
        """Create new product index"""
        # Use IndexFlatIP for cosine similarity (after L2 normalization)
        self.product_index = faiss.IndexFlatIP(self.dimension)
        self.product_id_map = {}
        logger.info("Created new product FAISS index")

    def _load_or_create_user_index(self):
        """Load existing user index or create new one"""
        user_index_file = os.path.join(self.index_path, "user_index.faiss")
        user_map_file = os.path.join(self.index_path, "user_id_map.pkl")

        if os.path.exists(user_index_file) and os.path.exists(user_map_file):
            try:
                self.user_index = faiss.read_index(user_index_file)
                with open(user_map_file, 'rb') as f:
                    self.user_id_map = pickle.load(f)
                logger.info(
                    f"Loaded existing user index with {self.user_index.ntotal} vectors")
            except Exception as e:
                logger.error(f"Error loading user index: {e}")
                self._create_new_user_index()
        else:
            self._create_new_user_index()

    def _create_new_user_index(self):
        """Create new user index"""
        self.user_index = faiss.IndexFlatIP(self.dimension)
        self.user_id_map = {}
        logger.info("Created new user FAISS index")

    def _normalize_vectors(self, vectors: np.ndarray) -> np.ndarray:
        """Normalize vectors for cosine similarity"""
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        norms[norms == 0] = 1  # Avoid division by zero
        return vectors / norms

    # Product Vector Operations
    async def add_product_vector(self, product_id: int,
                                 embedding: np.ndarray) -> bool:
        """Add or update product vector"""
        try:
            if embedding.shape[0] != self.dimension:
                logger.error(
                    f"Embedding dimension mismatch: expected {self.dimension}, got {embedding.shape[0]}")
                return False

            # Normalize for cosine similarity
            embedding = self._normalize_vectors(embedding.reshape(1, -1))

            # Check if product already exists
            if product_id in self.product_id_map.values():
                # Update existing vector
                internal_id = next(k for k, v in self.product_id_map.items() if
                                   v == product_id)
                # FAISS doesn't support direct updates, so we rebuild
                await self._rebuild_product_index_with_update(product_id,
                                                              embedding[0])
            else:
                # Add new vector
                internal_id = self.product_index.ntotal
                self.product_index.add(embedding)
                self.product_id_map[internal_id] = product_id

            return True
        except Exception as e:
            logger.error(
                f"Error adding product vector for product {product_id}: {e}")
            return False

    async def add_product_vectors_bulk(self, product_embeddings: List[
        Tuple[int, np.ndarray]]) -> bool:
        """Add multiple product vectors at once"""
        try:
            embeddings = []
            for product_id, embedding in product_embeddings:
                if embedding.shape[0] != self.dimension:
                    logger.warning(
                        f"Skipping product {product_id}: dimension mismatch")
                    continue

                internal_id = self.product_index.ntotal + len(embeddings)
                self.product_id_map[internal_id] = product_id
                embeddings.append(embedding)

            if embeddings:
                embeddings_array = np.vstack(embeddings)
                embeddings_array = self._normalize_vectors(embeddings_array)
                self.product_index.add(embeddings_array)
                logger.info(
                    f"Added {len(embeddings)} product vectors to FAISS index")

            return True
        except Exception as e:
            logger.error(f"Error adding product vectors in bulk: {e}")
            return False

    async def search_similar_products(
            self,
            query_embedding: np.ndarray,
            k: int = 10,
            exclude_ids: Optional[List[int]] = None
    ) -> List[Tuple[int, float]]:
        """Search for similar products"""
        try:
            if self.product_index.ntotal == 0:
                return []

            # Normalize query embedding
            query_embedding = self._normalize_vectors(
                query_embedding.reshape(1, -1))

            # Search with more results to account for exclusions
            search_k = min(k * 2,
                           self.product_index.ntotal) if exclude_ids else k
            distances, indices = self.product_index.search(query_embedding,
                                                           search_k)

            results = []
            exclude_set = set(exclude_ids) if exclude_ids else set()

            for i, (distance, internal_id) in enumerate(
                    zip(distances[0], indices[0])):
                if internal_id == -1:  # FAISS returns -1 for invalid results
                    continue

                product_id = self.product_id_map.get(internal_id)
                if product_id is None or product_id in exclude_set:
                    continue

                # Convert distance to similarity score (since we use normalized vectors)
                similarity_score = float(distance)
                results.append((product_id, similarity_score))

                if len(results) >= k:
                    break

            return results
        except Exception as e:
            logger.error(f"Error searching similar products: {e}")
            return []

    # User Vector Operations
    async def add_user_vector(self, user_id: int,
                              embedding: np.ndarray) -> bool:
        """Add or update user vector"""
        try:
            if embedding.shape[0] != self.dimension:
                logger.error(
                    f"Embedding dimension mismatch: expected {self.dimension}, got {embedding.shape[0]}")
                return False

            embedding = self._normalize_vectors(embedding.reshape(1, -1))

            if user_id in self.user_id_map.values():
                await self._rebuild_user_index_with_update(user_id,
                                                           embedding[0])
            else:
                internal_id = self.user_index.ntotal
                self.user_index.add(embedding)
                self.user_id_map[internal_id] = user_id

            return True
        except Exception as e:
            logger.error(f"Error adding user vector for user {user_id}: {e}")
            return False

    async def search_similar_users(
            self,
            query_embedding: np.ndarray,
            k: int = 10,
            exclude_ids: Optional[List[int]] = None
    ) -> List[Tuple[int, float]]:
        """Search for similar users"""
        try:
            if self.user_index.ntotal == 0:
                return []

            query_embedding = self._normalize_vectors(
                query_embedding.reshape(1, -1))
            search_k = min(k * 2, self.user_index.ntotal) if exclude_ids else k
            distances, indices = self.user_index.search(query_embedding,
                                                        search_k)

            results = []
            exclude_set = set(exclude_ids) if exclude_ids else set()

            for distance, internal_id in zip(distances[0], indices[0]):
                if internal_id == -1:
                    continue

                user_id = self.user_id_map.get(internal_id)
                if user_id is None or user_id in exclude_set:
                    continue

                similarity_score = float(distance)
                results.append((user_id, similarity_score))

                if len(results) >= k:
                    break

            return results
        except Exception as e:
            logger.error(f"Error searching similar users: {e}")
            return []

    # Utility Methods
    async def _rebuild_product_index_with_update(self, product_id: int,
                                                 new_embedding: np.ndarray):
        """Rebuild product index with updated embedding"""
        try:
            # Get all current vectors except the one being updated
            all_vectors = []
            new_id_map = {}
            new_internal_id = 0

            for internal_id, pid in self.product_id_map.items():
                if pid == product_id:
                    # Use new embedding
                    all_vectors.append(new_embedding)
                else:
                    # Get existing vector
                    vector = self.product_index.reconstruct(internal_id)
                    all_vectors.append(vector)

                new_id_map[new_internal_id] = pid
                new_internal_id += 1

            # Rebuild index
            if all_vectors:
                embeddings_array = np.vstack(all_vectors)
                self.product_index = faiss.IndexFlatIP(self.dimension)
                self.product_index.add(embeddings_array)
                self.product_id_map = new_id_map
        except Exception as e:
            logger.error(f"Error rebuilding product index: {e}")

    async def _rebuild_user_index_with_update(self, user_id: int,
                                              new_embedding: np.ndarray):
        """Rebuild user index with updated embedding"""
        try:
            all_vectors = []
            new_id_map = {}
            new_internal_id = 0

            for internal_id, uid in self.user_id_map.items():
                if uid == user_id:
                    all_vectors.append(new_embedding)
                else:
                    vector = self.user_index.reconstruct(internal_id)
                    all_vectors.append(vector)

                new_id_map[new_internal_id] = uid
                new_internal_id += 1

            if all_vectors:
                embeddings_array = np.vstack(all_vectors)
                self.user_index = faiss.IndexFlatIP(self.dimension)
                self.user_index.add(embeddings_array)
                self.user_id_map = new_id_map
        except Exception as e:
            logger.error(f"Error rebuilding user index: {e}")

    # Persistence Methods
    async def save_indices(self) -> bool:
        """Save FAISS indices and mappings to disk"""
        try:
            # Save product index
            product_index_file = os.path.join(self.index_path,
                                              "product_index.faiss")
            product_map_file = os.path.join(self.index_path,
                                            "product_id_map.pkl")

            faiss.write_index(self.product_index, product_index_file)
            with open(product_map_file, 'wb') as f:
                pickle.dump(self.product_id_map, f)

            # Save user index
            user_index_file = os.path.join(self.index_path, "user_index.faiss")
            user_map_file = os.path.join(self.index_path, "user_id_map.pkl")

            faiss.write_index(self.user_index, user_index_file)
            with open(user_map_file, 'wb') as f:
                pickle.dump(self.user_id_map, f)

            logger.info("FAISS indices saved successfully")
            return True
        except Exception as e:
            logger.error(f"Error saving FAISS indices: {e}")
            return False

    async def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the FAISS indices"""
        return {
            "product_vectors": self.product_index.ntotal,
            "user_vectors": self.user_index.ntotal,
            "dimension": self.dimension,
            "index_path": self.index_path
        }