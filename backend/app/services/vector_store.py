import os
import json
import faiss
import numpy as np
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Tuple
from pathlib import Path
from app.core.config import VECTOR_INDEX_DIR

class BaseVectorStore(ABC):
    """Abstract Base Class for VectorStore implementations (FAISS, Chroma, Qdrant, etc.)."""

    @abstractmethod
    def add_vectors(self, vectors: np.ndarray, metadata: List[Dict[str, Any]]):
        pass

    @abstractmethod
    def search(self, query_vector: np.ndarray, top_k: int = 5) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def save(self, repo_id: str):
        pass

    @abstractmethod
    def load(self, repo_id: str) -> bool:
        pass

    @abstractmethod
    def delete(self, repo_id: str):
        pass

class FAISSVectorStore(BaseVectorStore):
    """FAISS-based Vector Store implementation using Inner Product (Cosine Similarity)."""

    def __init__(self, dimension: int = 384):
        self.dimension = dimension
        self.index = faiss.IndexFlatIP(dimension) # Inner Product for normalized cosine similarity
        self.metadata_store: List[Dict[str, Any]] = []

    def add_vectors(self, vectors: np.ndarray, metadata: List[Dict[str, Any]]):
        if len(vectors) == 0:
            return
        
        # Ensure 2D float32 array
        if vectors.ndim == 1:
            vectors = np.expand_dims(vectors, axis=0)
        vectors = vectors.astype(np.float32)

        self.index.add(vectors)
        self.metadata_store.extend(metadata)

    def search(self, query_vector: np.ndarray, top_k: int = 5) -> List[Dict[str, Any]]:
        if self.index.ntotal == 0:
            return []

        if query_vector.ndim == 1:
            query_vector = np.expand_dims(query_vector, axis=0)
        query_vector = query_vector.astype(np.float32)

        actual_k = min(top_k, self.index.ntotal)
        scores, indices = self.index.search(query_vector, actual_k)

        results = []
        for i, idx in enumerate(indices[0]):
            if idx < 0 or idx >= len(self.metadata_store):
                continue
            meta = self.metadata_store[idx].copy()
            # Convert inner product score to percentage/similarity score (0.0 to 1.0)
            raw_score = float(scores[0][i])
            meta["similarity_score"] = round(max(0.0, min(1.0, raw_score)), 4)
            results.append(meta)

        return results

    def _get_repo_dir(self, repo_id: str) -> Path:
        repo_dir = VECTOR_INDEX_DIR / repo_id
        repo_dir.mkdir(parents=True, exist_ok=True)
        return repo_dir

    def save(self, repo_id: str):
        repo_dir = self._get_repo_dir(repo_id)
        index_file = repo_dir / "faiss_index.bin"
        meta_file = repo_dir / "metadata.json"

        faiss.write_index(self.index, str(index_file))
        with open(meta_file, "w", encoding="utf-8") as f:
            json.dump(self.metadata_store, f, indent=2)

    def load(self, repo_id: str) -> bool:
        repo_dir = VECTOR_INDEX_DIR / repo_id
        index_file = repo_dir / "faiss_index.bin"
        meta_file = repo_dir / "metadata.json"

        if not index_file.exists() or not meta_file.exists():
            return False

        try:
            self.index = faiss.read_index(str(index_file))
            with open(meta_file, "r", encoding="utf-8") as f:
                self.metadata_store = json.load(f)
            return True
        except Exception as e:
            print(f"Error loading FAISS index for {repo_id}: {e}")
            return False

    def delete(self, repo_id: str):
        repo_dir = VECTOR_INDEX_DIR / repo_id
        if repo_dir.exists():
            import shutil
            shutil.rmtree(repo_dir, ignore_errors=True)
