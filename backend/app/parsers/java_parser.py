import re
import json
import javalang
from typing import Dict, List, Any
from app.parsers.base import BaseParser

class JavaParser(BaseParser):
    def parse(self, code: str, relative_path: str = "") -> Dict[str, List[Any]]:
        result = {
            "classes": [],
            "functions": [],
            "imports": [],
            "endpoints": []
        }

        try:
            tree = javalang.parse.parse(code)
        except Exception:
            return self._fallback_regex_parse(code)

        lines = code.split("\n")

        # Process imports
        if tree.imports:
            for imp in tree.imports:
                result["imports"].append({
                    "imported_module": imp.path
                })

        # Process class & interface declarations
        for path, node in tree.filter(javalang.tree.ClassDeclaration):
            start_line = node.position.line if node.position else 1
            end_line = self._estimate_end_line(lines, start_line)

            superclasses = []
            if node.extends:
                superclasses.append(node.extends.name)
            if node.implements:
                superclasses.extend([impl.name for impl in node.implements])
            super_str = ", ".join(superclasses) if superclasses else None

            result["classes"].append({
                "name": node.name,
                "superclasses": super_str,
                "start_line": start_line,
                "end_line": end_line
            })

            self._extract_methods(node, node.name, lines, result)

        for path, node in tree.filter(javalang.tree.InterfaceDeclaration):
            start_line = node.position.line if node.position else 1
            end_line = self._estimate_end_line(lines, start_line)

            extends = [ext.name for ext in node.extends] if node.extends else []
            super_str = f"interface extends {', '.join(extends)}" if extends else "interface"

            result["classes"].append({
                "name": node.name,
                "superclasses": super_str,
                "start_line": start_line,
                "end_line": end_line
            })

            self._extract_methods(node, node.name, lines, result)

        return result

    def _extract_methods(self, class_node, class_name: str, lines: List[str], result: Dict[str, List[Any]]):
        if not hasattr(class_node, 'methods') or not class_node.methods:
            return

        for m in class_node.methods:
            start_line = m.position.line if m.position else 1
            end_line = self._estimate_end_line(lines, start_line)

            params = [p.name for p in m.parameters] if m.parameters else []
            params_json = json.dumps(params)

            return_type = m.return_type.name if m.return_type and hasattr(m.return_type, 'name') else "void"

            annotations = []
            if m.annotations:
                for ann in m.annotations:
                    ann_name = ann.name
                    annotations.append(ann_name)
                    self._check_java_endpoint(ann_name, ann.element, m.name, result)

            result["functions"].append({
                "name": m.name,
                "class_name": class_name,
                "parameters": params_json,
                "return_type": return_type,
                "decorators": ", ".join(annotations) if annotations else None,
                "start_line": start_line,
                "end_line": end_line
            })

    def _check_java_endpoint(self, ann_name: str, ann_elem, func_name: str, result: Dict[str, List[Any]]):
        mapping_methods = {
            "GetMapping": "GET",
            "PostMapping": "POST",
            "PutMapping": "PUT",
            "DeleteMapping": "DELETE",
            "PatchMapping": "PATCH",
            "RequestMapping": "GET",
        }
        if ann_name in mapping_methods:
            http_method = mapping_methods[ann_name]
            path = "/"
            if ann_elem:
                try:
                    if hasattr(ann_elem, 'value'):
                        path = str(ann_elem.value).strip('"')
                    elif isinstance(ann_elem, str):
                        path = ann_elem.strip('"')
                except Exception:
                    path = "/"
            result["endpoints"].append({
                "http_method": http_method,
                "path": path,
                "function_name": func_name
            })

    def _estimate_end_line(self, lines: List[str], start_line: int) -> int:
        open_braces = 0
        started = False
        for idx in range(start_line - 1, len(lines)):
            line = lines[idx]
            for char in line:
                if char == '{':
                    open_braces += 1
                    started = True
                elif char == '}':
                    open_braces -= 1
                    if started and open_braces == 0:
                        return idx + 1
        return min(start_line + 15, len(lines))

    def _fallback_regex_parse(self, code: str) -> Dict[str, List[Any]]:
        result = {"classes": [], "functions": [], "imports": [], "endpoints": []}
        lines = code.split("\n")
        
        for i, line in enumerate(lines, start=1):
            line_str = line.strip()
            # Imports
            if line_str.startswith("import "):
                mod = line_str.replace("import ", "").rstrip(";").strip()
                result["imports"].append({"imported_module": mod})
            # Classes
            class_match = re.search(r'\b(class|interface)\s+(\w+)', line_str)
            if class_match:
                result["classes"].append({
                    "name": class_match.group(2),
                    "superclasses": None,
                    "start_line": i,
                    "end_line": min(i + 30, len(lines))
                })
            # Methods
            method_match = re.search(r'\b(public|private|protected|static|\s)+[\w<>\[\]]+\s+(\w+)\s*\(([^)]*)\)', line_str)
            if method_match and not line_str.startswith("if") and not line_str.startswith("while"):
                result["functions"].append({
                    "name": method_match.group(2),
                    "class_name": None,
                    "parameters": json.dumps([p.strip() for p in method_match.group(3).split(",") if p.strip()]),
                    "return_type": None,
                    "decorators": None,
                    "start_line": i,
                    "end_line": min(i + 15, len(lines))
                })
        return result
