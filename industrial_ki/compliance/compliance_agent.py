"""
Compliance Agent - Day 3
Reads regulations from ChromaDB and compares against procedures/inspection records.
Flags gaps, generates a compliance report.
"""

import os
import json
from pathlib import Path
from datetime import datetime

# Add backend to path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / ".env")

from ingestion import _get_collection, _get_embedder


# ── Compliance rules extracted from OISD ─────────────────────────────────────
COMPLIANCE_CHECKS = [
    {
        "id": "C-001",
        "rule": "Standby pump shall be exercised monthly for minimum 2 hours",
        "category": "Rotating Equipment",
        "severity": "Major",
        "regulation": "OISD-STD-116 Section 4.2(b)",
        "search_query": "standby pump exercise monthly run hours P-202",
    },
    {
        "id": "C-002",
        "rule": "Vibration monitoring alarm at 7.1 mm/s and trip at 12.5 mm/s",
        "category": "Condition Monitoring",
        "severity": "Critical",
        "regulation": "OISD-STD-116 Section 4.1(b)",
        "search_query": "vibration alarm trip limit mm/s P-201 monitoring",
    },
    {
        "id": "C-003",
        "rule": "Pump isolation valves must be operable by single operator (max 35 Nm)",
        "category": "Valve Maintenance",
        "severity": "Critical",
        "regulation": "OISD-STD-116 Section 4.2(c)",
        "search_query": "isolation valve V-302 torque single operator operable",
    },
    {
        "id": "C-004",
        "rule": "Monthly formal inspection by qualified mechanical inspector with written report",
        "category": "Inspection",
        "severity": "Major",
        "regulation": "OISD-STD-116 Section 5.1(b)",
        "search_query": "monthly inspection mechanical inspector formal report",
    },
    {
        "id": "C-005",
        "rule": "Cooling water quality monitored monthly: pH 7.0-8.5, silica max 150 ppm",
        "category": "Water Quality",
        "severity": "Major",
        "regulation": "OISD-STD-116 Section 4.2(d)",
        "search_query": "cooling water quality pH silica ppm monthly monitoring",
    },
    {
        "id": "C-006",
        "rule": "Bearing temperature alarm at 80 deg C, trip at 95 deg C",
        "category": "Condition Monitoring",
        "severity": "Critical",
        "regulation": "OISD-STD-116 Section 4.1(c)",
        "search_query": "bearing temperature alarm trip limit deg C",
    },
    {
        "id": "C-007",
        "rule": "PTW required for any work on rotating equipment requiring isolation",
        "category": "Permit To Work",
        "severity": "Critical",
        "regulation": "OISD-STD-116 Section 6.1(a)",
        "search_query": "permit to work PTW isolation rotating equipment LOTO",
    },
    {
        "id": "C-008",
        "rule": "Overdue corrective actions escalated to Plant Manager after 50% of allowable time",
        "category": "Corrective Actions",
        "severity": "Major",
        "regulation": "OISD-STD-116 Section 5.3",
        "search_query": "corrective action overdue escalation plant manager tracking",
    },
    {
        "id": "C-009",
        "rule": "Vibration analysis weekly if vibration shows increasing trend",
        "category": "Condition Monitoring",
        "severity": "Major",
        "regulation": "OISD-STD-116 Section 5.1(d)",
        "search_query": "vibration analysis weekly increasing trend P-201",
    },
    {
        "id": "C-010",
        "rule": "Hot work permits maximum 8 hours validity, one shift only",
        "category": "Permit To Work",
        "severity": "Major",
        "regulation": "OISD-STD-116 Section 6.3",
        "search_query": "hot work permit validity hours shift",
    },
]


# ── Search documents for evidence ────────────────────────────────────────────
def _search_evidence(query, top_k=3):
    """Search the vector store for evidence related to a compliance check."""
    collection = _get_collection()
    if collection.count() == 0:
        return []

    embedder = _get_embedder()
    q_vec = embedder([query])[0]

    results = collection.query(
        query_embeddings=[q_vec],
        n_results=min(top_k, collection.count()),
        include=["documents", "metadatas", "distances"]
    )

    evidence = []
    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0]
    ):
        evidence.append({
            "text": doc[:300],
            "filename": meta.get("filename", "?"),
            "page": meta.get("page", "?"),
            "doc_type": meta.get("doc_type", "?"),
            "relevance": round(1 - dist, 3)
        })
    return evidence


# ── Determine compliance status ───────────────────────────────────────────────
def _assess_status(check, evidence):
    """
    Rule-based compliance assessment using evidence from documents.
    Returns: COMPLIANT, NON-COMPLIANT, PARTIAL, or NEEDS-REVIEW
    """
    if not evidence:
        return "NON-COMPLIANT", "No evidence found in documents."

    best = evidence[0]
    text = best["text"].lower()
    relevance = best["relevance"]

    # Low relevance = probably not covered
    if relevance < 0.35:
        return "NEEDS-REVIEW", f"Low confidence evidence found in {best['filename']} p.{best['page']}"

    # Check-specific logic
    cid = check["id"]

    if cid == "C-001":  # Standby pump monthly exercise
        if "28-feb-2024" in text or "exercise run" in text or "2 hours" in text:
            return "COMPLIANT", f"Evidence found: {best['filename']} p.{best['page']}"
        return "PARTIAL", "Standby pump exercise mentioned but frequency unclear"

    if cid == "C-002":  # Vibration limits
        if "7.1" in text or "12.5" in text:
            return "COMPLIANT", f"Vibration limits documented in {best['filename']} p.{best['page']}"
        return "PARTIAL", "Vibration monitoring mentioned but specific limits not confirmed"

    if cid == "C-003":  # V-302 valve operability
        if "stiff" in text or "two-person" in text or "35 nm" in text or "mandatory" in text:
            return "NON-COMPLIANT", f"V-302 requires two-person operation — violates OISD 35 Nm limit. See {best['filename']} p.{best['page']}"
        return "NEEDS-REVIEW", f"Check {best['filename']} p.{best['page']} manually"

    if cid == "C-004":  # Monthly inspection
        if "march 2024" in text or "ir-2024" in text or "inspector" in text:
            return "COMPLIANT", f"Inspection report found: {best['filename']} p.{best['page']}"
        return "NEEDS-REVIEW", "Inspection records found but monthly frequency not confirmed"

    if cid == "C-005":  # Water quality
        if "silica" in text or "ph" in text or "150 ppm" in text:
            if "elevated" in text or "above" in text:
                return "NON-COMPLIANT", f"Silica content elevated above 150 ppm limit. See {best['filename']} p.{best['page']}"
            return "PARTIAL", f"Water quality mentioned in {best['filename']} p.{best['page']} — confirm monthly monitoring"
        return "NEEDS-REVIEW", "No water quality monitoring records found"

    if cid == "C-006":  # Bearing temperature limits
        if "80" in text or "95" in text or "alarm" in text:
            return "COMPLIANT", f"Bearing temperature limits found in {best['filename']} p.{best['page']}"
        return "PARTIAL", "Bearing temperature monitoring mentioned but alarm/trip values unclear"

    if cid == "C-007":  # PTW
        if "permit" in text or "ptw" in text or "loto" in text or "lockout" in text:
            return "COMPLIANT", f"PTW/LOTO procedures referenced in {best['filename']} p.{best['page']}"
        return "NEEDS-REVIEW", "No PTW records found in ingested documents"

    if cid == "C-008":  # Corrective actions
        if "corrective action" in text or "overdue" in text:
            return "PARTIAL", f"Corrective actions tracked but escalation procedure not confirmed. See {best['filename']}"
        return "NEEDS-REVIEW", "No corrective action tracking records found"

    if cid == "C-009":  # Weekly vibration if increasing
        if "increasing trend" in text or "weekly" in text:
            if "3.4 mm/s" in text or "increasing" in text:
                return "NON-COMPLIANT", f"Vibration increasing trend detected in {best['filename']} p.{best['page']} — weekly analysis required but not confirmed"
        return "NEEDS-REVIEW", "Vibration trend data found but weekly schedule not confirmed"

    if cid == "C-010":  # Hot work permit validity
        if "8 hour" in text or "8-hour" in text or "one shift" in text:
            return "COMPLIANT", f"Hot work permit validity documented in {best['filename']} p.{best['page']}"
        return "NEEDS-REVIEW", "No hot work permit records found"

    # Default
    if relevance > 0.6:
        return "COMPLIANT", f"Evidence found in {best['filename']} p.{best['page']}"
    return "NEEDS-REVIEW", f"Partial evidence in {best['filename']} p.{best['page']}"


# ── Main compliance scan ───────────────────────────────────────────────────────
def run_compliance_scan():
    """
    Run all compliance checks and return a full report.
    """
    print("\n" + "="*60)
    print("  COMPLIANCE AGENT — OISD-STD-116 SCAN")
    print("="*60)

    results = []

    for check in COMPLIANCE_CHECKS:
        print(f"\n[CHECK] {check['id']}: {check['rule'][:50]}...")
        evidence = _search_evidence(check["search_query"])
        status, finding = _assess_status(check, evidence)

        result = {
            "id": check["id"],
            "rule": check["rule"],
            "category": check["category"],
            "severity": check["severity"],
            "regulation": check["regulation"],
            "status": status,
            "finding": finding,
            "evidence": evidence[:2],
        }
        results.append(result)

        icon = {"COMPLIANT": "✅", "NON-COMPLIANT": "❌", "PARTIAL": "⚠️", "NEEDS-REVIEW": "🔍"}
        print(f"  {icon.get(status,'?')} {status}: {finding[:80]}")

    # Summary
    total = len(results)
    compliant     = sum(1 for r in results if r["status"] == "COMPLIANT")
    non_compliant = sum(1 for r in results if r["status"] == "NON-COMPLIANT")
    partial       = sum(1 for r in results if r["status"] == "PARTIAL")
    needs_review  = sum(1 for r in results if r["status"] == "NEEDS-REVIEW")

    score = round((compliant / total) * 100)

    summary = {
        "scan_date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "standard": "OISD-STD-116",
        "total_checks": total,
        "compliant": compliant,
        "non_compliant": non_compliant,
        "partial": partial,
        "needs_review": needs_review,
        "compliance_score": score,
        "checks": results
    }

    print(f"\n{'='*60}")
    print(f"  SCAN COMPLETE")
    print(f"  Score        : {score}%")
    print(f"  Compliant    : {compliant}/{total}")
    print(f"  Non-Compliant: {non_compliant}")
    print(f"  Partial      : {partial}")
    print(f"  Needs Review : {needs_review}")
    print(f"{'='*60}\n")

    return summary


if __name__ == "__main__":
    report = run_compliance_scan()
    # Save report
    out = Path(__file__).parent / "compliance_report.json"
    out.write_text(json.dumps(report, indent=2))
    print(f"Report saved to: {out}")
