import numpy as np
from typing import List
from sentence_transformers import SentenceTransformer
from app.core.config import EMBEDDING_MODEL_NAME

class EmbeddingService:
    _instance = None
    _model = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(EmbeddingService, cls).__new__(cls)
            cls._model = SentenceTransformer(EMBEDDING_MODEL_NAME)
        return cls._instance

    def generate_embeddings(self, texts: List[str], batch_size: int = 32) -> np.ndarray:
        """
        Generate L2 normalized embeddings for a list of text strings.
        Returns numpy array of shape (N, dimension) with float32 type.
        """
        if not texts:
            return np.empty((0, 384), dtype=np.float32)

        embeddings = self._model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=False,
            normalize_embeddings=True
        )
        return np.array(embeddings, dtype=np.float32)

    def generate_query_embedding(self, query: str) -> np.ndarray:
        """Generate normalized embedding for a single search query."""
        emb = self._model.encode(
            [query],
            show_progress_bar=False,
            normalize_embeddings=True
        )
        return np.array(emb, dtype=np.float32)

    @property
    def dimension(self) -> int:
        return self._model.get_sentence_embedding_dimension()
