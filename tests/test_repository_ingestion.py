import os
import io
import sys
import pytest
import zipfile
from pathlib import Path

# Add backend directory to sys.path
backend_path = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from fastapi.testclient import TestClient
from app.main import app
from app.services.file_scanner import detect_language, count_lines, is_binary_file, scan_repository
from app.services.github_service import parse_github_url

client = TestClient(app)

def create_sample_zip_bytes() -> bytes:
    """Create a sample zip archive in memory."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("test_repo/main.py", "print('Hello CodeMind AI')\ncount = 42\n")
        z.writestr("test_repo/src/App.jsx", "export default function App() { return <h1>Test</h1>; }\n")
        z.writestr("test_repo/README.md", "# Test Repository\nSample markdown docs.\n")
        z.writestr("test_repo/node_modules/ignored.js", "should be ignored")
    buf.seek(0)
    return buf.read()

def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["name"] == "CodeMind AI API"

def test_language_detection():
    assert detect_language("script.py") == "Python"
    assert detect_language("Component.jsx") == "JavaScript (React)"
    assert detect_language("App.tsx") == "TypeScript (React)"
    assert detect_language("styles.css") == "CSS"
    assert detect_language("config.json") == "JSON"

def test_github_url_parsing():
    owner, repo = parse_github_url("https://github.com/octocat/Hello-World")
    assert owner == "octocat"
    assert repo == "Hello-World"

    owner, repo = parse_github_url("https://github.com/fastapi/fastapi.git")
    assert owner == "fastapi"
    assert repo == "fastapi"

def test_zip_upload_and_retrieval(tmp_path):
    zip_bytes = create_sample_zip_bytes()
    
    # Upload sample ZIP
    response = client.post(
        "/api/repositories/upload",
        files={"file": ("sample_repo.zip", zip_bytes, "application/zip")}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "sample_repo"
    assert data["status"] == "completed"
    assert data["total_files"] >= 3
    repo_id = data["id"]

    # Retrieve repository detail
    get_res = client.get(f"/api/repositories/{repo_id}")
    assert get_res.status_code == 200
    repo_detail = get_res.json()
    assert repo_detail["id"] == repo_id
    assert "tree" in repo_detail

    # Retrieve file list
    files_res = client.get(f"/api/repositories/{repo_id}/files")
    assert files_res.status_code == 200
    files_data = files_res.json()
    assert files_data["total_files"] >= 3

    # Ensure node_modules was ignored
    file_paths = [f["path"] for f in files_data["files"]]
    assert not any("node_modules" in p for p in file_paths)

    # Clean up repository via DELETE
    del_res = client.delete(f"/api/repositories/{repo_id}")
    assert del_res.status_code == 204
