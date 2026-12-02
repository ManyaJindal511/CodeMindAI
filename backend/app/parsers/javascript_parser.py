import re
import json
from typing import Dict, List, Any
from app.parsers.base import BaseParser

class JavaScriptParser(BaseParser):
    def parse(self, code: str, relative_path: str = "") -> Dict[str, List[Any]]:
        result = {
            "classes": [],
            "functions": [],
            "imports": [],
            "endpoints": []
        }

        lines = code.split("\n")

        # 1. Imports: ES6 import & CommonJS require
        import_es6_pattern = re.compile(r'import\s+(?:[\w\s{},*]+)\s+from\s+[\'"]([^\'"]+)[\'"]')
        import_cjs_pattern = re.compile(r'(?:const|let|var)\s+[\w\s{},*]+\s*=\s*require\([\'"]([^\'"]+)[\'"]\)')
        
        for i, line in enumerate(lines, start=1):
            line_str = line.strip()
            
            es6_match = import_es6_pattern.search(line_str)
            if es6_match:
                result["imports"].append({"imported_module": es6_match.group(1)})
                continue

            cjs_match = import_cjs_pattern.search(line_str)
            if cjs_match:
                result["imports"].append({"imported_module": cjs_match.group(1)})
                continue

        # 2. Classes: class MyClass extends Parent
        class_pattern = re.compile(r'\bclass\s+([A-Za-z0-9_]+)(?:\s+extends\s+([A-Za-z0-9_.]+))?')
        for i, line in enumerate(lines, start=1):
            match = class_pattern.search(line)
            if match:
                class_name = match.group(1)
                super_class = match.group(2)
                end_line = self._estimate_end_line(lines, i)
                result["classes"].append({
                    "name": class_name,
                    "superclasses": super_class,
                    "start_line": i,
                    "end_line": end_line
                })

        # 3. Functions: function declarations & arrow functions
        func_decl_pattern = re.compile(r'\b(?:async\s+)?function\s+([A-Za-z0-9_]+)\s*\(([^)]*)\)')
        arrow_func_pattern = re.compile(r'\b(?:const|let|var|export\s+const|export\s+default\s+function)\s+([A-Za-z0-9_]+)\s*=\s*(?:async\s*)?\(([^)]*)\)\s*=>')
        
        for i, line in enumerate(lines, start=1):
            # Function declaration
            m1 = func_decl_pattern.search(line)
            if m1:
                func_name = m1.group(1)
                raw_params = [p.strip() for p in m1.group(2).split(",") if p.strip()]
                end_line = self._estimate_end_line(lines, i)
                result["functions"].append({
                    "name": func_name,
                    "class_name": None,
                    "parameters": json.dumps(raw_params),
                    "return_type": None,
                    "decorators": None,
                    "start_line": i,
                    "end_line": end_line
                })
                continue

            # Arrow function
            m2 = arrow_func_pattern.search(line)
            if m2:
                func_name = m2.group(1)
                raw_params = [p.strip() for p in m2.group(2).split(",") if p.strip()]
                end_line = self._estimate_end_line(lines, i)
                result["functions"].append({
                    "name": func_name,
                    "class_name": None,
                    "parameters": json.dumps(raw_params),
                    "return_type": None,
                    "decorators": None,
                    "start_line": i,
                    "end_line": end_line
                })

        # 4. Express / REST Endpoints: app.get('/path', ...), router.post('/path', ...)
        endpoint_pattern = re.compile(r'\b(app|router|server)\.(get|post|put|delete|patch|all)\s*\(\s*[\'"]([^\'"]+)[\'"]')
        for i, line in enumerate(lines, start=1):
            m_ep = endpoint_pattern.search(line)
            if m_ep:
                http_method = m_ep.group(2).upper()
                path = m_ep.group(3)
                result["endpoints"].append({
                    "http_method": http_method,
                    "path": path,
                    "function_name": None
                })

        return result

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
        return min(start_line + 20, len(lines))
