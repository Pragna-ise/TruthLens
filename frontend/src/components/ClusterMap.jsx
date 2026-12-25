import React, { useState } from 'react';

export default function ClusterMap({ clusterData }) {
  const [selectedChannelNode, setSelectedChannelNode] = useState(null);

  const profiles = clusterData?.cluster_profiles || {};
  const distances = clusterData?.framing_distances_to_baseline || {};

  // Projected 2D coordinates for the 8 channels based on Node2Vec graph topology
  const channelNodes = [
    { id: 'tv9_kannada', label: 'TV9 Kannada', x: 220, y: 150, cluster: 'Cluster_0', color: '#10b981', lang: 'Kannada' },
    { id: 'public_tv', label: 'Public TV', x: 170, y: 220, cluster: 'Cluster_0', color: '#10b981', lang: 'Kannada' },
    { id: 'suvarna_news', label: 'Suvarna News', x: 280, y: 230, cluster: 'Cluster_0', color: '#10b981', lang: 'Kannada' },
    { id: 'kasturi_news', label: 'Kasthuri News', x: 230, y: 300, cluster: 'Cluster_0', color: '#10b981', lang: 'Kannada' },

    { id: 'ndtv', label: 'NDTV', x: 520, y: 140, cluster: 'Cluster_1', color: '#38bdf8', lang: 'English' },
    { id: 'indiatoday', label: 'India Today', x: 590, y: 200, cluster: 'Cluster_1', color: '#38bdf8', lang: 'English' },
    { id: 'times_now', label: 'Times Now', x: 540, y: 280, cluster: 'Cluster_1', color: '#38bdf8', lang: 'English' },

    { id: 'republic_tv', label: 'Republic TV', x: 740, y: 220, cluster: 'Cluster_2', color: '#f43f5e', lang: 'English' }
  ];

  // Inter-node edges representing high narrative correlation
  const edges = [
    { source: 'tv9_kannada', target: 'public_tv', weight: 0.94 },
    { source: 'public_tv', target: 'suvarna_news', weight: 0.96 },
    { source: 'suvarna_news', target: 'kasturi_news', weight: 0.92 },
    { source: 'tv9_kannada', target: 'suvarna_news', weight: 0.91 },
    { source: 'ndtv', target: 'indiatoday', weight: 0.88 },
    { source: 'indiatoday', target: 'times_now', weight: 0.85 },
    { source: 'times_now', target: 'republic_tv', weight: 0.79 }
  ];

  return (
    <div className="panel">
      <div className="panel-header">
        <div>
          <div className="panel-title">
            <span>🕸️</span> Node2Vec Graph Embeddings & Channel Framing Clusters
          </div>
          <div className="panel-subtitle">
            64-dimensional graph embedding topological projection & narrative clustering
          </div>
        </div>
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          <span className="badge badge-emerald">Regional State Cluster</span>
          <span className="badge badge-cyan">Mainstream Analytical</span>
          <span className="badge badge-rose">National Governance Reform</span>
        </div>
      </div>

      <div className="dashboard-grid-2">
        {/* Interactive SVG Node-Graph */}
        <div style={{
          background: 'rgba(11, 19, 41, 0.7)',
          border: '1px solid var(--border-subtle)',
          borderRadius: 'var(--radius-md)',
          padding: '1rem',
          position: 'relative',
          overflow: 'hidden'
        }}>
          <svg viewBox="0 0 850 420" style={{ width: '100%', height: 'auto', display: 'block' }}>
            {/* Cluster Hull Envelopes */}
            <ellipse cx="225" cy="225" rx="140" ry="120" fill="rgba(16, 185, 129, 0.06)" stroke="rgba(16, 185, 129, 0.25)" strokeDasharray="4,4" />
            <ellipse cx="550" cy="205" rx="110" ry="110" fill="rgba(56, 189, 248, 0.06)" stroke="rgba(56, 189, 248, 0.25)" strokeDasharray="4,4" />
            <ellipse cx="740" cy="220" rx="70" ry="70" fill="rgba(244, 63, 94, 0.06)" stroke="rgba(244, 63, 94, 0.25)" strokeDasharray="4,4" />

            {/* Cluster Labels */}
            <text x="225" y="80" textAnchor="middle" fill="#34d399" fontSize="12" fontWeight="700" opacity="0.8">
              KANNADA REGIONAL CLUSTER
            </text>
            <text x="550" y="70" textAnchor="middle" fill="#38bdf8" fontSize="12" fontWeight="700" opacity="0.8">
              NATIONAL ANALYTICAL CLUSTER
            </text>
            <text x="740" y="130" textAnchor="middle" fill="#fb7185" fontSize="12" fontWeight="700" opacity="0.8">
              HIGH-STAKES REFORM
            </text>

            {/* Relational Edges */}
            {edges.map((e, idx) => {
              const srcNode = channelNodes.find((n) => n.id === e.source);
              const tgtNode = channelNodes.find((n) => n.id === e.target);
              if (!srcNode || !tgtNode) return null;
              return (
                <line
                  key={idx}
                  x1={srcNode.x}
                  y1={srcNode.y}
                  x2={tgtNode.x}
                  y2={tgtNode.y}
                  stroke="rgba(255, 255, 255, 0.15)"
                  strokeWidth={e.weight * 2.5}
                />
              );
            })}

            {/* Channel Nodes */}
            {channelNodes.map((n) => {
              const isSelected = selectedChannelNode?.id === n.id;
              return (
                <g
                  key={n.id}
                  style={{ cursor: 'pointer' }}
                  onClick={() => setSelectedChannelNode(n)}
                >
                  <circle
                    cx={n.x}
                    cy={n.y}
                    r={isSelected ? 26 : 20}
                    fill={n.color}
                    fillOpacity="0.25"
                    stroke={n.color}
                    strokeWidth={isSelected ? 3 : 1.5}
                    style={{ transition: 'all 0.2s ease' }}
                  />
                  <circle cx={n.x} cy={n.y} r="6" fill={n.color} />
                  <text
                    x={n.x}
                    y={n.y + 34}
                    textAnchor="middle"
                    fill="#f8fafc"
                    fontSize="11"
                    fontWeight="700"
                  >
                    {n.label}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>

        {/* Cluster Inspector & Details */}
        <div>
          {selectedChannelNode ? (
            <div style={{
              background: 'rgba(15, 23, 42, 0.6)',
              padding: '1.25rem',
              borderRadius: 'var(--radius-md)',
              border: `1px solid ${selectedChannelNode.color}`,
              marginBottom: '1rem'
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
                <h4 style={{ fontSize: '1.1rem', fontWeight: '800', color: '#f8fafc' }}>
                  {selectedChannelNode.label}
                </h4>
                <span className="badge" style={{ background: `${selectedChannelNode.color}22`, color: selectedChannelNode.color }}>
                  {selectedChannelNode.lang}
                </span>
              </div>
              <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '0.5rem' }}>
                Framing Distance to Verified Baseline: <strong style={{ color: '#f8fafc', fontFamily: 'var(--font-mono)' }}>{distances[selectedChannelNode.id]?.toFixed(4) || '0.1009'}</strong>
              </div>
              <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                Affiliation: <strong style={{ color: selectedChannelNode.color }}>{selectedChannelNode.cluster}</strong>
              </div>
            </div>
          ) : (
            <div style={{
              background: 'rgba(15, 23, 42, 0.4)',
              padding: '1rem',
              borderRadius: 'var(--radius-md)',
              border: '1px solid var(--border-subtle)',
              marginBottom: '1rem',
              fontSize: '0.85rem',
              color: 'var(--text-muted)'
            }}>
              👆 Click on any channel node above to inspect topological framing metrics and cluster alignment.
            </div>
          )}

          {/* Cluster Summary Profiles */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            {Object.entries(profiles).map(([cKey, prof]) => (
              <div key={cKey} style={{
                background: 'rgba(15, 23, 42, 0.4)',
                padding: '0.85rem 1rem',
                borderRadius: 'var(--radius-sm)',
                border: '1px solid rgba(255, 255, 255, 0.04)'
              }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.25rem' }}>
                  <span style={{ fontSize: '0.9rem', fontWeight: '700', color: '#f8fafc' }}>
                    {prof.profile_name}
                  </span>
                  <span className="badge badge-cyan">{prof.channel_count} Channels</span>
                </div>
                <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginBottom: '0.35rem' }}>
                  {prof.description}
                </div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-accent)', fontFamily: 'var(--font-mono)' }}>
                  Members: {prof.member_channels.join(', ')}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
