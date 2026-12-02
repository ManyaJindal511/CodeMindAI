import io
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def make_zip(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for path, content in files.items():
            archive.writestr(path, content)
    return buffer.getvalue()


def test_dashboard_uses_repository_analysis_for_two_repositories():
    repositories = [
        {
            "main.py": "from fastapi import FastAPI\napp = FastAPI()\n\ndef health():\n    return {'ok': True}\n",
            "requirements.txt": "fastapi\n",
            "README.md": "# API service\n",
        },
        {
            "src/App.jsx": "import React from 'react'\nexport default function App() { return null }\n",
            "package.json": '{"dependencies":{"react":"^19.0.0"}}',
            "README.md": "# Web client\n",
        },
    ]
    payloads = []
    repository_ids = []
    try:
        for index, files in enumerate(repositories):
            response = client.post("/api/repositories/upload", files={"file": (f"dashboard-{index}.zip", make_zip(files), "application/zip")})
            assert response.status_code == 201
            repository_ids.append(response.json()["id"])
            dashboard = client.get(f"/api/repositories/{repository_ids[-1]}/dashboard")
            assert dashboard.status_code == 200
            payloads.append(dashboard.json())

        assert payloads[0]["overview"]["files"] == len(repositories[0])
        assert payloads[1]["overview"]["files"] == len(repositories[1])
        assert payloads[0]["overview"]["lines"] != payloads[1]["overview"]["lines"]
        assert any(item["name"] == "fastapi" for item in payloads[0]["technologies"])
        assert any(item["name"] == "react" for item in payloads[1]["technologies"])
        assert any(item["role"] == "entry point" for item in payloads[0]["important_files"])
    finally:
        for repository_id in repository_ids:
            client.delete(f"/api/repositories/{repository_id}")