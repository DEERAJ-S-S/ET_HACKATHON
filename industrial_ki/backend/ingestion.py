"""
Ingestion Pipeline
Parse → Chunk → Embed → Store in ChromaDB (runs 100% locally, no cloud needed)
"""

import re
import os
from pathlib import Path

# ── ChromaDB ───────────────────────────────────────────────────────────────────
def _get_collection():
    import chromadb
    db_path = str(Path(__file__).parent.parent / "chroma_db")
    client = chromadb.PersistentClient(path=db_path)
    return client.get_or_create_collection(
        name="industrial_docs",
        metadata={"hnsw:space": "cosine"}
    )


# ── Embedder ───────────────────────────────────────────────────────────────────
_embedder_cache = None

def _get_embedder():
    global _embedder_cache
    if _embedder_cache:
        return _embedder_cache

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if api_key:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        def embed(texts):
            resp = client.embeddings.create(model="text-embedding-3-small", input=texts)
            return [d.embedding for d in resp.data]
        print("[EMBED] Using OpenAI embeddings")
        _embedder_cache = embed
    else:
        from sentence_transformers import SentenceTransformer
        print("[EMBED] Loading free local model... (1-2 min first time)")
        model = SentenceTransformer("all-MiniLM-L6-v2")
        def embed(texts):
            return model.encode(texts, show_progress_bar=False).tolist()
        print("[EMBED] Local model ready ✓")
        _embedder_cache = embed

    return _embedder_cache


# ── Equipment tag extractor ────────────────────────────────────────────────────
EQUIP_RE = re.compile(r'\b([A-Z]{1,3}-\d{3,4}[A-Z]?)\b')

def _extract_tags(text):
    return list(set(EQUIP_RE.findall(text)))


# ── Doc type detector ──────────────────────────────────────────────────────────
def _detect_type(filename, preview):
    n = filename.lower()
    p = preview.lower()
    if any(w in n for w in ["maint", "manual", "oem", "work_order"]):
        return "maintenance"
    if any(w in n for w in ["insp", "audit"]):
        return "inspection"
    if any(w in n for w in ["oisd", "reg", "sop", "procedure", "factory"]):
        return "regulation"
    if any(w in p for w in ["work order", "corrective", "preventive"]):
        return "maintenance"
    if any(w in p for w in ["inspection", "non-conformance"]):
        return "inspection"
    if any(w in p for w in ["shall", "regulation", "standard", "compliance"]):
        return "regulation"
    return "general"


# ── Parser ─────────────────────────────────────────────────────────────────────
def _parse(file_path):
    suffix = Path(file_path).suffix.lower()

    if suffix == ".txt":
        return Path(file_path).read_text(encoding="utf-8", errors="ignore")

    elif suffix == ".pdf":
        try:
            import fitz
            doc = fitz.open(file_path)
            pages = []
            for i, page in enumerate(doc):
                text = page.get_text()
                if text.strip():
                    pages.append(f"[PAGE {i+1}]\n{text}")
            return "\n\n".join(pages)
        except Exception:
            from pypdf import PdfReader
            reader = PdfReader(file_path)
            pages = []
            for i, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                pages.append(f"[PAGE {i+1}]\n{text}")
            return "\n\n".join(pages)

    elif suffix == ".docx":
        from docx import Document
        doc = Document(file_path)
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())

    return Path(file_path).read_text(encoding="utf-8", errors="ignore")


# ── Chunker ────────────────────────────────────────────────────────────────────
def _chunk(text, size=400, overlap=50):
    chunks = []
    current_page = 1
    segments = re.split(r'\[PAGE (\d+)\]', text)
    pairs = []
    i = 0
    while i < len(segments):
        seg = segments[i].strip()
        if seg.isdigit():
            current_page = int(seg)
        elif seg:
            pairs.append((seg, current_page))
        i += 1
    if not pairs:
        pairs = [(text, 1)]
    for seg_text, page in pairs:
        words = seg_text.split()
        for start in range(0, len(words), size - overlap):
            chunk_words = words[start: start + size]
            if len(chunk_words) < 15:
                continue
            chunks.append({"text": " ".join(chunk_words), "page": page})
    return chunks


# ── Main function ──────────────────────────────────────────────────────────────
def ingest_document(file_path, original_filename):
    print(f"\n[INGEST] Processing: {original_filename}")
    raw = _parse(file_path)

    if not raw.strip():
        return {"chunks": 0, "equipment_tags": [], "doc_type": "unknown"}

    doc_type = _detect_type(original_filename, raw[:500])
    tags = _extract_tags(raw)
    chunks = _chunk(raw)

    print(f"[INGEST] Type={doc_type} | Tags={tags} | Chunks={len(chunks)}")

    if not chunks:
        return {"chunks": 0, "equipment_tags": tags, "doc_type": doc_type}

    embedder = _get_embedder()
    embeddings = embedder([c["text"] for c in chunks])

    collection = _get_collection()
    stem = Path(original_filename).stem

    ids, docs, metas = [], [], []
    for i, (chunk, emb) in enumerate(zip(chunks, embeddings)):
        ids.append(f"{stem}_{i}")
        docs.append(chunk["text"])
        metas.append({
            "filename": original_filename,
            "page": chunk["page"],
            "doc_type": doc_type,
            "equipment_tags": ",".join(tags),
        })

    collection.upsert(ids=ids, embeddings=embeddings, documents=docs, metadatas=metas)
    print(f"[INGEST] Done — {len(chunks)} chunks stored ✓")

    from knowledge_graph import add_equipment_node
    for tag in tags:
        add_equipment_node(tag, tag, "equipment", {"source": original_filename})

    return {"chunks": len(chunks), "equipment_tags": tags, "doc_type": doc_type}
