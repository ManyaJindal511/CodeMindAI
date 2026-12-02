import os
import uuid
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File as FastAPIFile, status, BackgroundTasks
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Repository, File, CodeClass, CodeFunction, Import, APIEndpoint, Conversation, Message
from app.core.config import REPOSITORIES_DIR
from app.schemas.repository import (
    RepositoryResponse,
    RepositoryDetailResponse,
    RepositoryCreateGitHub,
    FileResponse,
    FileContentResponse,
    CodeClassResponse,
    CodeFunctionResponse,
    ImportResponse,
    APIEndpointResponse,
    SearchQuerySchema,
    SearchResultSchema,
    IndexStatusResponse,
    ChatRequest,
    ChatResponse,
    DashboardResponse,
)
from app.services.repository_service import (
    process_zip_upload,
    save_repository_to_db,
    delete_repository,
    format_repo_response,
)
from app.services.github_service import download_github_repo, parse_github_url
from app.services.file_scanner import build_file_tree
from app.services.indexing_service import (
    index_repository_chunks,
    get_indexing_status,
    perform_semantic_search,
)
from app.services.rag_service import RAGService
from app.services.dashboard_service import build_dashboard

router = APIRouter(prefix="/api/repositories", tags=["repositories"])

@router.post("/upload", response_model=RepositoryDetailResponse, status_code=status.HTTP_201_CREATED)
async def upload_repository(
    file: UploadFile = FastAPIFile(...),
    db: Session = Depends(get_db)
):
    """Ingest a repository via uploaded ZIP file."""
    repo_id = str(uuid.uuid4())
    repo_name = os.path.splitext(file.filename)[0]
    target_dir = os.path.join(REPOSITORIES_DIR, repo_id)
    os.makedirs(target_dir, exist_ok=True)

    try:
        extracted_dir = process_zip_upload(file, target_dir)
        repo = save_repository_to_db(
            db=db,
            repo_id=repo_id,
            name=repo_name,
            source_type="zip",
            local_path=extracted_dir,
        )
        return format_repo_response(repo, db, include_tree=True)
    except Exception as e:
        db.rollback()
        delete_repository(db, repo_id)
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=f"Failed to ingest zip repository: {str(e)}")

@router.post("/github", response_model=RepositoryDetailResponse, status_code=status.HTTP_201_CREATED)
async def import_github_repository(
    payload: RepositoryCreateGitHub,
    db: Session = Depends(get_db)
):
    """Ingest a repository from a public GitHub URL."""
    owner, repo_name = parse_github_url(payload.url)
    repo_id = str(uuid.uuid4())
    target_dir = os.path.join(REPOSITORIES_DIR, repo_id)
    os.makedirs(target_dir, exist_ok=True)

    try:
        extracted_dir = await download_github_repo(payload.url, target_dir)
        repo = save_repository_to_db(
            db=db,
            repo_id=repo_id,
            name=repo_name,
            source_type="github",
            source_url=payload.url,
            local_path=extracted_dir,
        )
        return format_repo_response(repo, db, include_tree=True)
    except Exception as e:
        db.rollback()
        delete_repository(db, repo_id)
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=f"Failed to ingest GitHub repository: {str(e)}")

@router.get("", response_model=List[RepositoryResponse])
def list_repositories(db: Session = Depends(get_db)):
    """List all ingested repositories with summary metrics."""
    repos = db.query(Repository).order_by(Repository.created_at.desc()).all()
    return [format_repo_response(r, db) for r in repos]

@router.get("/{id}", response_model=RepositoryDetailResponse)
def get_repository(id: str, db: Session = Depends(get_db)):
    """Get repository detail including hierarchy tree and API endpoints."""
    repo = db.query(Repository).filter(Repository.id == id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")
    return format_repo_response(repo, db, include_tree=True)

@router.get("/{id}/dashboard", response_model=DashboardResponse)
def get_repository_dashboard(id: str, db: Session = Depends(get_db)):
    """Return repository intelligence derived from scanned files and AST records."""
    try:
        return build_dashboard(db, id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Repository not found")

@router.get("/{id}/files")
def get_repository_files(id: str, db: Session = Depends(get_db)):
    """Get file tree and list of files for a repository."""
    repo = db.query(Repository).filter(Repository.id == id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")
    
    files = db.query(File).filter(File.repository_id == id).all()
    file_tree = build_file_tree(files)
    
    return {
        "repository_id": repo.id,
        "total_files": len(files),
        "tree": file_tree,
        "files": [FileResponse.model_validate(f) for f in files]
    }

@router.get("/{id}/files/{file_id}", response_model=FileContentResponse)
def get_file_content(id: str, file_id: str, db: Session = Depends(get_db)):
    """Get metadata, raw text content, and extracted code structure of a specific file."""
    repo = db.query(Repository).filter(Repository.id == id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")

    file_obj = db.query(File).filter(File.id == file_id, File.repository_id == id).first()
    if not file_obj:
        raise HTTPException(status_code=404, detail="File not found in this repository")

    full_path = os.path.join(repo.local_path, file_obj.path)
    if not os.path.exists(full_path):
        raise HTTPException(status_code=404, detail="File not found on disk")

    content = ""
    try:
        with open(full_path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not read file content: {str(e)}")

    classes = db.query(CodeClass).filter(CodeClass.file_id == file_id).all()
    functions = db.query(CodeFunction).filter(CodeFunction.file_id == file_id).all()
    imports = db.query(Import).filter(Import.file_id == file_id).all()
    endpoints = db.query(APIEndpoint).filter(APIEndpoint.file_id == file_id).all()

    res_dict = FileResponse.model_validate(file_obj).model_dump()
    res_dict["content"] = content
    res_dict["classes"] = [CodeClassResponse.model_validate(c) for c in classes]
    res_dict["functions"] = [CodeFunctionResponse.model_validate(fn) for fn in functions]
    res_dict["imports"] = [ImportResponse.model_validate(i) for i in imports]
    res_dict["api_endpoints"] = [APIEndpointResponse.model_validate(ep) for ep in endpoints]

    return res_dict

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_repository(id: str, db: Session = Depends(get_db)):
    """Delete repository record, FAISS index files, and local source files."""
    from app.services.vector_store import FAISSVectorStore
    FAISSVectorStore().delete(id)
    success = delete_repository(db, id)
    if not success:
        raise HTTPException(status_code=404, detail="Repository not found")
    return None

# Milestone 3 Search & Indexing Endpoints
@router.post("/{id}/index", response_model=IndexStatusResponse)
def trigger_repository_index(id: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """Trigger AST code chunking & FAISS vector indexing for a repository."""
    repo = db.query(Repository).filter(Repository.id == id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")

    total_files = db.query(File).filter(File.repository_id == id).count()
    
    # Run indexing in background
    def run_index_task():
        from app.db.database import SessionLocal
        task_db = SessionLocal()
        try:
            index_repository_chunks(task_db, id)
        finally:
            task_db.close()

    background_tasks.add_task(run_index_task)
    status_data = get_indexing_status(id, total_files)
    status_data["status"] = "indexing"
    return status_data

@router.get("/{id}/index-status", response_model=IndexStatusResponse)
def fetch_index_status(id: str, db: Session = Depends(get_db)):
    """Get real-time indexing status and progress percentage."""
    repo = db.query(Repository).filter(Repository.id == id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")

    total_files = db.query(File).filter(File.repository_id == id).count()
    return get_indexing_status(id, total_files)

@router.post("/{id}/search", response_model=List[SearchResultSchema])
def search_repository_code(id: str, payload: SearchQuerySchema, db: Session = Depends(get_db)):
    """
    Perform semantic vector search over repository code chunks.
    Returns top matching code snippets, similarity scores, and metadata.
    """
    repo = db.query(Repository).filter(Repository.id == id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")

    if not payload.query.strip():
        return []

    try:
        results = perform_semantic_search(
            db=db,
            repo_id=id,
            query=payload.query.strip(),
            top_k=payload.top_k or 5
        )
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")

@router.post("/{id}/chat", response_model=ChatResponse)
def chat_with_repository(id: str, payload: ChatRequest, db: Session = Depends(get_db)):
    """Answer a repository question using hybrid retrieval and bounded source context."""
    repo = db.query(Repository).filter(Repository.id == id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")

    conversation = None
    if payload.conversation_id:
        conversation = db.query(Conversation).filter(
            Conversation.id == payload.conversation_id,
            Conversation.repository_id == id,
        ).first()
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found in this repository")
    else:
        conversation = Conversation(repository_id=id)
        db.add(conversation)
        db.flush()

    history = [
        {"role": message.role, "content": message.content}
        for message in db.query(Message)
        .filter(Message.conversation_id == conversation.id)
        .order_by(Message.created_at.asc())
        .limit(12)
        .all()
    ]
    db.add(Message(conversation_id=conversation.id, role="user", content=payload.message.strip()))

    try:
        answer, sources = RAGService().answer(db, id, payload.message.strip(), history)
        db.add(Message(conversation_id=conversation.id, role="assistant", content=answer))
        db.commit()
        return {"answer": answer, "sources": sources, "conversation_id": conversation.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Chat failed: {str(e)}")
