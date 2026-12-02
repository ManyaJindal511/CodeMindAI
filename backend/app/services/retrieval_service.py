import re
from dataclasses import dataclass
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.core.config import (
    RETRIEVAL_CANDIDATE_LIMIT,
    RETRIEVAL_KEYWORD_WEIGHT,
    RETRIEVAL_MIN_SCORE,
    RETRIEVAL_MIN_SEMANTIC_SCORE,
    RETRIEVAL_SEMANTIC_WEIGHT,
)
from app.db.models import CodeChunk
from app.services.indexing_service import perform_semantic_search


@dataclass
class RetrievalConfig:
    keyword_weight: float = RETRIEVAL_KEYWORD_WEIGHT
    semantic_weight: float = RETRIEVAL_SEMANTIC_WEIGHT
    candidate_limit: int = RETRIEVAL_CANDIDATE_LIMIT
    min_score: float = RETRIEVAL_MIN_SCORE
    min_semantic_score: float = RETRIEVAL_MIN_SEMANTIC_SCORE


class RetrievalService:
    """Repository retrieval facade combining lexical and vector search."""

    def __init__(self, config: RetrievalConfig | None = None):
        self.config = config or RetrievalConfig()

    def keyword_search(self, db: Session, repo_id: str, query: str, limit: int) -> List[Dict[str, Any]]:
        stop_words = {
            "a", "an", "and", "are", "do", "does", "for", "how", "is", "project",
            "the", "this", "to", "what", "when", "where", "which", "who", "why", "with",
            "work",
        }
        terms = [
            term.lower()
            for term in re.findall(r"[\w.$/-]+", query)
            if len(term) > 1 and term.lower() not in stop_words
        ]
        if not terms:
            broad_question = any(
                phrase in query.lower()
                for phrase in ("what does", "project", "architecture", "overview", "purpose")
            )
            if not broad_question:
                return []
            documentation = db.query(CodeChunk).filter(CodeChunk.repository_id == repo_id).all()
            results = []
            for chunk in documentation:
                filename = chunk.file_path.lower().rsplit("/", 1)[-1]
                if filename in {"readme", "readme.md", "readme.txt", "overview.md"}:
                    results.append(self._chunk_result(chunk, keyword_score=0.45))
            return results[:limit]

        chunks = db.query(CodeChunk).filter(CodeChunk.repository_id == repo_id).all()
        results = []
        for chunk in chunks:
            path = chunk.file_path.lower()
            class_name = (chunk.class_name or "").lower()
            function_name = (chunk.function_name or "").lower()
            content = chunk.content.lower()
            term_hits = sum(
                term in content or term in path or term in class_name or term in function_name
                for term in terms
            )
            if not term_hits:
                continue
            filename = path.rsplit("/", 1)[-1]
            filename_stem = filename.rsplit(".", 1)[0]
            exact_name = any(
                term in {path, filename, filename_stem, class_name, function_name}
                for term in terms
            )
            identifier_match = any(
                term in {class_name, function_name, filename_stem}
                for term in terms
            )
            score = min(
                1.0,
                (term_hits / len(terms)) * 0.45
                + (0.35 if exact_name else 0.0)
                + (0.20 if identifier_match else 0.0),
            )
            results.append(self._chunk_result(chunk, keyword_score=score))
        return sorted(results, key=lambda result: result["keyword_score"], reverse=True)[:limit]

    def retrieve(self, db: Session, repo_id: str, query: str, top_k: int = 8) -> List[Dict[str, Any]]:
        candidate_limit = max(top_k, self.config.candidate_limit)
        semantic_results = perform_semantic_search(db, repo_id, query, candidate_limit)
        # Semantic search auto-indexes fresh repositories; run lexical search after it
        # so the same request can use the newly persisted CodeChunk records.
        keyword_results = self.keyword_search(db, repo_id, query, candidate_limit)

        merged: Dict[str, Dict[str, Any]] = {}
        for result in keyword_results:
            merged[result["chunk_id"]] = {**result, "semantic_score": 0.0}
        for result in semantic_results:
            chunk_id = result["chunk_id"]
            if chunk_id not in merged:
                merged[chunk_id] = {**result, "keyword_score": 0.0}
            else:
                merged[chunk_id].update(result)

        ranked_results = []
        for result in merged.values():
            keyword_score = result.get("keyword_score", 0.0)
            semantic_score = result.get("similarity_score", result.get("semantic_score", 0.0))
            result["semantic_score"] = semantic_score
            result["retrieval_score"] = round(
                self.config.keyword_weight * keyword_score + self.config.semantic_weight * semantic_score,
                4,
            )
            has_keyword_evidence = result.get("keyword_score", 0.0) > 0
            has_semantic_evidence = semantic_score >= self.config.min_semantic_score
            if result["retrieval_score"] >= self.config.min_score and (has_keyword_evidence or has_semantic_evidence):
                ranked_results.append(result)

        return sorted(ranked_results, key=lambda result: result["retrieval_score"], reverse=True)[:top_k]

    @staticmethod
    def _chunk_result(chunk: CodeChunk, keyword_score: float) -> Dict[str, Any]:
        return {
            "chunk_id": chunk.id,
            "file_path": chunk.file_path,
            "language": chunk.language,
            "class_name": chunk.class_name,
            "function_name": chunk.function_name,
            "start_line": chunk.start_line,
            "end_line": chunk.end_line,
            "code_snippet": chunk.content,
            "keyword_score": round(keyword_score, 4),
        }