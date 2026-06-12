"""
Prompt Compiler API
====================

The API layer for the prompt compiler. External tools (like Valdya.net chatbots)
can consume these endpoints to fetch or compile templates dynamically.

To run:
    uvicorn api:app --reload --port 8000

Endpoints:
    GET  /partials                  -> list available partials
    GET  /partials/{name}           -> get specific partial content
    POST /partials/{name}           -> create or update a partial

    GET  /templates                 -> list available .j2 templates
    POST /compile                   -> compile a saved template with variables
    
    POST /compile-raw               -> compile a raw Jinja string on the fly

    POST /test-partial              -> run unit test for a partial (pass/fail)
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from compiler.engine import PartialNotFoundError, PromptCompiler
from llm_client import call_llm

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="Prompt Partial Compiler API",
    description="A modular and testable prompt compiler using Jinja2 partials.",
    version="1.1.0",
)

compiler = PromptCompiler(base_dir=BASE_DIR)


# ------------------------------------------------------------------ #
# Pydantic Models
# ------------------------------------------------------------------ #
class PartialContent(BaseModel):
    content: str


class CompileRequest(BaseModel):
    template_name: str = Field(..., examples=["workflow_notion_export.j2"])
    variables: dict[str, str] = Field(default_factory=dict)


class CompileRawRequest(BaseModel):
    template_source: str = Field(
        ..., description="Raw Jinja2 string containing {% include %} tags")
    variables: dict[str, str] = Field(default_factory=dict)


class TestPartialRequest(BaseModel):
    partial_name: str
    mock_input: str
    must_contain: list[str]


# ------------------------------------------------------------------ #
# Partial Library Endpoints
# ------------------------------------------------------------------ #
@app.get("/partials")
def list_partials() -> list[str]:
    return compiler.list_partials()


@app.get("/partials/{name}")
def get_partial(name: str) -> dict:
    try:
        return {"name": name, "content": compiler.get_partial_content(name)}
    except PartialNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/partials/{name}")
def upsert_partial(name: str, body: PartialContent) -> dict:
    path = compiler.save_partial(name, body.content)
    # Clear Jinja cache so templates immediately recognize the updated partial
    compiler.env.cache.clear()
    return {"name": name, "path": str(path), "status": "saved"}


# ------------------------------------------------------------------ #
# Template & Compilation Endpoints
# ------------------------------------------------------------------ #
@app.get("/templates")
def list_templates() -> list[str]:
    return compiler.list_templates()


@app.post("/compile")
def compile_template(req: CompileRequest) -> dict:
    """Compiles a predefined .j2 template from the templates/ folder."""
    try:
        prompt = compiler.compile(req.template_name, req.variables)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"prompt": prompt}


@app.post("/compile-raw")
def compile_raw_template(req: CompileRawRequest) -> dict:
    """
    Compiles a raw Jinja template string passed dynamically.
    Perfect for chatbots sending dynamic workflows on the fly.
    """
    try:
        template = compiler.env.from_string(req.template_source)
        prompt = template.render(**req.variables)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"prompt": prompt}


# ------------------------------------------------------------------ #
# Test Console Endpoint
# ------------------------------------------------------------------ #
@app.post("/test-partial")
def test_partial(req: TestPartialRequest) -> dict:
    try:
        system_prompt = compiler.get_partial_content(req.partial_name)
    except PartialNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    response = call_llm(system_prompt, req.mock_input)
    response_lower = response.lower()
    missing = [kw for kw in req.must_contain if kw.lower()
               not in response_lower]

    return {
        "passed": not missing,
        "missing_keywords": missing,
        "response": response,
    }


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
