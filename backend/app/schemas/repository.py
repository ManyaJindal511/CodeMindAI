from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, ConfigDict, Field

class FileBase(BaseModel):
    path: str
    filename: str
    language: str
    size: int
    line_count: int

class FileCreate(FileBase):
    repository_id: str

class FileResponse(FileBase):
    id: str
    repository_id: str

    model_config = ConfigDict(from_attributes=True)

class CodeClassResponse(BaseModel):
    id: str
    file_id: str
    name: str
    superclasses: Optional[str] = None
    start_line: int
    end_line: int

    model_config = ConfigDict(from_attributes=True)

class CodeFunctionResponse(BaseModel):
    id: str
    file_id: str
    class_id: Optional[str] = None
    name: str
    parameters: Optional[str] = None
    return_type: Optional[str] = None
    decorators: Optional[str] = None
    start_line: int
    end_line: int

    model_config = ConfigDict(from_attributes=True)

class ImportResponse(BaseModel):
    id: str
    file_id: str
    source_file: str
    imported_module: str

    model_config = ConfigDict(from_attributes=True)

class APIEndpointResponse(BaseModel):
    id: str
    file_id: str
    http_method: str
    path: str
    file: str
    function_name: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class FileContentResponse(FileResponse):
    content: str
    classes: Optional[List[CodeClassResponse]] = []
    functions: Optional[List[CodeFunctionResponse]] = []
    imports: Optional[List[ImportResponse]] = []
    api_endpoints: Optional[List[APIEndpointResponse]] = []

class RepositoryBase(BaseModel):
    name: str
    source_type: str
    source_url: Optional[str] = None

class RepositoryCreateGitHub(BaseModel):
    url: str

class RepositoryResponse(RepositoryBase):
    id: str
    local_path: str
    status: str
    created_at: datetime
    total_files: Optional[int] = 0
    source_files: Optional[int] = 0
    total_lines: Optional[int] = 0
    total_classes: Optional[int] = 0
    total_functions: Optional[int] = 0
    total_apis: Optional[int] = 0
    total_imports: Optional[int] = 0
    languages: Optional[Dict[str, int]] = {}

    model_config = ConfigDict(from_attributes=True)

class TreeNode(BaseModel):
    id: Optional[str] = None
    name: str
    path: str
    type: str # 'file' or 'directory'
    language: Optional[str] = None
    size: Optional[int] = None
    line_count: Optional[int] = None
    children: Optional[List["TreeNode"]] = None

TreeNode.model_rebuild()

class RepositoryDetailResponse(RepositoryResponse):
    tree: Optional[List[TreeNode]] = None
    api_endpoints: Optional[List[APIEndpointResponse]] = []

class DashboardResponse(BaseModel):
    repository_id: str
    overview: Dict[str, Any]
    summary: str
    languages: List[Dict[str, Any]]
    technologies: List[Dict[str, Any]]
    important_files: List[Dict[str, Any]]
    architecture: Dict[str, Any]

# Milestone 3 Search & Indexing Schemas
class SearchQuerySchema(BaseModel):
    query: str
    top_k: Optional[int] = 5

class SearchResultSchema(BaseModel):
    chunk_id: str
    similarity_score: float # 0.0 to 1.0 or percentage score
    file_path: str
    language: str
    class_name: Optional[str] = None
    function_name: Optional[str] = None
    start_line: int
    end_line: int
    code_snippet: str

class IndexStatusResponse(BaseModel):
    repository_id: str
    status: str # 'idle', 'indexing', 'completed', 'failed'
    files_processed: int
    total_files: int
    chunks_created: int
    embeddings_generated: int
    progress_percentage: float

class SourceCitation(BaseModel):
    file_path: str
    start_line: int
    end_line: int
    snippet: str
    chunk_id: str

class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    conversation_id: Optional[str] = None

class ChatResponse(BaseModel):
    answer: str
    sources: List[SourceCitation]
    conversation_id: str
