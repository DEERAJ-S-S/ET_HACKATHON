"""
Ingest all sample documents into ChromaDB.
Run ONCE before starting the server.
Usage: python seed_documents.py
"""

import sys, os
from pathlib import Path

os.chdir(Path(__file__).parent)
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / ".env")

from ingestion import ingest_document

DOCS = Path(__file__).parent.parent / "data" / "sample_docs"

def main():
    docs = list(DOCS.glob("*.txt")) + list(DOCS.glob("*.pdf"))
    if not docs:
        print(f"ERROR: No documents found in {DOCS}")
        return

    print(f"\n{'='*50}")
    print(f"  Ingesting {len(docs)} documents into ChromaDB")
    print(f"{'='*50}")

    for doc in docs:
        result = ingest_document(str(doc), doc.name)
        icon = "✓" if result["chunks"] > 0 else "✗"
        print(f"\n  {icon} {doc.name}")
        print(f"     Chunks : {result['chunks']}")
        print(f"     Type   : {result['doc_type']}")
        print(f"     Tags   : {result['equipment_tags']}")

    print(f"\n{'='*50}")
    print("  All documents ingested!")
    print("  Next: uvicorn main:app --reload --port 8000")
    print(f"{'='*50}\n")

if __name__ == "__main__":
    main()
