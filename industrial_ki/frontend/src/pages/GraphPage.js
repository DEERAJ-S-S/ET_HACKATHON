import React, { useState, useEffect } from 'react';
import './GraphPage.css';

const NODE_COLORS = {
  pump:           '#00d4ff',
  valve:          '#7c3aed',
  heat_exchanger: '#f59e0b',
  instrument:     '#10b981',
  cooling_tower:  '#ef4444',
  unknown:        '#8b9cc8',
  equipment:      '#00d4ff',
};

export default function GraphPage() {
  const [graph, setGraph]     = useState({ nodes: [], edges: [] });
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('/graph')
      .then(r => r.json())
      .then(d => { setGraph(d); setLoading(false); })
      .catch(() => setLoading(false));
  }, []);

  if (loading) return (
    <div className="graph-page center">
      <div className="spinner"></div>
      <p style={{ color: 'var(--text2)', marginTop: 16 }}>Loading equipment graph...</p>
    </div>
  );

  return (
    <div className="graph-page">
      <div className="graph-header">
        <div>
          <h1 className="page-title">Equipment Map</h1>
          <p className="page-sub">{graph.node_count} equipment items · {graph.edge_count} relationships</p>
        </div>
      </div>

      <div className="graph-body">
        {/* Node list */}
        <div className="node-panel">
          <div className="panel-title">Equipment Nodes</div>
          {graph.nodes.map(node => (
            <div
              key={node.id}
              className={`node-card ${selected?.id === node.id ? 'selected' : ''}`}
              onClick={() => setSelected(selected?.id === node.id ? null : node)}
            >
              <div className="node-dot" style={{ background: NODE_COLORS[node.node_type] || NODE_COLORS.unknown }}></div>
              <div>
                <div className="node-tag">{node.id}</div>
                <div className="node-name">{node.name}</div>
              </div>
            </div>
          ))}
        </div>

        {/* Main viz area */}
        <div className="viz-area">
          {selected ? (
            <DetailView node={selected} edges={graph.edges} nodes={graph.nodes} />
          ) : (
            <GridView nodes={graph.nodes} edges={graph.edges} onSelect={setSelected} />
          )}
        </div>
      </div>
    </div>
  );
}

function GridView({ nodes, edges, onSelect }) {
  return (
    <div className="grid-view">
      <p className="grid-hint">Click any equipment to see its relationships</p>
      <div className="equipment-grid">
        {nodes.map(node => {
          const connections = edges.filter(e => e.source === node.id || e.target === node.id);
          return (
            <div key={node.id} className="equipment-card" onClick={() => onSelect(node)}>
              <div className="eq-header">
                <div className="eq-dot" style={{ background: NODE_COLORS[node.node_type] || NODE_COLORS.unknown }}></div>
                <span className="eq-type">{node.node_type.replace('_', ' ')}</span>
              </div>
              <div className="eq-tag">{node.id}</div>
              <div className="eq-name">{node.name}</div>
              <div className="eq-connections">{connections.length} connection{connections.length !== 1 ? 's' : ''}</div>
            </div>
          );
        })}
      </div>

      {/* Relationship table */}
      <div className="rel-table">
        <div className="panel-title" style={{ marginBottom: 12 }}>All Relationships</div>
        {edges.map((e, i) => (
          <div key={i} className="rel-row">
            <span className="rel-source">{e.source}</span>
            <span className="rel-arrow">──{e.relationship.replace(/_/g, ' ')}──▶</span>
            <span className="rel-target">{e.target}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function DetailView({ node, edges, nodes }) {
  const outgoing = edges.filter(e => e.source === node.id);
  const incoming = edges.filter(e => e.target === node.id);
  const color = NODE_COLORS[node.node_type] || NODE_COLORS.unknown;

  return (
    <div className="detail-view">
      <div className="detail-card">
        <div className="detail-header" style={{ borderColor: color }}>
          <div className="detail-dot" style={{ background: color }}></div>
          <div>
            <div className="detail-tag">{node.id}</div>
            <div className="detail-name">{node.name}</div>
            <div className="detail-type">{node.node_type.replace(/_/g, ' ')}</div>
          </div>
        </div>

        {outgoing.length > 0 && (
          <div className="rel-section">
            <div className="rel-section-title">⬆ Outputs to</div>
            {outgoing.map((e, i) => (
              <div key={i} className="rel-item out">
                <span className="ri-rel">{e.relationship.replace(/_/g, ' ')}</span>
                <span className="ri-target">{e.target}</span>
              </div>
            ))}
          </div>
        )}

        {incoming.length > 0 && (
          <div className="rel-section">
            <div className="rel-section-title">⬇ Receives from</div>
            {incoming.map((e, i) => (
              <div key={i} className="rel-item in">
                <span className="ri-rel">{e.relationship.replace(/_/g, ' ')}</span>
                <span className="ri-target">{e.source}</span>
              </div>
            ))}
          </div>
        )}

        {outgoing.length === 0 && incoming.length === 0 && (
          <p style={{ color: 'var(--text3)', fontSize: 13 }}>No relationships defined yet.</p>
        )}
      </div>
    </div>
  );
}
