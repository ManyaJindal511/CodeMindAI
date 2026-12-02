# CodeMind AI - Software Repository Analysis Platform

CodeMind AI is an AI-powered software repository analysis platform designed to help developers explore, understand, and navigate codebases effortlessly.

## Milestone 1: Project Foundation & Repository Ingestion

### Tech Stack
- **Frontend**: React, Vite, Tailwind CSS, Lucide React, React Router, Axios
- **Backend**: Python 3.12+, FastAPI, Uvicorn, SQLAlchemy, Pydantic v2, SQLite
- **Repository Ingestion**: Direct `.zip` upload & public GitHub URL import

### Features
- 🚀 **ZIP Repository Upload**: Securely upload and extract repository zip archives with path-traversal (ZipSlip) protection.
- 🐙 **GitHub Repository Import**: Ingest public GitHub repositories seamlessly.
- 📁 **Repository File Tree**: Interactive directory tree browser with syntax-highlighted code viewer.
- 📊 **Language & File Metrics**: Automatic file filtering, ignore-list enforcement, line counting, and programming language breakdown.
- 🎨 **Modern Developer UI**: Responsive interface with dark and light mode support.

### Getting Started

#### Backend Setup
```bash
cd backend
python -m venv venv
# On Windows PowerShell:
.\venv\Scripts\Activate.ps1
# On Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
# From the repository root, copy `.env.example` to `.env` and configure an LLM provider.
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

#### Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

The frontend will run at `http://localhost:5173` and communicate with the backend at `http://localhost:8000`.

#### Chat provider configuration
The chat API never sends provider credentials to the frontend. Copy `.env.example` to `.env` in the repository root, then set `LLM_PROVIDER` and `LLM_API_KEY` for an OpenAI-compatible provider. With the default `mock` provider, CodeMind only returns retrieved evidence and intentionally does not claim to have synthesized an answer.

### Running Tests
```bash
# From workspace root
pytest tests/
```
