"""
Knowledge Graph - Equipment nodes and relationships
Stored in NetworkX, persisted to graph_data.json
"""

import json
import networkx as nx
from pathlib import Path

GRAPH_FILE = Path(__file__).parent.parent / "graph_data.json"
_G = nx.DiGraph()


def _load():
    global _G
    if GRAPH_FILE.exists():
        try:
            _G = nx.node_link_graph(json.loads(GRAPH_FILE.read_text()))
        except Exception:
            _G = nx.DiGraph()
    else:
        _G = nx.DiGraph()


def _save():
    GRAPH_FILE.write_text(json.dumps(nx.node_link_data(_G), indent=2))


def add_equipment_node(tag, name, node_type, metadata={}):
    _G.add_node(tag, name=name, node_type=node_type, **metadata)
    _save()


def add_equipment_edge(source_tag, target_tag, relationship):
    for t in [source_tag, target_tag]:
        if t not in _G:
            _G.add_node(t, name=t, node_type="unknown")
    _G.add_edge(source_tag, target_tag, relationship=relationship)
    _save()


def get_graph_data():
    nodes = [
        {"id": n, "name": d.get("name", n), "node_type": d.get("node_type", "unknown")}
        for n, d in _G.nodes(data=True)
    ]
    edges = [
        {"source": s, "target": t, "relationship": d.get("relationship", "related_to")}
        for s, t, d in _G.edges(data=True)
    ]
    return {
        "nodes": nodes,
        "edges": edges,
        "node_count": len(nodes),
        "edge_count": len(edges)
    }


def _seed():
    nodes = [
        ("P-201",  "Cooling Water Pump",           "pump"),
        ("P-202",  "Cooling Water Pump (Standby)",  "pump"),
        ("HE-101", "Shell & Tube Heat Exchanger",   "heat_exchanger"),
        ("V-301",  "Cooling Water Header Valve",    "valve"),
        ("V-302",  "Pump Suction Isolation Valve",  "valve"),
        ("TI-101", "Temperature Indicator",         "instrument"),
        ("FI-101", "Flow Indicator",                "instrument"),
        ("C-101",  "Cooling Tower",                 "cooling_tower"),
    ]
    edges = [
        ("P-201",  "HE-101", "feeds_into"),
        ("P-202",  "HE-101", "feeds_into"),
        ("V-301",  "P-201",  "controls_flow_to"),
        ("V-302",  "P-201",  "isolates"),
        ("HE-101", "C-101",  "returns_to"),
        ("TI-101", "HE-101", "monitors"),
        ("FI-101", "P-201",  "monitors"),
        ("P-201",  "P-202",  "standby_for"),
    ]
    for tag, name, ntype in nodes:
        if tag not in _G:
            add_equipment_node(tag, name, ntype)
    for s, t, r in edges:
        if not _G.has_edge(s, t):
            add_equipment_edge(s, t, r)
    print(f"[GRAPH] Seeded {len(nodes)} nodes, {len(edges)} edges ✓")


_load()
if len(_G.nodes) == 0:
    _seed()
