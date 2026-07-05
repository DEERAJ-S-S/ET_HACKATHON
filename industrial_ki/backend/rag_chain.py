"""
RAG Chain - Retrieval Augmented Generation
Question → Embed → Search → LLM → Cited Answer

Works in 3 modes:
1. OpenAI (best) - set OPENAI_API_KEY in .env
2. Ollama (free) - install from https://ollama.com then: ollama pull llama3.2
3. Excerpt mode  - shows raw document chunks with citations (no LLM needed)
"""

import os
from ingestion import _get_embedder, _get_collection

SYSTEM_PROMPT = """You are an Industrial Knowledge Intelligence assistant.
You help engineers and technicians find information from plant documents instantly.

RULES:
1. Answer ONLY using the context provided below. No outside knowledge.
2. Cite every fact like this: [Source: filename, p.PAGE]
3. If the answer is not in the context, say: "The documents do not contain this information."
4. Be concise and technically precise.
5. For safety-related answers, start with: WARNING:
"""


def _build_prompt(question, chunks):
    parts = []
    for i, c in enumerate(chunks):
        m = c["metadata"]
        parts.append(
            f"[Context {i+1}] File: {m.get('filename','?')} | "
            f"Page: {m.get('page','?')} | Type: {m.get('doc_type','?')}\n"
            f"{c['document']}"
        )
    return "\n\n---\n\n".join(parts) + f"\n\nQuestion: {question}\n\nAnswer:"


def _openai_answer(prompt):
    from openai import OpenAI
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ],
        temperature=0.1,
        max_tokens=800
    )
    return resp.choices[0].message.content.strip()


def _ollama_answer(prompt):
    import urllib.request, json
    payload = json.dumps({
        "model": "llama3.2",
        "prompt": f"{SYSTEM_PROMPT}\n\n{prompt}",
        "stream": False
    }).encode()
    try:
        req = urllib.request.Request(
            "http://localhost:11434/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read()).get("response", "No response from Ollama")
    except Exception:
        return None


def _excerpt_answer(chunks):
    """
    Fallback: return the most relevant document excerpts with citations.
    This works with NO LLM — pure retrieval only.
    """
    lines = ["Here are the most relevant excerpts from your documents:\n"]
    for i, c in enumerate(chunks[:3]):
        m = c["metadata"]
        excerpt = c["document"][:400].strip()
        lines.append(
            f"📄 [{m.get('filename','?')}, p.{m.get('page','?')}]\n{excerpt}\n"
        )
    lines.append(
        "\n💡 Tip: Add an OpenAI key to .env or install Ollama for natural language answers."
    )
    return "\n".join(lines)


def ask_question(question, doc_type_filter=None, top_k=5):
    collection = _get_collection()
    count = collection.count()

    if count == 0:
        return {
            "answer": "⚠️ No documents ingested yet. Please run seed_documents.py first.",
            "sources": [],
            "confidence": "none"
        }

    embedder = _get_embedder()
    q_vec = embedder([question])[0]
    where = {"doc_type": {"$eq": doc_type_filter}} if doc_type_filter else None

    results = collection.query(
        query_embeddings=[q_vec],
        n_results=min(top_k, count),
        where=where,
        include=["documents", "metadatas", "distances"]
    )

    if not results["documents"][0]:
        return {"answer": "No relevant content found in documents.", "sources": [], "confidence": "none"}

    chunks = [
        {"document": d, "metadata": m, "distance": dist}
        for d, m, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        )
    ]

    # Try LLMs in order: OpenAI → Ollama → Excerpt fallback
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if api_key:
        answer = _openai_answer(_build_prompt(question, chunks))
    else:
        answer = _ollama_answer(_build_prompt(question, chunks))
        if answer is None:
            answer = _excerpt_answer(chunks)

    # Build deduplicated source list
    seen, sources = set(), []
    for c in chunks:
        m = c["metadata"]
        key = f"{m.get('filename')}_{m.get('page')}"
        if key not in seen:
            seen.add(key)
            sources.append({
                "filename": m.get("filename", "?"),
                "page": m.get("page", "?"),
                "doc_type": m.get("doc_type", "?"),
                "relevance_score": round(1 - c["distance"], 3)
            })

    dists = [c["distance"] for c in chunks]
    avg = sum(dists) / len(dists)
    confidence = "high" if avg < 0.3 else "medium" if avg < 0.55 else "low"

    return {"answer": answer, "sources": sources, "confidence": confidence}
