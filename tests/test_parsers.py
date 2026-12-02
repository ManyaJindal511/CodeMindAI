import sys
from pathlib import Path

# Add backend directory to sys.path
backend_path = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from app.parsers.python_parser import PythonParser
from app.parsers.java_parser import JavaParser
from app.parsers.javascript_parser import JavaScriptParser
from app.parsers.typescript_parser import TypeScriptParser
from app.parsers.factory import ParserFactory

def test_python_parser():
    py_code = """import os
from datetime import datetime

class BaseUser:
    pass

class User(BaseUser):
    def __init__(self, name: str):
        self.name = name

@app.get("/api/users")
def get_users(limit: int = 10) -> list:
    return []
"""
    parser = PythonParser()
    res = parser.parse(py_code, "test.py")

    assert len(res["imports"]) == 2
    assert len(res["classes"]) == 2
    assert res["classes"][1]["name"] == "User"
    assert res["classes"][1]["superclasses"] == "BaseUser"

    assert len(res["functions"]) == 2
    assert res["functions"][1]["name"] == "get_users"

    assert len(res["endpoints"]) == 1
    assert res["endpoints"][0]["http_method"] == "GET"
    assert res["endpoints"][0]["path"] == "/api/users"

def test_java_parser():
    java_code = """package com.example;
import java.util.List;

public interface UserService {
    List<String> getUsers();
}

@RestController
public class UserController implements UserService {

    @GetMapping("/api/v1/users")
    public List<String> getUsers() {
        return List.of("Alice", "Bob");
    }
}
"""
    parser = JavaParser()
    res = parser.parse(java_code, "UserController.java")

    assert len(res["imports"]) == 1
    assert len(res["classes"]) == 2
    
    # Verify endpoint extraction
    assert len(res["endpoints"]) == 1
    assert res["endpoints"][0]["http_method"] == "GET"
    assert res["endpoints"][0]["path"] == "/api/v1/users"

def test_javascript_parser():
    js_code = """import axios from 'axios';
const express = require('express');

class AnalyticsService extends BaseService {
    track(event) {}
}

function calculateSum(a, b) {
    return a + b;
}

const handleRequest = (req, res) => {};

app.post('/api/data', handleRequest);
"""
    parser = JavaScriptParser()
    res = parser.parse(js_code, "app.js")

    assert len(res["imports"]) == 2
    assert len(res["classes"]) == 1
    assert res["classes"][0]["name"] == "AnalyticsService"
    assert res["classes"][0]["superclasses"] == "BaseService"

    assert len(res["functions"]) == 2

    assert len(res["endpoints"]) == 1
    assert res["endpoints"][0]["http_method"] == "POST"
    assert res["endpoints"][0]["path"] == "/api/data"

def test_typescript_parser():
    ts_code = """import { Controller, Get } from '@nestjs/common';

export interface UserDTO {
    id: string;
    name: string;
}

@Controller('users')
export class UserController {
    @Get('/all')
    async findAll(): Promise<UserDTO[]> {
        return [];
    }
}
"""
    parser = TypeScriptParser()
    res = parser.parse(ts_code, "user.controller.ts")

    assert len(res["imports"]) == 1
    assert len(res["classes"]) >= 1

    # Verify NestJS endpoint extraction
    assert len(res["endpoints"]) == 1
    assert res["endpoints"][0]["http_method"] == "GET"
    assert res["endpoints"][0]["path"] == "/all"

def test_parser_factory():
    p1 = ParserFactory.get_parser("Python", "main.py")
    assert isinstance(p1, PythonParser)

    p2 = ParserFactory.get_parser("Java", "App.java")
    assert isinstance(p2, JavaParser)

    p3 = ParserFactory.get_parser("JavaScript", "index.jsx")
    assert isinstance(p3, JavaScriptParser)

    p4 = ParserFactory.get_parser("TypeScript", "App.tsx")
    assert isinstance(p4, TypeScriptParser)
