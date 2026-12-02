import os
import shutil
import zipfile
import uuid
from pathlib import Path
from typing import Tuple, List, Dict, Any
from fastapi import UploadFile, HTTPException
from sqlalchemy.orm import Session

from app.core.config import REPOSITORIES_DIR
from app.db.models import Repository, File, CodeClass, CodeFunction, Import, APIEndpoint
from app.services.file_scanner import scan_repository, build_file_tree
from app.parsers.factory import ParserFactory

def process_zip_upload(file: UploadFile, target_dir: str) -> str:
    """Validate and extract uploaded ZIP file safely with ZipSlip protection."""
    if not file.filename.lower().endswith(".zip"):
        raise HTTPException(
            status_code=400,
            detail="Invalid file format. Only .zip files are supported."
        )

    target_path = Path(target_dir).resolve()
    zip_path = target_path / "upload.zip"

    try:
        with open(zip_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        if not zipfile.is_zipfile(zip_path):
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is not a valid zip archive."
            )

        with zipfile.ZipFile(zip_path, "r") as zip_ref:
            for member in zip_ref.infolist():
                member_path = (target_path / member.filename).resolve()
                if not str(member_path).startswith(str(target_path)):
                    raise HTTPException(
                        status_code=400,
                        detail="Security Error: Zip file contains path traversal sequences."
                    )
            zip_ref.extractall(target_dir)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process zip file: {str(e)}"
        )
    finally:
        if os.path.exists(zip_path):
            os.remove(zip_path)

    # Check for single root folder inside zip and un-nest if needed
    extracted_items = os.listdir(target_dir)
    if len(extracted_items) == 1:
        single_folder = os.path.join(target_dir, extracted_items[0])
        if os.path.isdir(single_folder):
            for item in os.listdir(single_folder):
                shutil.move(os.path.join(single_folder, item), target_dir)
            os.rmdir(single_folder)

    return target_dir

def save_repository_to_db(
    db: Session,
    repo_id: str,
    name: str,
    source_type: str,
    local_path: str,
    source_url: str = None
) -> Repository:
    """Scan directory, run AST code parsing, save repository metadata & file records to DB."""
    file_records, lang_counts, total_files, source_files = scan_repository(local_path)

    repo = Repository(
        id=repo_id,
        name=name,
        source_type=source_type,
        source_url=source_url,
        local_path=local_path,
        status="completed",
    )
    db.add(repo)
    db.flush()

    for record in file_records:
        file_id = str(uuid.uuid4())
        file_obj = File(
            id=file_id,
            repository_id=repo_id,
            path=record["path"],
            filename=record["filename"],
            language=record["language"],
            size=record["size"],
            line_count=record["line_count"],
        )
        db.add(file_obj)
        db.flush()

        # Parse AST code structure if supported language
        parser = ParserFactory.get_parser(record["language"], record["filename"])
        if parser:
            full_file_path = os.path.join(local_path, record["path"])
            try:
                with open(full_file_path, "r", encoding="utf-8", errors="replace") as f:
                    code_content = f.read()
                
                parsed_data = parser.parse(code_content, record["path"])

                # Store CodeClass records
                class_id_map = {}
                for cls_dict in parsed_data.get("classes", []):
                    c_id = str(uuid.uuid4())
                    class_id_map[cls_dict["name"]] = c_id
                    db.add(CodeClass(
                        id=c_id,
                        file_id=file_id,
                        name=cls_dict["name"],
                        superclasses=cls_dict.get("superclasses"),
                        start_line=cls_dict.get("start_line", 1),
                        end_line=cls_dict.get("end_line", 1),
                    ))

                # Store CodeFunction records
                for fn_dict in parsed_data.get("functions", []):
                    c_id = class_id_map.get(fn_dict.get("class_name")) if fn_dict.get("class_name") else None
                    db.add(CodeFunction(
                        id=str(uuid.uuid4()),
                        file_id=file_id,
                        class_id=c_id,
                        name=fn_dict["name"],
                        parameters=fn_dict.get("parameters"),
                        return_type=fn_dict.get("return_type"),
                        decorators=fn_dict.get("decorators"),
                        start_line=fn_dict.get("start_line", 1),
                        end_line=fn_dict.get("end_line", 1),
                    ))

                # Store Import records
                for imp_dict in parsed_data.get("imports", []):
                    db.add(Import(
                        id=str(uuid.uuid4()),
                        file_id=file_id,
                        source_file=record["path"],
                        imported_module=imp_dict["imported_module"],
                    ))

                # Store APIEndpoint records
                for ep_dict in parsed_data.get("endpoints", []):
                    db.add(APIEndpoint(
                        id=str(uuid.uuid4()),
                        file_id=file_id,
                        http_method=ep_dict["http_method"],
                        path=ep_dict["path"],
                        file=record["path"],
                        function_name=ep_dict.get("function_name"),
                    ))

            except Exception as e:
                # Log parsing warning and continue safely
                print(f"Warning parsing file {record['path']}: {str(e)}")

    db.commit()
    db.refresh(repo)
    return repo

def delete_repository(db: Session, repo_id: str) -> bool:
    """Delete repository record from DB and remove files from disk."""
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        return False

    if os.path.exists(repo.local_path):
        shutil.rmtree(repo.local_path, ignore_errors=True)

    db.delete(repo)
    db.commit()
    return True

def format_repo_response(repo: Repository, db: Session, include_tree: bool = False) -> Dict[str, Any]:
    """Calculate summary stats and format repository response."""
    files = db.query(File).filter(File.repository_id == repo.id).all()
    file_ids = [f.id for f in files]

    total_files = len(files)
    source_files = 0
    total_lines = 0
    language_map: Dict[str, int] = {}

    for f in files:
        total_lines += f.line_count
        language_map[f.language] = language_map.get(f.language, 0) + 1
        if f.language not in ["Markdown", "JSON", "YAML", "XML", "HTML", "CSS", "Other"]:
            source_files += 1

    total_classes = db.query(CodeClass).filter(CodeClass.file_id.in_(file_ids)).count() if file_ids else 0
    total_functions = db.query(CodeFunction).filter(CodeFunction.file_id.in_(file_ids)).count() if file_ids else 0
    total_imports = db.query(Import).filter(Import.file_id.in_(file_ids)).count() if file_ids else 0
    
    api_endpoints = db.query(APIEndpoint).filter(APIEndpoint.file_id.in_(file_ids)).all() if file_ids else []
    total_apis = len(api_endpoints)

    resp = {
        "id": repo.id,
        "name": repo.name,
        "source_type": repo.source_type,
        "source_url": repo.source_url,
        "local_path": repo.local_path,
        "status": repo.status,
        "created_at": repo.created_at,
        "total_files": total_files,
        "source_files": source_files,
        "total_lines": total_lines,
        "total_classes": total_classes,
        "total_functions": total_functions,
        "total_apis": total_apis,
        "total_imports": total_imports,
        "languages": language_map,
    }

    if include_tree:
        resp["tree"] = build_file_tree(files)
        resp["api_endpoints"] = [
            {
                "id": ep.id,
                "file_id": ep.file_id,
                "http_method": ep.http_method,
                "path": ep.path,
                "file": ep.file,
                "function_name": ep.function_name
            }
            for ep in api_endpoints
        ]

    return resp
