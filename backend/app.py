"""SupplementRx API for evidence search, graph lookup, and guarded chat."""
import os
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field, field_validator

from .chat import ChatUnavailable, answer_chat
from .graph import client as graph_api
from .openai_api import CHAT_PATH, MODEL_ID, ChatCompletion, ChatCompletionRequest
from .retriever import rank

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT.parent / ".env", override=False)
os.environ.setdefault("HF_HUB_OFFLINE", "1")

DISCLAIMER = (
    "Retrieved source text only. This does not generate an answer or check safety. "
    "Match labels are a rough relevance guide, not a clinical judgment."
)
STRONG_RERANK, WEAK_RERANK = 10, 0
SOURCES = ("natmed", "dsld", "reddit")

_searcher = None
_search_lock = threading.Lock()


@asynccontextmanager
async def lifespan(_app):
    try:
        yield
    finally:
        graph_api.close()


app = FastAPI(
    title="SupplementRx API",
    version="0.2.0",
    description="Source-specific search, graph lookups, and evidence-grounded supplement chat.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:3000", "http://localhost:3000", "http://127.0.0.1:5173", "http://localhost:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def search_status():
    runs = sorted(p for p in (ROOT / "data/embeddings").glob("medcpt-bm25-v1-*") if p.is_dir())
    if len(runs) != 1 or not (runs[0] / "manifest.json").is_file():
        return {"ready": False, "reason": "Search indexes are not built. Run ./backend/setup.sh from the repository root."}
    return {"ready": True, "run": runs[0].name}


def get_searcher():
    global _searcher
    status = search_status()
    if not status["ready"]:
        raise HTTPException(status_code=503, detail=status["reason"])
    with _search_lock:
        if _searcher is None:
            from .scripts import retrieval
            try:
                _searcher = retrieval.Searcher()
            except SystemExit as error:
                raise HTTPException(status_code=503, detail=str(error)) from error
    return _searcher


def match_label(score):
    if score >= STRONG_RERANK:
        return "strong"
    if score >= WEAK_RERANK:
        return "moderate"
    return "weak"


def json_safe(value):
    if isinstance(value, set):
        return sorted(json_safe(item) for item in value)
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    return value


def hit_payload(source, result):
    chunk = result["chunk"]
    rerank = result.get("rerank")
    return {
        "source": source,
        "context": chunk.get("context"),
        "text": chunk.get("index_text"),
        "chunk_id": chunk.get("chunk_id"),
        "kg_node_id": chunk.get("kg_node_id"),
        "kg_node_type": chunk.get("kg_node_type"),
        "parent_node_id": chunk.get("parent_node_id"),
        "parent_node_type": chunk.get("parent_node_type"),
        "linked_node_ids": chunk.get("linked_node_ids") or [],
        "evidence_ids": chunk.get("evidence_ids") or [],
        "review_status": chunk.get("review_status"),
        "evidence_role": chunk.get("evidence_role"),
        "title": chunk.get("title"),
        "section": chunk.get("section"),
        "source_url": chunk.get("source_url"),
        "topics_direct": chunk.get("topics_direct") or [],
        "topics_inherited": chunk.get("topics_inherited") or [],
        "flags": sorted(chunk.get("flags") or []),
        "same_text_chunk_ids": result.get("same_text") or [],
        "rerank": rerank,
        "match": match_label(rerank) if rerank is not None else None,
        "ranks": result.get("ranks") or {},
        "extra": chunk.get("extra") or {},
    }


def attach_graph(hits):
    """Look up each hit's graph node id. Missing configuration is reported, not fatal."""
    if not graph_api.configured():
        return {"available": False, "reason": "Neo4j is not configured."}
    seen = {}
    for hit in hits:
        for node_id in [hit.get("kg_node_id"), hit.get("parent_node_id"), *(hit.get("linked_node_ids") or [])]:
            if not node_id or node_id in seen:
                continue
            try:
                seen[node_id] = graph_api.lookup(node_id, limit=10)
            except Exception:
                seen[node_id] = {"id": node_id, "error": "Neo4j lookup failed."}
    return {"available": True, "nodes": seen}


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    mode: str = "hybrid"
    sources: list[str] = Field(default_factory=lambda: list(SOURCES))
    k: int = Field(3, ge=1, le=20)
    rerank: bool = True
    include_graph: bool = False

    @field_validator("mode")
    @classmethod
    def known_mode(cls, value):
        if value not in ("bm25", "dense", "hybrid"):
            raise ValueError("mode must be bm25, dense, or hybrid")
        return value

    @field_validator("sources")
    @classmethod
    def known_sources(cls, value):
        if not value or any(source not in SOURCES for source in value):
            raise ValueError("sources must be chosen from natmed, dsld, and reddit")
        ordered = []
        for source in value:
            if source not in ordered:
                ordered.append(source)
        return ordered

    @field_validator("query")
    @classmethod
    def query_text(cls, value):
        text = value.strip()
        if not text:
            raise ValueError("query is empty")
        return text


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def home():
    return """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>SupplementRx API</title>
</head>
<body>
  <main>
    <h1>SupplementRx API</h1>
    <p><a href="http://127.0.0.1:5173/">Open the chat app</a></p>
    <p><a href="/docs">Open API documentation</a> to try <code>POST /v1/search</code> and other endpoints.</p>
  </main>
</body>
</html>"""


@app.get("/health")
def health():
    return {
        "status": "ok",
        "search": search_status(),
        "graph": {"configured": graph_api.configured()},
        "chat": {"configured": all(os.environ.get(key) for key in (
            "ASU_LLM_BASE_URL", "ASU_LLM_API_KEY", "ASU_LLM_MODEL",
        ))},
    }


@app.post("/v1/search")
def search(body: SearchRequest):
    searcher = get_searcher()
    try:
        found = rank(searcher, body.query, body.mode, body.sources, body.k, body.rerank)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    results = {
        source: [json_safe(hit_payload(source, hit)) for hit in found.get(source, [])]
        for source in body.sources
    }
    payload = {
        "query": body.query,
        "mode": body.mode,
        "rerank": body.rerank,
        "k": body.k,
        "disclaimer": DISCLAIMER,
        "results": results,
    }
    if body.include_graph:
        flat = [hit for hits in results.values() for hit in hits]
        payload["graph"] = json_safe(attach_graph(flat))
    return payload


@app.get("/v1/graph/node")
def graph_node(
    id: str = Query(min_length=1, max_length=250),
    limit: int = Query(25, ge=1, le=graph_api.MAX_NEIGHBORS),
):
    try:
        graph_api.check_node_id(id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    if not graph_api.configured():
        raise HTTPException(
            status_code=503,
            detail="Neo4j is not configured. Set NEO4J_URI, NEO4J_USERNAME, and NEO4J_PASSWORD.",
        )
    try:
        node = graph_api.lookup(id, limit=limit)
    except Exception as error:
        raise HTTPException(status_code=503, detail="Neo4j lookup failed.") from error
    if node is None:
        raise HTTPException(status_code=404, detail="Graph node not found.")
    return json_safe(node)


def completion_error(status, message, code, param=None, kind="invalid_request_error"):
    return JSONResponse(
        status_code=status,
        content={"error": {"message": message, "type": kind, "param": param, "code": code}},
    )


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, error: RequestValidationError):
    if request.url.path.rstrip("/") != CHAT_PATH:
        return await request_validation_exception_handler(request, error)
    first = error.errors()[0]
    field = ".".join(str(part) for part in first["loc"][1:]) if first["type"] != "extra_forbidden" else None
    return completion_error(400, first["msg"], "invalid_request", field or None)


@app.get("/v1/models")
def list_models():
    return {
        "object": "list",
        "data": [{"id": MODEL_ID, "object": "model", "created": 0, "owned_by": "supplementrx"}],
    }


@app.post(CHAT_PATH, response_model=ChatCompletion)
def complete_chat(body: ChatCompletionRequest):
    if body.stream:
        return completion_error(400, "This endpoint supports stream=false.", "unsupported_value", "stream")
    if body.model not in {MODEL_ID, os.environ.get("ASU_LLM_MODEL")}:
        return completion_error(404, "Select a model from GET /v1/models.", "model_not_found", "model")
    try:
        result = answer_chat(
            messages=[message.model_dump() for message in body.messages],
            get_searcher=get_searcher,
            graph_context=graph_api.chat_context,
        )
    except ChatUnavailable as error:
        return completion_error(503, str(error), "service_unavailable", kind="server_error")
    except HTTPException:
        return completion_error(503, "Evidence search is unavailable.", "search_unavailable", kind="server_error")
    except Exception:
        return completion_error(500, "SupplementRx could not complete the request.", "internal_error", kind="server_error")
    return {
        "id": f"chatcmpl-{uuid4().hex}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": body.model,
        "choices": [{
            "index": 0,
            "message": {"role": "assistant", "content": result["answer"]},
            "finish_reason": "stop",
        }],
        "supplementrx": {
            "status": result["status"],
            "safety": result["safety"],
            "citations": result["citations"],
        },
    }
