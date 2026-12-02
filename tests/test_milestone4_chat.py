import io
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from fastapi.testclient import TestClient

from app.main import app
from app.services.rag_service import RAGService


client = TestClient(app)


def create_chat_repo() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "src/services/AuthService.py",
            "class AuthService:\n    def authenticateUser(self, token):\n        return token == 'valid'\n",
        )
        archive.writestr(
            "src/controllers/UserController.py",
            "from src.services.AuthService import AuthService\n\nclass UserController:\n    def login(self, token):\n        return AuthService().authenticateUser(token)\n",
        )
        archive.writestr("src/config/database.py", "DATABASE_URL = 'sqlite:///app.db'\n")
        archive.writestr("README.md", "# Chat Test Project\nA small authentication service for testing repository chat.\n")
    return buffer.getvalue()


def upload_chat_repo() -> str:
    response = client.post(
        "/api/repositories/upload",
        files={"file": ("chat_repo.zip", create_chat_repo(), "application/zip")},
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_hybrid_exact_identifier_search_and_deduplication():
    repo_id = upload_chat_repo()
    response = client.post(
        f"/api/repositories/{repo_id}/chat",
        json={"message": "Where is UserController?"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["sources"]
    assert payload["sources"][0]["file_path"].endswith("controllers/UserController.py")
    assert len({source["chunk_id"] for source in payload["sources"]}) == len(payload["sources"])
    client.delete(f"/api/repositories/{repo_id}")


def test_chat_citations_and_follow_up_context():
    repo_id = upload_chat_repo()
    first = client.post(
        f"/api/repositories/{repo_id}/chat",
        json={"message": "How does authentication work?"},
    )
    assert first.status_code == 200
    first_payload = first.json()
    assert first_payload["conversation_id"]
    assert any(source["file_path"].endswith("AuthService.py") for source in first_payload["sources"])
    assert all(source["start_line"] <= source["end_line"] for source in first_payload["sources"])

    follow_up = client.post(
        f"/api/repositories/{repo_id}/chat",
        json={
            "message": "Where is the token checked?",
            "conversation_id": first_payload["conversation_id"],
        },
    )
    assert follow_up.status_code == 200
    assert follow_up.json()["conversation_id"] == first_payload["conversation_id"]
    client.delete(f"/api/repositories/{repo_id}")


def test_insufficient_context_fallback(monkeypatch):
    class EmptyRAG:
        def answer(self, db, repo_id, question, history):
            return RAGService().llm._grounded_fallback(question, ""), []

    monkeypatch.setattr("app.api.repositories.RAGService", EmptyRAG)
    repo_id = upload_chat_repo()
    response = client.post(
        f"/api/repositories/{repo_id}/chat",
        json={"message": "What does the quantum scheduler do?"},
    )
    assert response.status_code == 200
    assert "sufficient evidence" in response.json()["answer"]
    client.delete(f"/api/repositories/{repo_id}")


def test_broad_project_question_returns_documentation_sources():
    repo_id = upload_chat_repo()
    response = client.post(
        f"/api/repositories/{repo_id}/chat",
        json={"message": "What does this project do?"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["sources"]
    assert all(source["snippet"] for source in payload["sources"])
    client.delete(f"/api/repositories/{repo_id}")