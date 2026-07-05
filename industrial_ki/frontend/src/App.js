import React, { useState } from 'react';
import ChatPage from './pages/ChatPage';
import GraphPage from './pages/GraphPage';
import UploadPage from './pages/UploadPage';
import CompliancePage from './pages/CompliancePage';
import './App.css';

const NAV = [
  { id: 'chat',       label: 'Ask Documents',   icon: '💬' },
  { id: 'compliance', label: 'Compliance Scan',  icon: '📋' },
  { id: 'upload',     label: 'Upload Files',     icon: '📄' },
  { id: 'graph',      label: 'Equipment Map',    icon: '🔗' },
];

export default function App() {
  const [page, setPage] = useState('chat');

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="sidebar-logo">
          <div className="logo-icon">⚙️</div>
          <div>
            <div className="logo-title">IndustrialKI</div>
            <div className="logo-sub">PS8 · Asset Intelligence</div>
          </div>
        </div>

        <nav className="sidebar-nav">
          {NAV.map(n => (
            <button
              key={n.id}
              className={`nav-btn ${page === n.id ? 'active' : ''}`}
              onClick={() => setPage(n.id)}
            >
              <span className="nav-icon">{n.icon}</span>
              <span>{n.label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="status-dot"></div>
          <span>API Connected</span>
        </div>
      </aside>

      <main className="main">
        {page === 'chat'       && <ChatPage />}
        {page === 'compliance' && <CompliancePage />}
        {page === 'upload'     && <UploadPage />}
        {page === 'graph'      && <GraphPage />}
      </main>
    </div>
  );
}
