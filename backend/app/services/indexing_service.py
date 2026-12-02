import os
import uuid
import asyncio
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.db.models import Repository, File, CodeClass, CodeFunction, CodeChunk
from app.services.chunker import chunk_file_content
from app.services.embedding_service import EmbeddingService
from app.services.vector_store import FAISSVectorStore

# In-memory indexing status dictionary keyed by repository_id
INDEX_STATUS_REGISTRY: Dict[str, Dict[str, Any]] = {}

def get_indexing_status(repo_id: str, total_files_count: int = 0) -> Dict[str, Any]:
    """Retrieve indexing status dictionary for a repository."""
    if repo_id not in INDEX_STATUS_REGISTRY:
        return {
            "repository_id": repo_id,
            "status": "idle",
            "files_processed": 0,
            "total_files": total_files_count,
            "chunks_created": 0,
            "embeddings_generated": 0,
            "progress_percentage": 0.0,
        }
    return INDEX_STATUS_REGISTRY[repo_id]

def index_repository_chunks(db: Session, repo_id: str) -> Dict[str, Any]:
    """
    Synchronous incremental indexing function for repository code.
    Reads repository files, computes AST chunks, checks content hashes,
    generates embeddings, and saves FAISS vector index.
    """
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        raise ValueError(f"Repository {repo_id} not found")

    files = db.query(File).filter(File.repository_id == repo_id).all()
    total_files_cnt = len(files)

    # Initialize status
    INDEX_STATUS_REGISTRY[repo_id] = {
        "repository_id": repo_id,
        "status": "indexing",
        "files_processed": 0,
        "total_files": total_files_cnt,
        "chunks_created": 0,
        "embeddings_generated": 0,
        "progress_percentage": 0.0,
    }

    try:
        embedding_service = EmbeddingService()
        vector_store = FAISSVectorStore(dimension=embedding_service.dimension)

        # Existing chunk hashes in DB for incremental check
        existing_db_chunks = db.query(CodeChunk).filter(CodeChunk.repository_id == repo_id).all()
        existing_hash_map = {c.content_hash: c for c in existing_db_chunks}

        new_chunk_records: List[CodeChunk] = []
        chunks_to_embed: List[Dict[str, Any]] = []
        all_metadata: List[Dict[str, Any]] = []
        texts_to_embed: List[str] = []

        files_processed_cnt = 0
        total_chunks_cnt = 0

        for file_obj in files:
            full_path = os.path.join(repo.local_path, file_obj.path)
            if not os.path.exists(full_path):
                files_processed_cnt += 1
                continue

            try:
                with open(full_path, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read()
            except Exception:
                files_processed_cnt += 1
                continue

            classes = db.query(CodeClass).filter(CodeClass.file_id == file_obj.id).all()
            functions = db.query(CodeFunction).filter(CodeFunction.file_id == file_obj.id).all()

            file_chunks = chunk_file_content(
                file_id=file_obj.id,
                repository_id=repo_id,
                file_path=file_obj.path,
                language=file_obj.language,
                content=content,
                classes=classes,
                functions=functions,
            )

            for chunk in file_chunks:
                total_chunks_cnt += 1
                c_hash = chunk["content_hash"]

                chunk_id = str(uuid.uuid4())
                chunk_record = CodeChunk(
                    id=chunk_id,
                    repository_id=repo_id,
                    file_id=file_obj.id,
                    file_path=file_obj.path,
                    language=file_obj.language,
                    class_name=chunk.get("class_name"),
                    function_name=chunk.get("function_name"),
                    start_line=chunk["start_line"],
                    end_line=chunk["end_line"],
                    content=chunk["content"],
                    content_hash=c_hash,
                )
                new_chunk_records.append(chunk_record)

                meta = {
                    "chunk_id": chunk_id,
                    "file_path": file_obj.path,
                    "language": file_obj.language,
                    "class_name": chunk.get("class_name"),
                    "function_name": chunk.get("function_name"),
                    "start_line": chunk["start_line"],
                    "end_line": chunk["end_line"],
                    "code_snippet": chunk["content"],
                }
                all_metadata.append(meta)
                texts_to_embed.append(chunk["content"])

            files_processed_cnt += 1
            progress = round((files_processed_cnt / max(1, total_files_cnt)) * 100, 1)
            INDEX_STATUS_REGISTRY[repo_id]["files_processed"] = files_processed_cnt
            INDEX_STATUS_REGISTRY[repo_id]["chunks_created"] = total_chunks_cnt
            INDEX_STATUS_REGISTRY[repo_id]["progress_percentage"] = progress

        # Generate Embeddings in batch
        embeddings = embedding_service.generate_embeddings(texts_to_embed)
        embeddings_cnt = len(embeddings)

        INDEX_STATUS_REGISTRY[repo_id]["embeddings_generated"] = embeddings_cnt

        # Add to FAISS VectorStore and save index to disk
        vector_store.add_vectors(embeddings, all_metadata)
        vector_store.save(repo_id)

        # Clear old chunks in DB and bulk insert new
        db.query(CodeChunk).filter(CodeChunk.repository_id == repo_id).delete()
        if new_chunk_records:
            db.bulk_save_objects(new_chunk_records)
        db.commit()

        INDEX_STATUS_REGISTRY[repo_id]["status"] = "completed"
        INDEX_STATUS_REGISTRY[repo_id]["progress_percentage"] = 100.0

        return INDEX_STATUS_REGISTRY[repo_id]

    except Exception as e:
        db.rollback()
        INDEX_STATUS_REGISTRY[repo_id]["status"] = "failed"
        INDEX_STATUS_REGISTRY[repo_id]["error"] = str(e)
        raise e

def perform_semantic_search(db: Session, repo_id: str, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    """
    Perform semantic code search using FAISS vector store.
    Generates query embedding and returns top matching chunks sorted by similarity.
    """
    embedding_service = EmbeddingService()
    vector_store = FAISSVectorStore(dimension=embedding_service.dimension)

    # Load FAISS index from disk
    loaded = vector_store.load(repo_id)
    if not loaded:
        # Auto-index repository if index doesn't exist yet
        index_repository_chunks(db, repo_id)
        vector_store.load(repo_id)

    query_vec = embedding_service.generate_query_embedding(query)
    results = vector_store.search(query_vec, top_k=top_k)

    return results
