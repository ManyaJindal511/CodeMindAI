import sys
import numpy as np
import pytest
from pathlib import Path

# Add backend directory to sys.path
backend_path = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from app.services.chunker import chunk_file_content, compute_hash
from app.services.embedding_service import EmbeddingService
from app.services.vector_store import FAISSVectorStore
from app.parsers.python_parser import PythonParser
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

class MockObj:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)

def test_code_chunker():
    content = """class AuthManager:
    def login(self, username, password):
        # Authenticate user
        return True

def handle_request(req):
    return "OK"
"""
    classes = [MockObj(name="AuthManager", start_line=1, end_line=4)]
    functions = [
        MockObj(name="login", class_name="AuthManager", start_line=2, end_line=4),
        MockObj(name="handle_request", class_name=None, start_line=6, end_line=7),
    ]

    chunks = chunk_file_content(
        file_id="f1",
        repository_id="r1",
        file_path="auth/manager.py",
        language="Python",
        content=content,
        classes=classes,
        functions=functions,
    )

    assert len(chunks) >= 2
    func_chunk = next(c for c in chunks if c["function_name"] == "login")
    assert func_chunk["file_path"] == "auth/manager.py"
    assert "AuthManager" in func_chunk["class_name"]
    assert "content_hash" in func_chunk
    assert func_chunk["content_hash"] == compute_hash(func_chunk["content"])

def test_embedding_service():
    service = EmbeddingService()
    texts = ["def authenticate_user(token): pass", "class DatabaseConnection: pass"]
    
    embeddings = service.generate_embeddings(texts)
    assert isinstance(embeddings, np.ndarray)
    assert embeddings.shape == (2, 384)

    # Check normalization (L2 norm ~ 1.0)
    norm = np.linalg.norm(embeddings[0])
    assert abs(norm - 1.0) < 1e-4

def test_faiss_vector_store(tmp_path):
    store = FAISSVectorStore(dimension=384)
    v1 = np.random.randn(384).astype(np.float32)
    v1 /= np.linalg.norm(v1)
    
    v2 = np.random.randn(384).astype(np.float32)
    v2 /= np.linalg.norm(v2)

    meta = [
        {"chunk_id": "c1", "file_path": "auth.py", "code_snippet": "login()"},
        {"chunk_id": "c2", "file_path": "db.py", "code_snippet": "connect()"},
    ]

    store.add_vectors(np.array([v1, v2]), meta)
    assert store.index.ntotal == 2

    # Query v1
    results = store.search(v1, top_k=1)
    assert len(results) == 1
    assert results[0]["chunk_id"] == "c1"
    assert results[0]["similarity_score"] > 0.9

def test_semantic_search_api():
    # Ingest a sample ZIP with authentication and DB logic
    import io, zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("auth.py", "class AuthController:\n    def authenticate_user(token):\n        return True\n")
        z.writestr("database.py", "class DBConfig:\n    def connect_db():\n        return 'Connected'\n")
    buf.seek(0)

    res = client.post(
        "/api/repositories/upload",
        files={"file": ("search_repo.zip", buf.read(), "application/zip")}
    )
    assert res.status_code == 201
    repo_id = res.json()["id"]

    # Test search endpoint
    search_res = client.post(
        f"/api/repositories/{repo_id}/search",
        json={"query": "How does authentication work?", "top_k": 3}
    )
    assert search_res.status_code == 200
    results = search_res.json()
    assert len(results) > 0
    assert any("auth.py" in r["file_path"] for r in results)

    # Clean up repository
    client.delete(f"/api/repositories/{repo_id}")
