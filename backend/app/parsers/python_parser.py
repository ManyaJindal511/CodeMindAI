import ast
import json
from typing import Dict, List, Any, Optional
from app.parsers.base import BaseParser

class PythonParser(BaseParser):
    def parse(self, code: str, relative_path: str = "") -> Dict[str, List[Any]]:
        result = {
            "classes": [],
            "functions": [],
            "imports": [],
            "endpoints": []
        }

        try:
            tree = ast.parse(code)
        except Exception:
            return result

        class PythonASTVisitor(ast.NodeVisitor):
            def __init__(self):
                self.current_class: Optional[str] = None

            def visit_Import(self, node: ast.Import):
                for alias in node.names:
                    result["imports"].append({
                        "imported_module": alias.name
                    })
                self.generic_visit(node)

            def visit_ImportFrom(self, node: ast.ImportFrom):
                module = node.module or ""
                for alias in node.names:
                    mod_name = f"{module}.{alias.name}" if module else alias.name
                    result["imports"].append({
                        "imported_module": mod_name
                    })
                self.generic_visit(node)

            def visit_ClassDef(self, node: ast.ClassDef):
                bases = [ast.unparse(b) for b in node.bases] if hasattr(ast, 'unparse') else []
                superclasses_str = ", ".join(bases) if bases else None

                end_line = getattr(node, 'end_lineno', node.lineno)
                result["classes"].append({
                    "name": node.name,
                    "superclasses": superclasses_str,
                    "start_line": node.lineno,
                    "end_line": end_line
                })

                old_class = self.current_class
                self.current_class = node.name
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        self.visit_FunctionDef_custom(item, is_method=True)
                self.current_class = old_class

            def visit_FunctionDef(self, node: ast.FunctionDef):
                if not self.current_class:
                    self.visit_FunctionDef_custom(node, is_method=False)
                self.generic_visit(node)

            def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
                if not self.current_class:
                    self.visit_FunctionDef_custom(node, is_method=False)
                self.generic_visit(node)

            def visit_FunctionDef_custom(self, node, is_method: bool = False):
                # Parameters
                args = [a.arg for a in node.args.args]
                params_json = json.dumps(args)

                # Return type annotation
                return_type = None
                if node.returns:
                    if hasattr(ast, 'unparse'):
                        return_type = ast.unparse(node.returns)
                    else:
                        return_type = getattr(node.returns, 'id', None)

                # Decorators
                decorators = []
                for dec in node.decorator_list:
                    if hasattr(ast, 'unparse'):
                        dec_str = ast.unparse(dec)
                    elif isinstance(dec, ast.Name):
                        dec_str = dec.id
                    elif isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute):
                        dec_str = dec.func.attr
                    else:
                        dec_str = str(dec)
                    decorators.append(dec_str)

                    # Endpoint detection (FastAPI / Flask / Django)
                    self._check_and_extract_endpoint(dec_str, node.name)

                decorators_str = ", ".join(decorators) if decorators else None
                end_line = getattr(node, 'end_lineno', node.lineno)

                result["functions"].append({
                    "name": node.name,
                    "class_name": self.current_class if is_method else None,
                    "parameters": params_json,
                    "return_type": return_type,
                    "decorators": decorators_str,
                    "start_line": node.lineno,
                    "end_line": end_line
                })

            def _check_and_extract_endpoint(self, dec_str: str, func_name: str):
                """Check if decorator matches FastAPI/Flask REST routes."""
                methods = ["GET", "POST", "PUT", "DELETE", "PATCH"]
                for m in methods:
                    patterns = [f".{m.lower()}(", f"@{m.lower()}("]
                    for p in patterns:
                        if p in dec_str.lower():
                            # Extract path inside quotes
                            path = "/"
                            import re
                            match = re.search(r'["\']([^"\']+)["\']', dec_str)
                            if match:
                                path = match.group(1)
                            result["endpoints"].append({
                                "http_method": m,
                                "path": path,
                                "function_name": func_name
                            })
                            return

                # Flask @app.route("/path", methods=["POST"])
                if ".route(" in dec_str.lower():
                    import re
                    path_match = re.search(r'["\']([^"\']+)["\']', dec_str)
                    path = path_match.group(1) if path_match else "/"
                    method = "GET"
                    if "methods=" in dec_str.lower():
                        m_match = re.search(r'methods=\[?["\']?(\w+)["\']?\]?', dec_str, re.IGNORECASE)
                        if m_match:
                            method = m_match.group(1).upper()
                    result["endpoints"].append({
                        "http_method": method,
                        "path": path,
                        "function_name": func_name
                    })

        visitor = PythonASTVisitor()
        visitor.visit(tree)
        return result
