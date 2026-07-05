"""
Smoke test - verify everything works end to end.
Usage: python test_system.py
"""

import sys, os
from pathlib import Path

os.chdir(Path(__file__).parent)
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / ".env")

from rag_chain import ask_question
from knowledge_graph import get_graph_data

QUESTIONS = [
    "What is the correct torque spec for pump P-201 impeller bolts?",
    "What failures has P-201 had in the last year?",
    "What are the OISD requirements for standby pump testing?",
    "Is valve V-302 in good condition?",
    "What is the maximum vibration limit for P-201?",
]

def main():
    print("\n" + "="*60)
    print("  INDUSTRIAL KI — SYSTEM TEST")
    print("="*60)

    g = get_graph_data()
    print(f"\n✓ Graph: {g['node_count']} nodes, {g['edge_count']} edges")

    for q in QUESTIONS:
        print(f"\n{'─'*60}")
        print(f"Q: {q}")
        r = ask_question(q)
        print(f"Confidence : {r['confidence']}")
        print(f"Answer     : {r['answer'][:500]}")
        srcs = [f"{s['filename']} p.{s['page']}" for s in r['sources']]
        print(f"Sources    : {srcs}")

    print("\n" + "="*60)
    print("  All tests done!")
    print("="*60 + "\n")

if __name__ == "__main__":
    main()
