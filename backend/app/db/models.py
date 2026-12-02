import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.db.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class Repository(Base):
    __tablename__ = "repositories"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    source_type = Column(String(50), nullable=False) # 'zip' or 'github'
    source_url = Column(String(1024), nullable=True)
    local_path = Column(String(1024), nullable=False)
    status = Column(String(50), nullable=False, default="processing") # 'processing', 'completed', 'failed'
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    files = relationship("File", back_populates="repository", cascade="all, delete-orphan")
    chunks = relationship("CodeChunk", back_populates="repository", cascade="all, delete-orphan")

class File(Base):
    __tablename__ = "files"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    repository_id = Column(String(36), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    path = Column(String(1024), nullable=False) # relative path within repo
    filename = Column(String(255), nullable=False)
    language = Column(String(100), nullable=False)
    size = Column(Integer, nullable=False, default=0) # size in bytes
    line_count = Column(Integer, nullable=False, default=0)

    repository = relationship("Repository", back_populates="files")
    classes = relationship("CodeClass", back_populates="file", cascade="all, delete-orphan")
    functions = relationship("CodeFunction", back_populates="file", cascade="all, delete-orphan")
    imports = relationship("Import", back_populates="file", cascade="all, delete-orphan")
    api_endpoints = relationship("APIEndpoint", back_populates="file_rel", cascade="all, delete-orphan")
    chunks = relationship("CodeChunk", back_populates="file", cascade="all, delete-orphan")

class CodeClass(Base):
    __tablename__ = "code_classes"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    file_id = Column(String(36), ForeignKey("files.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    superclasses = Column(Text, nullable=True) # JSON or comma separated
    start_line = Column(Integer, nullable=False, default=1)
    end_line = Column(Integer, nullable=False, default=1)

    file = relationship("File", back_populates="classes")
    functions = relationship("CodeFunction", back_populates="code_class", cascade="all, delete-orphan")

class CodeFunction(Base):
    __tablename__ = "code_functions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    file_id = Column(String(36), ForeignKey("files.id", ondelete="CASCADE"), nullable=False)
    class_id = Column(String(36), ForeignKey("code_classes.id", ondelete="CASCADE"), nullable=True)
    name = Column(String(255), nullable=False)
    parameters = Column(Text, nullable=True) # JSON stringified list of param names or signature
    return_type = Column(String(255), nullable=True)
    decorators = Column(Text, nullable=True)
    start_line = Column(Integer, nullable=False, default=1)
    end_line = Column(Integer, nullable=False, default=1)

    file = relationship("File", back_populates="functions")
    code_class = relationship("CodeClass", back_populates="functions")

class Import(Base):
    __tablename__ = "imports"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    file_id = Column(String(36), ForeignKey("files.id", ondelete="CASCADE"), nullable=False)
    source_file = Column(String(1024), nullable=False)
    imported_module = Column(String(512), nullable=False)

    file = relationship("File", back_populates="imports")

class APIEndpoint(Base):
    __tablename__ = "api_endpoints"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    file_id = Column(String(36), ForeignKey("files.id", ondelete="CASCADE"), nullable=False)
    http_method = Column(String(20), nullable=False) # GET, POST, PUT, DELETE, PATCH, etc.
    path = Column(String(512), nullable=False)
    file = Column(String(1024), nullable=False)
    function_name = Column(String(255), nullable=True)

    file_rel = relationship("File", back_populates="api_endpoints")

class CodeChunk(Base):
    __tablename__ = "code_chunks"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    repository_id = Column(String(36), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    file_id = Column(String(36), ForeignKey("files.id", ondelete="CASCADE"), nullable=False)
    file_path = Column(String(1024), nullable=False)
    language = Column(String(100), nullable=False)
    class_name = Column(String(255), nullable=True)
    function_name = Column(String(255), nullable=True)
    start_line = Column(Integer, nullable=False)
    end_line = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    content_hash = Column(String(64), nullable=False) # SHA256

    repository = relationship("Repository", back_populates="chunks")
    file = relationship("File", back_populates="chunks")

class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    repository_id = Column(String(36), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")

class Message(Base):
    __tablename__ = "messages"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    conversation_id = Column(String(36), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    conversation = relationship("Conversation", back_populates="messages")
