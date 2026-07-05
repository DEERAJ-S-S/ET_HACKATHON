"""
ADD THESE ROUTES TO YOUR EXISTING backend/main.py
Copy and paste these routes at the bottom of main.py
(before the last line if any)
"""

# ── Add this import at the top of main.py ─────────────────────────────────────
# import sys
# sys.path.insert(0, str(Path(__file__).parent.parent / "compliance"))
# from compliance_agent import run_compliance_scan

# ── Add these routes at the bottom of main.py ─────────────────────────────────

"""
@app.get("/compliance")
def compliance_scan():
    \"\"\"
    Run full OISD-STD-116 compliance scan against ingested documents.
    Returns compliance score and list of gaps found.
    \"\"\"
    report = run_compliance_scan()
    return report


@app.get("/compliance/critical")
def compliance_critical():
    \"\"\"Return only Critical and Non-Compliant items for quick view.\"\"\"
    report = run_compliance_scan()
    critical = [
        c for c in report["checks"]
        if c["severity"] == "Critical" or c["status"] == "NON-COMPLIANT"
    ]
    return {
        "compliance_score": report["compliance_score"],
        "critical_items": critical,
        "count": len(critical)
    }
"""
