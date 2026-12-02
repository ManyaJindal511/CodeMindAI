from typing import Dict, List, Tuple

from app.core.config import RAG_CONTEXT_CHUNKS, RAG_CONTEXT_MAX_CHARS
from app.services.llm_service import LLMService
from app.services.retrieval_service import RetrievalService


class RAGService:
    def __init__(self, retrieval: RetrievalService | None = None, llm: LLMService | None = None):
        self.retrieval = retrieval or RetrievalService()
        self.llm = llm or LLMService()

    def answer(self, db, repo_id: str, question: str, history: List[Dict[str, str]]) -> Tuple[str, List[Dict[str, object]]]:
        results = self.retrieval.retrieve(db, repo_id, question, top_k=RAG_CONTEXT_CHUNKS)
        context, sources = self._build_context(results)
        answer = self.llm.answer(question, context, history)
        return answer, sources

    @staticmethod
    def _build_context(results: List[Dict[str, object]]) -> Tuple[str, List[Dict[str, object]]]:
        context_parts = []
        sources = []
        total_chars = 0
        for result in results:
            source = {
                "file_path": result["file_path"],
                "start_line": result["start_line"],
                "end_line": result["end_line"],
                "snippet": result["code_snippet"],
                "chunk_id": result["chunk_id"],
            }
            label = f"[{source['file_path']}:{source['start_line']}-{source['end_line']}]"
            part = f"{label}\n{source['snippet']}"
            if total_chars + len(part) > RAG_CONTEXT_MAX_CHARS and context_parts:
                break
            context_parts.append(part)
            sources.append(source)
            total_chars += len(part)
        return "\n\n".join(context_parts), sources