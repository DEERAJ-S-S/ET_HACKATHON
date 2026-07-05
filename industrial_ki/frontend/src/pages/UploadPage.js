import React, { useState, useRef } from 'react';
import './UploadPage.css';

export default function UploadPage() {
  const [files, setFiles]     = useState([]);
  const [dragging, setDragging] = useState(false);
  const [results, setResults]  = useState([]);
  const inputRef = useRef(null);

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    const dropped = Array.from(e.dataTransfer.files);
    setFiles(prev => [...prev, ...dropped]);
  };

  const handleSelect = (e) => {
    setFiles(prev => [...prev, ...Array.from(e.target.files)]);
  };

  const removeFile = (i) => setFiles(prev => prev.filter((_, idx) => idx !== i));

  const uploadAll = async () => {
    const newResults = [];
    for (const file of files) {
      const fd = new FormData();
      fd.append('file', file);
      try {
        const res = await fetch('/ingest', { method: 'POST', body: fd });
        const data = await res.json();
        newResults.push({ name: file.name, status: 'success', ...data });
      } catch {
        newResults.push({ name: file.name, status: 'error' });
      }
    }
    setResults(newResults);
    setFiles([]);
  };

  return (
    <div className="upload-page">
      <div className="upload-header">
        <h1 className="page-title">Upload Documents</h1>
        <p className="page-sub">Add PDFs, DOCX, or TXT files — they'll be indexed and immediately queryable</p>
      </div>

      <div className="upload-body">
        {/* Drop zone */}
        <div
          className={`drop-zone ${dragging ? 'dragging' : ''}`}
          onDragOver={e => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleDrop}
          onClick={() => inputRef.current.click()}
        >
          <div className="drop-icon">📁</div>
          <p className="drop-text">Drag & drop files here or <span className="drop-link">browse</span></p>
          <p className="drop-sub">Supports PDF · DOCX · TXT</p>
          <input
            ref={inputRef}
            type="file"
            multiple
            accept=".pdf,.docx,.txt"
            style={{ display: 'none' }}
            onChange={handleSelect}
          />
        </div>

        {/* File list */}
        {files.length > 0 && (
          <div className="file-list">
            <div className="file-list-header">
              <span>{files.length} file{files.length > 1 ? 's' : ''} ready</span>
              <button className="upload-btn" onClick={uploadAll}>
                ⬆ Ingest All
              </button>
            </div>
            {files.map((f, i) => (
              <div key={i} className="file-row">
                <span className="file-icon">
                  {f.name.endsWith('.pdf') ? '📕' : f.name.endsWith('.docx') ? '📘' : '📄'}
                </span>
                <span className="file-name">{f.name}</span>
                <span className="file-size">{(f.size / 1024).toFixed(1)} KB</span>
                <button className="remove-btn" onClick={() => removeFile(i)}>✕</button>
              </div>
            ))}
          </div>
        )}

        {/* Results */}
        {results.length > 0 && (
          <div className="results-list">
            <h3 className="results-title">Ingestion Results</h3>
            {results.map((r, i) => (
              <div key={i} className={`result-row ${r.status}`}>
                <span>{r.status === 'success' ? '✅' : '❌'}</span>
                <span className="result-name">{r.name}</span>
                {r.status === 'success' && (
                  <span className="result-meta">
                    {r.chunks_indexed} chunks · {r.doc_type}
                    {r.equipment_tags_found?.length > 0 &&
                      ` · Tags: ${r.equipment_tags_found.join(', ')}`}
                  </span>
                )}
                {r.status === 'error' && <span className="result-meta">Upload failed</span>}
              </div>
            ))}
            <p className="results-hint">
              ✅ Documents are indexed. Switch to "Ask Documents" to query them.
            </p>
          </div>
        )}

        {/* Supported formats */}
        <div className="format-cards">
          {[
            { icon: '📕', type: 'PDF', desc: 'Maintenance manuals, reports, datasheets' },
            { icon: '📘', type: 'DOCX', desc: 'Word documents, procedures, SOPs' },
            { icon: '📄', type: 'TXT',  desc: 'Plain text logs, shift reports, notes' },
          ].map(f => (
            <div key={f.type} className="format-card">
              <span className="format-icon">{f.icon}</span>
              <span className="format-type">{f.type}</span>
              <span className="format-desc">{f.desc}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
