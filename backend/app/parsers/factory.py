import os
from typing import Optional
from app.parsers.base import BaseParser
from app.parsers.python_parser import PythonParser
from app.parsers.java_parser import JavaParser
from app.parsers.javascript_parser import JavaScriptParser
from app.parsers.typescript_parser import TypeScriptParser

class ParserFactory:
    """Factory to retrieve appropriate language AST parser based on file language or extension."""

    _parsers = {
        ".py": PythonParser(),
        ".java": JavaParser(),
        ".js": JavaScriptParser(),
        ".jsx": JavaScriptParser(),
        ".ts": TypeScriptParser(),
        ".tsx": TypeScriptParser(),
    }

    @classmethod
    def get_parser(cls, language: str, filename: str) -> Optional[BaseParser]:
        ext = os.path.splitext(filename)[1].lower()
        if ext in cls._parsers:
            return cls._parsers[ext]

        lang_lower = language.lower()
        if "python" in lang_lower:
            return cls._parsers[".py"]
        elif "java" in lang_lower and "javascript" not in lang_lower:
            return cls._parsers[".java"]
        elif "javascript" in lang_lower:
            return cls._parsers[".js"]
        elif "typescript" in lang_lower:
            return cls._parsers[".ts"]

        return None
