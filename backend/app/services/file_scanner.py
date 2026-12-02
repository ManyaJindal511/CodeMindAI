import os
from pathlib import Path
from typing import List, Dict, Tuple, Any, Optional
from app.core.config import IGNORED_DIRS, LANGUAGE_EXTENSIONS, SOURCE_CODE_LANGUAGES

def is_binary_file(file_path: str) -> bool:
    """Check if file is binary by reading initial chunk."""
    try:
        with open(file_path, 'rb') as f:
            chunk = f.read(1024)
            if b'\0' in chunk:
                return True
            # Also check text decodeability
            try:
                chunk.decode('utf-8')
                return False
            except UnicodeDecodeError:
                # Try latin-1 fallback
                try:
                    chunk.decode('latin-1')
                    return False
                except Exception:
                    return True
    except Exception:
        return True

def count_lines(file_path: str) -> int:
    """Count non-empty lines of text file safely."""
    try:
        count = 0
        with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
            for line in f:
                if line.strip():
                    count += 1
        return count
    except Exception:
        return 0

def detect_language(filename: str) -> str:
    """Detect language based on extension or special filename."""
    ext = os.path.splitext(filename)[1].lower()
    if ext in LANGUAGE_EXTENSIONS:
        return LANGUAGE_EXTENSIONS[ext]
    
    basename = os.path.basename(filename).lower()
    if basename in ["dockerfile", "containerfile"]:
        return "Docker"
    if basename in ["makefile"]:
        return "Make"
    if basename in ["cmakelists.txt"]:
        return "CMake"
    
    return "Other"

def scan_repository(repo_dir: str) -> Tuple[List[Dict[str, Any]], Dict[str, int], int, int]:
    """
    Recursively scan repo_dir.
    Returns:
    - file_records: list of dicts for DB File creation
    - language_counts: breakdown of languages
    - total_files: total recognized files count
    - source_files: total source code files count
    """
    repo_path = Path(repo_dir).resolve()
    file_records = []
    language_counts: Dict[str, int] = {}
    total_files = 0
    source_files = 0

    for root, dirs, files in os.walk(repo_path):
        # Prune ignored directory names in-place
        dirs[:] = [d for d in dirs if d.lower() not in IGNORED_DIRS and not d.startswith('.')]

        for file in files:
            if file.startswith('.'):
                continue
            
            full_file_path = os.path.join(root, file)
            rel_path = os.path.relpath(full_file_path, repo_path).replace("\\", "/")

            language = detect_language(file)
            ext = os.path.splitext(file)[1].lower()

            # Ignore binary files or files not matching recognized extensions unless text
            if ext not in LANGUAGE_EXTENSIONS and language == "Other":
                if is_binary_file(full_file_path):
                    continue

            if is_binary_file(full_file_path):
                continue

            size = os.path.getsize(full_file_path)
            line_cnt = count_lines(full_file_path)

            file_records.append({
                "path": rel_path,
                "filename": file,
                "language": language,
                "size": size,
                "line_count": line_cnt,
            })

            total_files += 1
            if language in SOURCE_CODE_LANGUAGES:
                source_files += 1

            language_counts[language] = language_counts.get(language, 0) + 1

    return file_records, language_counts, total_files, source_files

def build_file_tree(files: List[Any]) -> List[Dict[str, Any]]:
    """Build a nested tree structure from a list of File objects or dicts."""
    tree_root: Dict[str, Any] = {"children": {}}

    for file in files:
        file_path = file.path if hasattr(file, 'path') else file['path']
        parts = file_path.split("/")
        current = tree_root

        for i, part in enumerate(parts):
            is_last = (i == len(parts) - 1)
            
            if is_last:
                current["children"][part] = {
                    "id": file.id if hasattr(file, 'id') else file.get('id'),
                    "name": part,
                    "path": file_path,
                    "type": "file",
                    "language": file.language if hasattr(file, 'language') else file.get('language'),
                    "size": file.size if hasattr(file, 'size') else file.get('size'),
                    "line_count": file.line_count if hasattr(file, 'line_count') else file.get('line_count'),
                }
            else:
                if part not in current["children"]:
                    folder_path = "/".join(parts[:i+1])
                    current["children"][part] = {
                        "name": part,
                        "path": folder_path,
                        "type": "directory",
                        "children": {}
                    }
                current = current["children"][part]

    def format_node(name: str, node: Dict[str, Any]) -> Dict[str, Any]:
        if node.get("type") == "file":
            return node
        
        children_dict = node.get("children", {})
        formatted_children = [
            format_node(k, v) for k, v in children_dict.items()
        ]
        # Sort directories first, then files alphabetically
        formatted_children.sort(key=lambda x: (0 if x.get("type") == "directory" else 1, x["name"].lower()))
        
        return {
            "name": name,
            "path": node.get("path", name),
            "type": "directory",
            "children": formatted_children
        }

    formatted_tree = [
        format_node(k, v) for k, v in tree_root["children"].items()
    ]
    formatted_tree.sort(key=lambda x: (0 if x.get("type") == "directory" else 1, x["name"].lower()))
    return formatted_tree
