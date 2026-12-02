import hashlib
from typing import List, Dict, Any, Optional

def compute_hash(text: str) -> str:
    """Compute SHA256 hex digest for text content."""
    return hashlib.sha256(text.encode('utf-8')).hexdigest()

def chunk_file_content(
    file_id: str,
    repository_id: str,
    file_path: str,
    language: str,
    content: str,
    classes: List[Any],
    functions: List[Any],
    max_chunk_chars: int = 1500
) -> List[Dict[str, Any]]:
    """
    AST-aware Code Chunker.
    Slices code along class and function boundaries first.
    Applies secondary controlled splitting for oversized blocks with context headers.
    """
    chunks = []
    lines = content.split('\n')
    total_lines = len(lines)

    if not content.strip():
        return chunks

    # Track lines already covered by AST classes or functions
    covered_lines = set()

    # 1. Process Functions / Methods
    for fn in functions:
        start = max(1, fn.start_line)
        end = min(total_lines, fn.end_line)
        
        # Mark lines as covered
        for l in range(start, end + 1):
            covered_lines.add(l)

        func_code = "\n".join(lines[start-1:end])
        header = f"// File: {file_path}\n// Function: {fn.name}\n" if language in ["JavaScript", "TypeScript", "Java", "C++", "C"] else f"# File: {file_path}\n# Function: {fn.name}\n"
        full_chunk_text = header + func_code

        # Secondary splitting if oversized
        if len(full_chunk_text) > max_chunk_chars:
            sub_chunks = _split_large_block(
                header=header,
                lines_slice=lines[start-1:end],
                start_line=start,
                file_id=file_id,
                repository_id=repository_id,
                file_path=file_path,
                language=language,
                class_name=getattr(fn, 'class_name', None),
                function_name=fn.name,
                max_chunk_chars=max_chunk_chars
            )
            chunks.extend(sub_chunks)
        else:
            chunks.append({
                "file_id": file_id,
                "repository_id": repository_id,
                "file_path": file_path,
                "language": language,
                "class_name": getattr(fn, 'class_name', None),
                "function_name": fn.name,
                "start_line": start,
                "end_line": end,
                "content": full_chunk_text,
                "content_hash": compute_hash(full_chunk_text),
            })

    # 2. Process Classes (for class headers or docstrings not inside functions)
    for cls in classes:
        start = max(1, cls.start_line)
        end = min(total_lines, cls.end_line)

        # Extract top class block (first 25 lines if class is huge)
        class_lines = lines[start-1:min(end, start + 25)]
        class_code = "\n".join(class_lines)
        header = f"// File: {file_path}\n// Class: {cls.name}\n" if language in ["JavaScript", "TypeScript", "Java", "C++", "C"] else f"# File: {file_path}\n# Class: {cls.name}\n"
        full_chunk_text = header + class_code

        chunks.append({
            "file_id": file_id,
            "repository_id": repository_id,
            "file_path": file_path,
            "language": language,
            "class_name": cls.name,
            "function_name": None,
            "start_line": start,
            "end_line": min(end, start + 25),
            "content": full_chunk_text,
            "content_hash": compute_hash(full_chunk_text),
        })

    # 3. Process remaining uncovered lines (top-level statements, imports, configs)
    uncovered_blocks = []
    current_block = []
    block_start = None

    for i in range(1, total_lines + 1):
        if i not in covered_lines:
            if block_start is None:
                block_start = i
            current_block.append(lines[i-1])
        else:
            if current_block:
                block_text = "\n".join(current_block)
                if block_text.strip():
                    uncovered_blocks.append((block_start, i - 1, block_text))
                current_block = []
                block_start = None

    if current_block:
        block_text = "\n".join(current_block)
        if block_text.strip():
            uncovered_blocks.append((block_start, total_lines, block_text))

    for start_l, end_l, b_text in uncovered_blocks:
        header = f"// File: {file_path}\n" if language in ["JavaScript", "TypeScript", "Java", "C++", "C"] else f"# File: {file_path}\n"
        full_chunk_text = header + b_text
        
        if len(full_chunk_text) > max_chunk_chars:
            sub_chunks = _split_large_block(
                header=header,
                lines_slice=b_text.split('\n'),
                start_line=start_l,
                file_id=file_id,
                repository_id=repository_id,
                file_path=file_path,
                language=language,
                class_name=None,
                function_name=None,
                max_chunk_chars=max_chunk_chars
            )
            chunks.extend(sub_chunks)
        else:
            chunks.append({
                "file_id": file_id,
                "repository_id": repository_id,
                "file_path": file_path,
                "language": language,
                "class_name": None,
                "function_name": None,
                "start_line": start_l,
                "end_line": end_l,
                "content": full_chunk_text,
                "content_hash": compute_hash(full_chunk_text),
            })

    return chunks

def _split_large_block(
    header: str,
    lines_slice: List[str],
    start_line: int,
    file_id: str,
    repository_id: str,
    file_path: str,
    language: str,
    class_name: Optional[str],
    function_name: Optional[str],
    max_chunk_chars: int
) -> List[Dict[str, Any]]:
    """Controlled secondary splitting for oversized code blocks."""
    sub_chunks = []
    curr_lines = []
    curr_chars = len(header)
    curr_start = start_line

    for idx, line in enumerate(lines_slice):
        line_len = len(line) + 1
        if curr_chars + line_len > max_chunk_chars and curr_lines:
            content_text = header + "\n".join(curr_lines)
            end_l = curr_start + len(curr_lines) - 1
            sub_chunks.append({
                "file_id": file_id,
                "repository_id": repository_id,
                "file_path": file_path,
                "language": language,
                "class_name": class_name,
                "function_name": function_name,
                "start_line": curr_start,
                "end_line": end_l,
                "content": content_text,
                "content_hash": compute_hash(content_text),
            })
            curr_start = start_line + idx
            curr_lines = [line]
            curr_chars = len(header) + line_len
        else:
            curr_lines.append(line)
            curr_chars += line_len

    if curr_lines:
        content_text = header + "\n".join(curr_lines)
        end_l = curr_start + len(curr_lines) - 1
        sub_chunks.append({
            "file_id": file_id,
            "repository_id": repository_id,
            "file_path": file_path,
            "language": language,
            "class_name": class_name,
            "function_name": function_name,
            "start_line": curr_start,
            "end_line": end_l,
            "content": content_text,
            "content_hash": compute_hash(content_text),
        })

    return sub_chunks
