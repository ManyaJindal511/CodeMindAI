import re
import json
from typing import Dict, List, Any
from app.parsers.javascript_parser import JavaScriptParser

class TypeScriptParser(JavaScriptParser):
    def parse(self, code: str, relative_path: str = "") -> Dict[str, List[Any]]:
        # Run base JS parsing rules first
        result = super().parse(code, relative_path)

        lines = code.split("\n")

        # 1. TypeScript Interfaces: interface UserProps extends BaseProps
        interface_pattern = re.compile(r'\binterface\s+([A-Za-z0-9_]+)(?:\s+extends\s+([A-Za-z0-9_.,\s]+))?')
        for i, line in enumerate(lines, start=1):
            match = interface_pattern.search(line)
            if match:
                interface_name = match.group(1)
                super_interface = match.group(2)
                end_line = self._estimate_end_line(lines, i)
                result["classes"].append({
                    "name": interface_name,
                    "superclasses": f"interface extends {super_interface.strip()}" if super_interface else "interface",
                    "start_line": i,
                    "end_line": end_line
                })

        # 2. NestJS Decorator Endpoints: @Get('/path'), @Post('/path')
        nestjs_pattern = re.compile(r'@(Get|Post|Put|Delete|Patch)\s*\(\s*[\'"]([^\'"]+)[\'"]')
        for i, line in enumerate(lines, start=1):
            match = nestjs_pattern.search(line)
            if match:
                http_method = match.group(1).upper()
                path = match.group(2)
                
                # Peek next lines for handler function name
                func_name = None
                if i < len(lines):
                    next_line = lines[i].strip()
                    fn_match = re.search(r'\b(?:async\s+)?([A-Za-z0-9_]+)\s*\(', next_line)
                    if fn_match:
                        func_name = fn_match.group(1)

                result["endpoints"].append({
                    "http_method": http_method,
                    "path": path,
                    "function_name": func_name
                })

        return result
