from abc import ABC, abstractmethod
from typing import Dict, List

import httpx

from app.core.config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL, LLM_PROVIDER

SYSTEM_PROMPT = """You are CodeMind AI, an expert software engineer helping developers understand software repositories.

Answer questions using the provided repository context.
Do not invent files, classes, functions, APIs, dependencies, or behavior.
If the retrieved context is insufficient, clearly state that there is not enough evidence in the indexed repository.
Distinguish between facts directly supported by repository code and reasonable interpretations.
When possible, reference exact files and line ranges.
"""


class BaseLLMService(ABC):
    @abstractmethod
    def answer(self, question: str, context: str, history: List[Dict[str, str]]) -> str:
        raise NotImplementedError


class LLMService(BaseLLMService):
    """Provider-neutral LLM facade. API credentials remain backend-only."""

    def __init__(self, provider: str = LLM_PROVIDER):
        self.provider = provider.lower()

    def answer(self, question: str, context: str, history: List[Dict[str, str]]) -> str:
        if self.provider in {"groq", "openai", "openai-compatible"}:
            return self._openai_compatible_answer(question, context, history)
        return self._grounded_fallback(question, context)

    def _openai_compatible_answer(self, question: str, context: str, history: List[Dict[str, str]]) -> str:
        if not LLM_API_KEY:
            return self._grounded_fallback(question, context)
        messages: List[Dict[str, str]] = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(history[-6:])
        messages.append({"role": "user", "content": f"Repository context:\n{context}\n\nQuestion: {question}"})
        response = httpx.post(
            f"{LLM_BASE_URL.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {LLM_API_KEY}"},
            json={"model": LLM_MODEL, "messages": messages, "temperature": 0.1},
            timeout=60.0,
        )
        if response.is_error:
            try:
                detail = response.json().get("error", {}).get("message", response.text)
            except ValueError:
                detail = response.text
            raise RuntimeError(f"LLM provider error ({response.status_code}): {detail}")
        data = response.json()
        return data["choices"][0]["message"]["content"]

    @staticmethod
    def _grounded_fallback(question: str, context: str) -> str:
        if not context.strip():
            return "I couldn't find sufficient evidence in the indexed repository to answer this confidently."
        blocks = context.split("\n\n")[:3]
        evidence = "\n\n".join(blocks)
        return (
            "I found relevant repository evidence, but no language model provider is configured "
            "to synthesize it into a reliable explanation. I won't guess about the behavior.\n\n"
            f"Evidence for **{question}**:\n\n{evidence}\n\n"
            "Configure `LLM_PROVIDER` and the backend-only `LLM_API_KEY` to enable grounded answers."
        )