import React from 'react';
import { useNavigate } from 'react-router-dom';

const CLUSTERS_DATA = [
  {
    id: "cluster_1",
    name: "Cluster 1: Public Institutional Compliance",
    desc: "Adheres closely to statutory bulletins, court cause lists, and neutral administrative framing.",
    color: "#4ADE80",
    channels: [
      { id: "ndtv", name: "NDTV 24x7", lang: "EN", x: 180, y: 160 },
      { id: "public_tv", name: "Public TV", lang: "KN", x: 260, y: 280 }
    ],
    lines: [
      { x1: 180, y1: 160, x2: 260, y2: 280 }
    ]
  },
  {
    id: "cluster_2",
    name: "Cluster 2: Mainstream Commercial & Regional",
    desc: "Balanced daytime reporting with moderate prime-time sensationalism and strong agricultural focus.",
    color: "#60A5FA",
    channels: [
      { id: "indiatoday", name: "India Today", lang: "EN", x: 440, y: 140 },
      { id: "suvarna_news", name: "Suvarna News", lang: "KN", x: 520, y: 260 }
    ],
    lines: [
      { x1: 440, y1: 140, x2: 520, y2: 260 }
    ]
  },
  {
    id: "cluster_3",
    name: "Cluster 3: Confrontational Prime-Time",
    desc: "High-conflict debate networks exhibiting early speculative first-mover claims and elevated divergence.",
    color: "#E8A33D",
    channels: [
      { id: "times_now", name: "Times Now", lang: "EN", x: 700, y: 160 },
      { id: "tv9_kannada", name: "TV9 Kannada", lang: "KN", x: 780, y: 280 }
    ],
    lines: [
      { x1: 700, y1: 160, x2: 780, y2: 280 }
    ]
  }
];

export default function ClustersPage() {
  const navigate = useNavigate();

  return (
    <div className="page-container">
      <div className="page-header-block">
        <h1 className="page-title">Relational Channel Clusters (Node2Vec Graph)</h1>
        <p className="page-subtitle">
          Unsupervised editorial groupings learned via Node2Vec random walks across broadcast co-coverage and framing topology. Click any node to open that channel's audit profile.
        </p>
      </div>

      {/* SVG Cluster Graph Area */}
      <div className="panel-box" style={{ padding: '2rem', position: 'relative', overflowX: 'auto' }}>
        <svg viewBox="0 0 960 400" style={{ width: '100%', height: 'auto', minHeight: '340px' }}>
          {/* Cluster Boundary Backgrounds */}
          <rect x="100" y="70" width="240" height="280" rx="4" fill="#151922" stroke="#262B36" strokeDasharray="4 4" />
          <text x="120" y="105" fill="#4ADE80" fontSize="12" fontFamily="var(--font-serif)" fontWeight="bold">CLUSTER 1</text>
          <text x="120" y="125" fill="#94A3B8" fontSize="10">Institutional Compliance</text>

          <rect x="360" y="70" width="240" height="280" rx="4" fill="#151922" stroke="#262B36" strokeDasharray="4 4" />
          <text x="380" y="105" fill="#60A5FA" fontSize="12" fontFamily="var(--font-serif)" fontWeight="bold">CLUSTER 2</text>
          <text x="380" y="125" fill="#94A3B8" fontSize="10">Mainstream Commercial</text>

          <rect x="620" y="70" width="240" height="280" rx="4" fill="#151922" stroke="#262B36" strokeDasharray="4 4" />
          <text x="640" y="105" fill="#E8A33D" fontSize="12" fontFamily="var(--font-serif)" fontWeight="bold">CLUSTER 3</text>
          <text x="640" y="125" fill="#94A3B8" fontSize="10">Confrontational Prime-Time</text>

          {/* Connection Lines within Clusters */}
          {CLUSTERS_DATA.flatMap(c => c.lines).map((l, idx) => (
            <line
              key={idx}
              x1={l.x1}
              y1={l.y1}
              x2={l.x2}
              y2={l.y2}
              stroke="#262B36"
              strokeWidth="3"
            />
          ))}

          {/* Interactive Channel Nodes */}
          {CLUSTERS_DATA.flatMap(c => c.channels.map(ch => ({ ...ch, color: c.color }))).map(ch => (
            <g
              key={ch.id}
              onClick={() => navigate(`/channel/${ch.id}`)}
              style={{ cursor: 'pointer' }}
            >
              <circle
                cx={ch.x}
                cy={ch.y}
                r="30"
                fill="#1B212D"
                stroke={ch.color}
                strokeWidth="2"
              />
              <text
                x={ch.x}
                y={ch.y - 4}
                textAnchor="middle"
                fill="#E2E8F0"
                fontSize="10"
                fontFamily="var(--font-sans)"
                fontWeight="bold"
              >
                {ch.name.split(' ')[0]}
              </text>
              <text
                x={ch.x}
                y={ch.y + 10}
                textAnchor="middle"
                fill="#94A3B8"
                fontSize="9"
                fontFamily="var(--font-mono)"
              >
                ({ch.lang})
              </text>
            </g>
          ))}
        </svg>
      </div>

      {/* Cluster Descriptions Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1rem', marginTop: '1.5rem' }}>
        {CLUSTERS_DATA.map(c => (
          <div key={c.id} className="panel-box" style={{ padding: '1.25rem', borderTop: `3px solid ${c.color}` }}>
            <h3 style={{ fontFamily: 'var(--font-serif)', fontSize: '1.05rem', color: 'var(--text-primary)', marginBottom: '0.4rem' }}>
              {c.name}
            </h3>
            <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
              {c.desc}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}
