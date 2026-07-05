"""
Industrial Knowledge Intelligence - Main API
Run: uvicorn main:app --reload --port 8000
Docs: http://localhost:8000/docs
"""

import os
import sys
import uuid
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / ".env")

# Add compliance folder to path
sys.path.insert(0, str(Path(__file__).parent.parent / "compliance"))

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from ingestion import ingest_document
from rag_chain import ask_question
from knowledge_graph import get_graph_data, add_equipment_node, add_equipment_edge
from compliance_agent import run_compliance_scan

app = FastAPI(
    title="Industrial Knowledge Intelligence",
    description="PS8 - Unified Asset & Operations Brain",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path(__file__).parent.parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)


# ── Models ─────────────────────────────────────────────────────────────────────
class QueryRequest(BaseModel):
    question: str
    doc_type_filter: Optional[str] = None

class GraphNodeRequest(BaseModel):
    tag: str
    name: str
    node_type: str
    metadata: dict = {}

class GraphEdgeRequest(BaseModel):
    source_tag: str
    target_tag: str
    relationship: str


# ── Home ───────────────────────────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <html><body style="font-family:sans-serif;padding:40px;background:#0f172a;color:#f8fafc">
    <h1 style="color:#38bdf8">Industrial Knowledge Intelligence API v2.0</h1>
    <p style="color:#94a3b8">PS8 - Unified Asset & Operations Brain</p>
    <div style="margin-top:30px">
      <a href="/docs" style="background:#38bdf8;color:#0f172a;padding:12px 24px;border-radius:8px;text-decoration:none;font-weight:bold;margin-right:16px">
        Open Swagger UI
      </a>
      <a href="/compliance" style="background:#7c3aed;color:white;padding:12px 24px;border-radius:8px;text-decoration:none;font-weight:bold;margin-right:16px">
        Run Compliance Scan
      </a>
      <a href="/graph" style="background:#334155;color:#f8fafc;padding:12px 24px;border-radius:8px;text-decoration:none;font-weight:bold">
        View Equipment Graph
      </a>
    </div>
    <div style="margin-top:40px;background:#1e293b;padding:24px;border-radius:12px">
      <h3 style="color:#38bdf8">API Endpoints</h3>
      <p><span style="color:#4ade80">POST</span> /query        — Ask a question, get cited answer</p>
      <p><span style="color:#4ade80">POST</span> /ingest       — Upload a document</p>
      <p><span style="color:#60a5fa">GET</span>  /compliance   — Run full OISD compliance scan</p>
      <p><span style="color:#60a5fa">GET</span>  /compliance/critical — Show only critical gaps</p>
      <p><span style="color:#60a5fa">GET</span>  /graph        — Equipment relationships</p>
      <p><span style="color:#60a5fa">GET</span>  /documents    — List ingested documents</p>
    </div>
    </body></html>
    """


# ── Ingest ─────────────────────────────────────────────────────────────────────
@app.post("/ingest")
async def ingest(file: UploadFile = File(...)):
    """Upload a PDF, DOCX, or TXT file and index it."""
    allowed = {".pdf", ".docx", ".txt"}
    suffix = Path(file.filename).suffix.lower()
    if suffix not in allowed:
        raise HTTPException(400, f"Only PDF, DOCX, TXT supported. Got: {suffix}")

    file_id = str(uuid.uuid4())[:8]
    save_path = UPLOAD_DIR / f"{file_id}_{file.filename}"
    save_path.write_bytes(await file.read())

    result = ingest_document(str(save_path), file.filename)
    return {
        "status": "success",
        "filename": file.filename,
        "chunks_indexed": result["chunks"],
        "equipment_tags_found": result["equipment_tags"],
        "doc_type": result["doc_type"]
    }


# ── Query ──────────────────────────────────────────────────────────────────────
@app.post("/query")
def query(req: QueryRequest):
    """
    Ask any question about your industrial documents.

    Example questions:
    - What is the torque spec for pump P-201 impeller bolts?
    - What failures has P-201 had in the last year?
    - What are the OISD requirements for standby pump testing?
    - Is valve V-302 in good condition?
    """
    if not req.question.strip():
        raise HTTPException(400, "Question cannot be empty")
    return ask_question(req.question, doc_type_filter=req.doc_type_filter)


# ── Compliance ─────────────────────────────────────────────────────────────────
@app.get("/compliance")
def compliance():
    """
    Run a full OISD-STD-116 compliance scan against all ingested documents.
    Returns compliance score and detailed findings for each check.
    """
    return run_compliance_scan()


@app.get("/compliance/critical")
def compliance_critical():
    """Return only Critical severity and Non-Compliant items."""
    report = run_compliance_scan()
    critical = [
        c for c in report["checks"]
        if c["severity"] == "Critical" or c["status"] == "NON-COMPLIANT"
    ]
    return {
        "compliance_score": report["compliance_score"],
        "scan_date": report["scan_date"],
        "critical_items": critical,
        "count": len(critical)
    }


# ── Graph ──────────────────────────────────────────────────────────────────────
@app.get("/graph")
def graph():
    return get_graph_data()


@app.post("/graph/node")
def add_node(req: GraphNodeRequest):
    add_equipment_node(req.tag, req.name, req.node_type, req.metadata)
    return {"status": "node added", "tag": req.tag}


@app.post("/graph/edge")
def add_edge(req: GraphEdgeRequest):
    add_equipment_edge(req.source_tag, req.target_tag, req.relationship)
    return {"status": "edge added"}


# ── Documents ──────────────────────────────────────────────────────────────────
@app.get("/documents")
def list_documents():
    files = list(UPLOAD_DIR.glob("*"))
    return {
        "count": len(files),
        "documents": [f.name for f in files if not f.name.startswith('.')]
    }