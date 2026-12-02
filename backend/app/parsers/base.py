from abc import ABC, abstractmethod
from typing import Dict, Any, List

class BaseParser(ABC):
    """
    Abstract Base Class for language-specific AST parsers.
    Extracted data format:
    {
        "classes": [
            {
                "name": str,
                "superclasses": str or None,
                "start_line": int,
                "end_line": int
            }
        ],
        "functions": [
            {
                "name": str,
                "class_name": str or None,
                "parameters": str or list,
                "return_type": str or None,
                "decorators": str or list or None,
                "start_line": int,
                "end_line": int
            }
        ],
        "imports": [
            {
                "imported_module": str
            }
        ],
        "endpoints": [
            {
                "http_method": str,
                "path": str,
                "function_name": str
            }
        ]
    }
    """

    @abstractmethod
    def parse(self, code: str, relative_path: str = "") -> Dict[str, List[Any]]:
        pass
