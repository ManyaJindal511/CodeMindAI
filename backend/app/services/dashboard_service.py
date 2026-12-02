import json
import os
from collections import Counter
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.db.models import APIEndpoint, CodeClass, CodeFunction, File, Import, Repository
from app.services.llm_service import LLMService


def _read_text(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return ""


def _technology_evidence(repo: Repository, files: List[File]) -> List[Dict[str, Any]]:
    evidence: Dict[str, set[str]] = {}
    names = {file.path.lower(): file for file in files}
    contents = {path: _read_text(os.path.join(repo.local_path, file.path)) for path, file in names.items()}

    def add(name: str, source: str) -> None:
        evidence.setdefault(name, set()).add(source)

    for path, content in contents.items():
        filename = path.rsplit("/", 1)[-1]
        if filename == "package.json":
            try:
                package = json.loads(content)
                for dependency in {**package.get("dependencies", {}), **package.get("devDependencies", {})}:
                    add(dependency, path)
            except json.JSONDecodeError:
                pass
        elif filename in {"requirements.txt", "pyproject.toml", "poetry.lock"}:
            for line in content.splitlines():
                dependency = line.strip().split("[", 1)[0].split("=", 1)[0].split(">", 1)[0].split("<", 1)[0]
                if dependency and not dependency.startswith(("#", "-")):
                    add(dependency, path)
        elif filename in {"pom.xml", "build.gradle", "build.gradle.kts"}:
            add("Java build tooling", path)
        elif filename in {"dockerfile", "containerfile", "docker-compose.yml", "docker-compose.yaml"}:
            add("Docker", path)

        lowered = content.lower()
        import_signals = {
            "fastapi": "FastAPI", "flask": "Flask", "django": "Django", "sqlalchemy": "SQLAlchemy",
            "react": "React", "vue": "Vue", "angular": "Angular", "express": "Express",
            "springframework": "Spring", "javalang": "Java parsing",
        }
        for signal, technology in import_signals.items():
            if signal in lowered:
                add(technology, path)

    return [{"name": name, "evidence": sorted(sources)} for name, sources in sorted(evidence.items())]


def _file_roles(files: List[File]) -> List[Dict[str, Any]]:
    roles: Dict[str, List[str]] = {role: [] for role in ("entry point", "configuration", "controller", "service", "model", "route", "utility", "README")}
    for file in files:
        path = file.path.lower()
        name = file.filename.lower()
        role = None
        if name.startswith("readme"):
            role = "README"
        elif name in {"main.py", "app.py", "manage.py", "index.js", "index.ts", "main.java"} or path.endswith(("/main.py", "/app.py")):
            role = "entry point"
        elif any(token in name or token in path for token in ("config", ".env", "settings", "dockerfile", "requirements", "package.json", "pom.xml", "build.gradle")):
            role = "configuration"
        else:
            for candidate in ("controller", "service", "model", "route", "util"):
                if candidate in name or f"/{candidate}" in path:
                    role = "utility" if candidate == "util" else candidate
                    break
        if role:
            roles[role].append(file.path)
    return [{"role": role, "files": paths[:12]} for role, paths in roles.items() if paths]


def build_dashboard(db: Session, repo_id: str) -> Dict[str, Any]:
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        raise ValueError("Repository not found")
    files = db.query(File).filter(File.repository_id == repo_id).all()
    file_ids = [file.id for file in files]
    classes = db.query(CodeClass).filter(CodeClass.file_id.in_(file_ids)).count() if file_ids else 0
    functions = db.query(CodeFunction).filter(CodeFunction.file_id.in_(file_ids)).count() if file_ids else 0
    apis = db.query(APIEndpoint).filter(APIEndpoint.file_id.in_(file_ids)).count() if file_ids else 0
    imports = db.query(Import).filter(Import.file_id.in_(file_ids)).count() if file_ids else 0
    language_counts = Counter(file.language for file in files)
    language_stats = []
    for language, count in language_counts.most_common():
        language_stats.append({
            "language": language,
            "files": count,
            "percentage": round(count / len(files) * 100, 1) if files else 0,
            "lines": sum(file.line_count for file in files if file.language == language),
        })

    important_files = _file_roles(files)
    evidence = [f"{file.path} ({file.language}, {file.line_count} non-empty lines)" for file in files[:80]]
    readmes = [file for file in files if file.filename.lower().startswith("readme")]
    for readme in readmes[:2]:
        text = _read_text(os.path.join(repo.local_path, readme.path))[:6000]
        if text:
            evidence.append(f"README evidence from {readme.path}:\n{text}")
    summary = LLMService().answer(
        "Summarize this repository's purpose, major functionality, technologies, architecture style, important modules, and entry points. Use only the supplied evidence and label uncertainty.",
        "\n".join(evidence),
        [],
    )
    return {
        "repository_id": repo.id,
        "overview": {
            "name": repo.name, "source": repo.source_url or repo.source_type,
            "files": len(files), "lines": sum(file.line_count for file in files),
            "classes": classes, "functions": functions, "apis": apis, "dependencies": imports,
            "status": repo.status,
        },
        "summary": summary,
        "languages": language_stats,
        "technologies": _technology_evidence(repo, files),
        "important_files": important_files,
        "architecture": {"style": "layered by detected folders" if any("/services/" in file.path.lower() for file in files) else "repository structure inferred from file paths", "evidence": [item for group in important_files for item in group["files"][:3]]},
    }