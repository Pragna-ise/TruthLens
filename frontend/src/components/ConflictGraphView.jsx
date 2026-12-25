import React from 'react';
import { GitFork } from 'lucide-react';

const NODE_COLORS = {
  claim: { fill: 'rgba(59, 130, 246, 0.18)', stroke: '#60a5fa', text: '#dbeafe' },
  evidence: { fill: '#111b31', stroke: '#64748b', text: '#f1f5f9' },
  source: { fill: 'rgba(139, 92, 246, 0.14)', stroke: '#a78bfa', text: '#ede9fe' },
};

const EDGE_COLORS = {
  SUPPORTS: '#34d399',
  CONTRADICTS: '#f87171',
  ADDS_CONTEXT: '#60a5fa',
  OUTDATED_FOR: '#38bdf8',
  CITES_SAME_ORIGIN: '#fbbf24',
  PUBLISHED_BY: '#475569',
};

export default function ConflictGraphView({ graph }) {
  if (!graph || !graph.has_meaningful_graph) return null;

  const claims = graph.nodes.filter((n) => n.node_type === 'claim').slice(0, 4);
  const evidences = graph.nodes.filter((n) => n.node_type === 'evidence').slice(0, 6);
  const sources = graph.nodes.filter((n) => n.node_type === 'source').slice(0, 6);

  const width = 820;
  const rowCount = Math.max(claims.length, evidences.length, sources.length, 1);
  const height = Math.max(220, rowCount * 72 + 50);

  const positions = {};
  const placeCol = (list, x) => {
    const gap = height / (list.length + 1);
    list.forEach((node, idx) => {
      positions[node.id] = { x, y: Math.round(gap * (idx + 1)) };
    });
  };
  placeCol(claims, 130);
  placeCol(evidences, 410);
  placeCol(sources, 690);

  const visibleIds = new Set(Object.keys(positions));
  const visibleEdges = (graph.edges || []).filter((e) => visibleIds.has(e.source) && visibleIds.has(e.target));
  const summary = graph.summary || {};

  return (
    <section className="tl-card" aria-label="Evidence Conflict Graph">
      <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '0.75rem' }}>
        <div className="tl-row" style={{ gap: '0.5rem' }}>
          <GitFork size={18} color="#60a5fa" aria-hidden="true" />
          <h3 className="tl-h3" style={{ margin: 0 }}>Evidence Conflict &amp; Lineage Graph</h3>
        </div>
        <div className="tl-row" style={{ gap: '0.4rem' }}>
          <span className="tl-chip" style={{ color: '#6ee7b7' }}>Supporting: {summary.supporting_links || 0}</span>
          <span className="tl-chip" style={{ color: '#fca5a5' }}>Contradicting: {summary.contradicting_links || 0}</span>
          <span className="tl-chip" style={{ color: '#93c5fd' }}>Context: {summary.context_links || 0}</span>
          {summary.shared_origin_links > 0 && (
            <span className="tl-chip" style={{ color: '#fcd34d' }}>Shared Origin: {summary.shared_origin_links}</span>
          )}
        </div>
      </div>

      <div style={{ overflowX: 'auto', border: '1px solid var(--border-subtle)', borderRadius: '10px', background: '#070c17' }}>
        <svg viewBox={`0 0 ${width} ${height}`} style={{ width: '100%', minWidth: '640px', height: 'auto', display: 'block' }}>
          <text x="130" y="22" textAnchor="middle" fill="#64748b" fontSize="11" fontWeight="700">CLAIMS</text>
          <text x="410" y="22" textAnchor="middle" fill="#64748b" fontSize="11" fontWeight="700">EVIDENCE PASSAGES</text>
          <text x="690" y="22" textAnchor="middle" fill="#64748b" fontSize="11" fontWeight="700">PUBLISHERS</text>

          {visibleEdges.map((edge, idx) => {
            const p1 = positions[edge.source];
            const p2 = positions[edge.target];
            const color = EDGE_COLORS[edge.relation] || '#64748b';
            const midX = (p1.x + p2.x) / 2;
            const midY = (p1.y + p2.y) / 2 - 6;
            return (
              <g key={`${edge.source}-${edge.target}-${idx}`}>
                <line
                  x1={p1.x} y1={p1.y} x2={p2.x} y2={p2.y}
                  stroke={color}
                  strokeWidth={edge.relation === 'PUBLISHED_BY' ? 1.3 : 2.1}
                  strokeDasharray={edge.relation === 'CITES_SAME_ORIGIN' ? '5 4' : undefined}
                />
                {edge.relation !== 'PUBLISHED_BY' && (
                  <text x={midX} y={midY} textAnchor="middle" fill={color} fontSize="10" fontWeight="700">
                    {edge.label}
                  </text>
                )}
              </g>
            );
          })}

          {[...claims, ...evidences, ...sources].map((node) => {
            const pos = positions[node.id];
            const pal = NODE_COLORS[node.node_type] || NODE_COLORS.evidence;
            const label = (node.label || '').length > 27 ? `${node.label.slice(0, 25)}…` : node.label;
            return (
              <g key={node.id} transform={`translate(${pos.x - 105}, ${pos.y - 20})`}>
                <rect width="210" height="40" rx="8" fill={pal.fill} stroke={pal.stroke} strokeWidth="1.4" />
                <text x="105" y="24" textAnchor="middle" fill={pal.text} fontSize="11.2" fontWeight="600">
                  {label}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </section>
  );
}
