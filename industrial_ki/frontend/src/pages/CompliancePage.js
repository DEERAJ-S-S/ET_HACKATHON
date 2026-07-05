import React, { useState } from 'react';
import './CompliancePage.css';

const STATUS_CONFIG = {
  'COMPLIANT':     { icon: '✅', color: '#10b981', bg: 'rgba(16,185,129,0.08)'  },
  'NON-COMPLIANT': { icon: '❌', color: '#ef4444', bg: 'rgba(239,68,68,0.08)'   },
  'PARTIAL':       { icon: '⚠️', color: '#f59e0b', bg: 'rgba(245,158,11,0.08)'  },
  'NEEDS-REVIEW':  { icon: '🔍', color: '#8b9cc8', bg: 'rgba(139,156,200,0.08)' },
};

const SEVERITY_COLOR = {
  'Critical': '#ef4444',
  'Major':    '#f59e0b',
  'Minor':    '#10b981',
};

function ScoreGauge({ score }) {
  const color = score >= 70 ? '#10b981' : score >= 50 ? '#f59e0b' : '#ef4444';
  return (
    <div className="gauge-wrap">
      <div className="gauge-circle" style={{ borderColor: color }}>
        <div className="gauge-score" style={{ color }}>{score}%</div>
        <div className="gauge-label">Compliance</div>
      </div>
    </div>
  );
}

function SummaryCard({ label, value, color }) {
  return (
    <div className="summary-card" style={{ borderColor: color }}>
      <div className="summary-value" style={{ color }}>{value}</div>
      <div className="summary-label">{label}</div>
    </div>
  );
}

function CheckRow({ check }) {
  const [open, setOpen] = useState(false);
  const cfg = STATUS_CONFIG[check.status] || STATUS_CONFIG['NEEDS-REVIEW'];

  return (
    <div className="check-row" style={{ background: cfg.bg, borderColor: cfg.color + '44' }}>
      <div className="check-header" onClick={() => setOpen(!open)}>
        <span className="check-icon">{cfg.icon}</span>
        <div className="check-main">
          <div className="check-id-row">
            <span className="check-id">{check.id}</span>
            <span className="check-sev" style={{ color: SEVERITY_COLOR[check.severity] }}>
              {check.severity}
            </span>
            <span className="check-cat">{check.category}</span>
          </div>
          <div className="check-rule">{check.rule}</div>
          <div className="check-finding">{check.finding}</div>
        </div>
        <div className="check-status" style={{ color: cfg.color }}>{check.status}</div>
        <span className="check-toggle">{open ? '▲' : '▼'}</span>
      </div>

      {open && (
        <div className="check-detail">
          <div className="detail-row">
            <span className="dl">Regulation:</span>
            <span className="dv">{check.regulation}</span>
          </div>
          {check.evidence && check.evidence.length > 0 && (
            <div className="evidence-list">
              <div className="dl">Evidence found:</div>
              {check.evidence.map((e, i) => (
                <div key={i} className="evidence-item">
                  <span className="ev-file">📄 {e.filename} p.{e.page}</span>
                  <span className="ev-rel">{Math.round(e.relevance * 100)}% match</span>
                  <div className="ev-text">"{e.text.slice(0, 180)}..."</div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default function CompliancePage() {
  const [report, setReport]   = useState(null);
  const [loading, setLoading] = useState(false);
  const [filter, setFilter]   = useState('ALL');

  const runScan = async () => {
    setLoading(true);
    setReport(null);
    try {
      const res = await fetch('/compliance');
      const data = await res.json();
      setReport(data);
    } catch {
      alert('Could not reach API. Make sure backend is running on port 8000.');
    }
    setLoading(false);
  };

  const filtered = report?.checks?.filter(c =>
    filter === 'ALL' ? true : c.status === filter
  ) || [];

  return (
    <div className="compliance-page">
      <div className="page-header">
        <div>
          <h1 className="page-title">Compliance Agent</h1>
          <p className="page-sub">Automated OISD-STD-116 gap detection against your documents</p>
        </div>
        <button className="scan-btn" onClick={runScan} disabled={loading}>
          {loading ? '⏳ Scanning...' : '▶ Run Compliance Scan'}
        </button>
      </div>

      <div className="compliance-body">
        {!report && !loading && (
          <div className="empty-state">
            <div className="empty-icon">📋</div>
            <div className="empty-title">Ready to scan</div>
            <div className="empty-sub">
              Click "Run Compliance Scan" to check your documents against OISD-STD-116 regulations.
              The agent will scan {10} compliance rules automatically.
            </div>
            <button className="scan-btn-big" onClick={runScan}>
              ▶ Run Compliance Scan
            </button>
          </div>
        )}

        {loading && (
          <div className="empty-state">
            <div className="spinner"></div>
            <div className="empty-title" style={{ marginTop: 16 }}>Scanning documents...</div>
            <div className="empty-sub">Checking 10 OISD-STD-116 rules against your ingested documents</div>
          </div>
        )}

        {report && (
          <>
            {/* Score row */}
            <div className="score-row">
              <ScoreGauge score={report.compliance_score} />
              <div className="summary-cards">
                <SummaryCard label="Compliant"     value={report.compliant}     color="#10b981" />
                <SummaryCard label="Non-Compliant" value={report.non_compliant} color="#ef4444" />
                <SummaryCard label="Partial"       value={report.partial}       color="#f59e0b" />
                <SummaryCard label="Needs Review"  value={report.needs_review}  color="#8b9cc8" />
              </div>
              <div className="scan-meta">
                <div className="meta-row"><span>Standard:</span> OISD-STD-116</div>
                <div className="meta-row"><span>Scanned:</span> {report.scan_date}</div>
                <div className="meta-row"><span>Total checks:</span> {report.total_checks}</div>
              </div>
            </div>

            {/* Filter tabs */}
            <div className="filter-tabs">
              {['ALL','COMPLIANT','NON-COMPLIANT','PARTIAL','NEEDS-REVIEW'].map(f => (
                <button
                  key={f}
                  className={`filter-tab ${filter === f ? 'active' : ''}`}
                  onClick={() => setFilter(f)}
                >
                  {STATUS_CONFIG[f]?.icon || '📋'} {f} {f !== 'ALL' && `(${report.checks.filter(c => c.status === f).length})`}
                </button>
              ))}
            </div>

            {/* Check list */}
            <div className="check-list">
              {filtered.map(c => <CheckRow key={c.id} check={c} />)}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
