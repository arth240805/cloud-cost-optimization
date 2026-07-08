# Import os for file paths, pickle for serialization, typing for type hints, numpy for array operations
import os, pickle
from typing import List, Tuple, Optional
import numpy as np
from AI.config import config
from AI.embeddings import get_embedding_provider, EmbeddingProvider

# FAISS-based vector store for document embeddings with similarity search capabilities
class VectorStore:
    def __init__(self, embedding_provider=None):
        self._embedder_provider = embedding_provider  # Optional custom embedding provider
        self._embedder = None  # Lazy-loaded embedder instance
        self._index = None  # FAISS index for vector search
        self._documents = []  # Stored document texts
        self._metadata = []  # Metadata for each document
        self._dimension = 4096  # Default embedding dimension
        self._initialized = False  # Whether the index has been initialized
        self._faiss = None  # Lazy-loaded faiss module

    # Lazy-load the embedding provider and set the dimension
    def _get_embedder(self):
        if self._embedder is None:
            self._embedder = self._embedder_provider or get_embedding_provider()
            self._dimension = self._embedder.dimension
        return self._embedder

    @property
    def is_initialized(self):
        return self._initialized and self._index is not None

    @property
    def document_count(self):
        return len(self._documents)

    # Ensure the FAISS index is created (L2 distance index)
    def _ensure_index(self):
        if self._index is not None:
            return
        import faiss
        self._index = faiss.IndexFlatL2(self._dimension)
        self._initialized = True

    # Add documents (texts) with optional metadata to the vector store
    def add_documents(self, texts, metadatas=None):
        if not texts:
            return
        self._ensure_index()
        embedder = self._get_embedder()
        # Generate embeddings for all texts and add to FAISS index
        emb_array = np.array(embedder.embed(texts), dtype=np.float32)
        import faiss
        self._index.add(emb_array)
        self._documents.extend(texts)
        self._metadata.extend(metadatas or [{} for _ in texts])

    # Search for documents similar to the query, returning (text, metadata, score) tuples
    def similarity_search(self, query, k=None):
        if not self.is_initialized or self.document_count == 0:
            return []
        k = min(k or config.TOP_K_RESULTS, self.document_count)
        # Embed the query and search the FAISS index
        query_array = np.array(self._get_embedder().embed([query]), dtype=np.float32)
        import faiss
        distances, indices = self._index.search(query_array, k)
        # Convert L2 distances to similarity scores (1 / (1 + distance))
        results = []
        for i, idx in enumerate(indices[0]):
            if 0 <= idx < len(self._documents):
                score = 1.0 / (1.0 + float(distances[0][i]))
                results.append((self._documents[idx], self._metadata[idx], score))
        return results

    # Save the vector store (FAISS index + documents/metadata) to disk
    def save(self, path=None):
        save_path = path or config.VECTOR_STORE_PATH
        os.makedirs(save_path, exist_ok=True)
        import faiss
        faiss.write_index(self._index, os.path.join(save_path, "index.faiss"))
        with open(os.path.join(save_path, "documents.pkl"), "wb") as f:
            pickle.dump({
                "documents": self._documents,
                "metadata": self._metadata,
                "dimension": self._dimension
            }, f)

    # Load the vector store from disk; returns True on success, False if files don't exist
    def load(self, path=None):
        load_path = path or config.VECTOR_STORE_PATH
        index_file = os.path.join(load_path, "index.faiss")
        data_file = os.path.join(load_path, "documents.pkl")
        if not os.path.exists(index_file) or not os.path.exists(data_file):
            return False
        try:
            import faiss
            self._index = faiss.read_index(index_file)
            with open(data_file, "rb") as f:
                data = pickle.load(f)
                self._documents = data["documents"]
                self._metadata = data["metadata"]
                self._dimension = data["dimension"]
            self._initialized = True
            return True
        except:
            return False

    # Clear all data from the vector store
    def clear(self):
        self._index = None
        self._documents = []
        self._metadata = []
        self._initialized = False

# Module-level singleton vector store instance
_vector_store = None

# Get or create the singleton vector store, attempting to load from disk
def get_vector_store():
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
        try:
            if not _vector_store.load():
                print("[VectorStore] No existing store found. Will create on first use.")
        except Exception as e:
            print(f"[VectorStore] Load failed: {e}")
    return _vector_store