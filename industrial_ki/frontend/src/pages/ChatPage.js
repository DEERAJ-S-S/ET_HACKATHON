import React, { useState, useRef, useEffect } from 'react';
import './ChatPage.css';

const SUGGESTED = [
  "What is the torque spec for pump P-201 impeller bolts?",
  "What failures has P-201 had in the last year?",
  "What are the OISD requirements for standby pump testing?",
  "Is valve V-302 in good condition?",
  "What is the maximum vibration limit for P-201?",
  "What maintenance is due weekly for P-201?",
];

function SourceChip({ source }) {
  return (
    <span className="source-chip">
      📄 {source.filename} · p.{source.page}
      <span className="relevance">{Math.round(source.relevance_score * 100)}%</span>
    </span>
  );
}

function Message({ msg }) {
  if (msg.role === 'user') {
    return (
      <div className="msg msg-user">
        <div className="msg-bubble user-bubble">{msg.content}</div>
      </div>
    );
  }

  if (msg.loading) {
    return (
      <div className="msg msg-ai">
        <div className="ai-avatar">KI</div>
        <div className="msg-bubble ai-bubble loading-bubble">
          <span className="dot"></span>
          <span className="dot"></span>
          <span className="dot"></span>
        </div>
      </div>
    );
  }

  return (
    <div className="msg msg-ai">
      <div className="ai-avatar">KI</div>
      <div className="msg-body">
        <div className={`msg-bubble ai-bubble ${msg.confidence === 'high' ? 'conf-high' : msg.confidence === 'medium' ? 'conf-med' : ''}`}>
          <div className="answer-text">{msg.content}</div>
          {msg.confidence && (
            <div className="conf-badge">
              Confidence: <strong>{msg.confidence}</strong>
            </div>
          )}
        </div>
        {msg.sources && msg.sources.length > 0 && (
          <div className="sources-row">
            <span className="sources-label">Sources:</span>
            {msg.sources.map((s, i) => <SourceChip key={i} source={s} />)}
          </div>
        )}
      </div>
    </div>
  );
}

export default function ChatPage() {
  const [messages, setMessages] = useState([
    {
      role: 'ai',
      content: 'Hello! I can answer questions about your industrial documents — maintenance manuals, inspection reports, and regulations. What would you like to know?',
      sources: [],
      confidence: null,
    }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const sendMessage = async (question) => {
    const q = question || input.trim();
    if (!q || loading) return;
    setInput('');
    setLoading(true);

    setMessages(prev => [
      ...prev,
      { role: 'user', content: q },
      { role: 'ai', loading: true }
    ]);

    try {
      const res = await fetch('/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: q })
      });
      const data = await res.json();

      setMessages(prev => [
        ...prev.slice(0, -1),
        {
          role: 'ai',
          content: data.answer,
          sources: data.sources || [],
          confidence: data.confidence,
        }
      ]);
    } catch (err) {
      setMessages(prev => [
        ...prev.slice(0, -1),
        {
          role: 'ai',
          content: '⚠️ Could not reach the API. Make sure the backend is running on port 8000.',
          sources: [],
          confidence: 'none',
        }
      ]);
    }
    setLoading(false);
  };

  const handleKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div className="chat-page">
      {/* Header */}
      <div className="chat-header">
        <div>
          <h1 className="page-title">Ask Your Documents</h1>
          <p className="page-sub">Query across all ingested maintenance manuals, inspection reports & regulations</p>
        </div>
      </div>

      {/* Messages */}
      <div className="messages-area">
        {messages.map((msg, i) => <Message key={i} msg={msg} />)}
        <div ref={bottomRef} />
      </div>

      {/* Suggested questions */}
      {messages.length <= 1 && (
        <div className="suggested">
          <p className="suggested-label">Try asking:</p>
          <div className="suggested-grid">
            {SUGGESTED.map((q, i) => (
              <button key={i} className="suggested-btn" onClick={() => sendMessage(q)}>
                {q}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Input */}
      <div className="input-area">
        <div className="input-row">
          <textarea
            className="chat-input"
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKey}
            placeholder="Ask about any equipment, procedure, regulation, or failure..."
            rows={2}
            disabled={loading}
          />
          <button
            className="send-btn"
            onClick={() => sendMessage()}
            disabled={loading || !input.trim()}
          >
            {loading ? '⏳' : '➤'}
          </button>
        </div>
        <p className="input-hint">Press Enter to send · Shift+Enter for new line</p>
      </div>
    </div>
  );
}
