import React from 'react';

export default function BiasLeaderboard({ biasData }) {
  const rankings = biasData?.overall_channel_rankings || [];

  return (
    <div className="panel">
      <div className="panel-header">
        <div>
          <div className="panel-title">
            <span>🏆</span> Empirical Bias Index Leaderboard
          </div>
          <div className="panel-subtitle">
            Ranked by factual adherence and framing divergence from verified baseline
          </div>
        </div>
        <div>
          <span className="badge badge-cyan" style={{ fontFamily: 'var(--font-mono)' }}>
            Bias = 0.7 × (Contradicted/Total) + 0.3 × (Framing Distance)
          </span>
        </div>
      </div>

      {/* Ranked Horizontal Bar Chart */}
      <div style={{ marginBottom: '2rem', display: 'flex', flexDirection: 'column', gap: '0.85rem' }}>
        {rankings.map((r, idx) => {
          const score = r.bias_index;
          const pct = Math.min(100, Math.max(5, score * 300));
          const isTopTier = score < 0.15;
          const isMidTier = score >= 0.15 && score < 0.25;
          const barColor = isTopTier ? '#10b981' : isMidTier ? '#f59e0b' : '#f43f5e';
          const badgeClass = isTopTier ? 'badge-emerald' : isMidTier ? 'badge-amber' : 'badge-rose';

          return (
            <div key={r.channel} style={{
              background: 'rgba(15, 23, 42, 0.4)',
              padding: '0.75rem 1rem',
              borderRadius: 'var(--radius-md)',
              border: '1px solid rgba(255, 255, 255, 0.03)'
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.4rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
                  <span style={{
                    fontSize: '0.85rem',
                    fontWeight: '800',
                    color: 'var(--text-muted)',
                    width: '24px'
                  }}>
                    #{idx + 1}
                  </span>
                  <span style={{ fontSize: '0.95rem', fontWeight: '700', color: '#f8fafc', textTransform: 'uppercase' }}>
                    {r.channel.replace('_', ' ')}
                  </span>
                  <span className={`badge ${badgeClass}`}>
                    {isTopTier ? 'High Veracity' : isMidTier ? 'Moderate Divergence' : 'High Framing Divergence'}
                  </span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', fontFamily: 'var(--font-mono)' }}>
                  <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                    Factual Adherence: <strong style={{ color: '#34d399' }}>{r.factual_adherence_percent}%</strong>
                  </span>
                  <span style={{ fontSize: '1.05rem', fontWeight: '800', color: barColor }}>
                    {score.toFixed(4)}
                  </span>
                </div>
              </div>

              {/* Progress Bar */}
              <div style={{
                height: '8px',
                background: 'rgba(255, 255, 255, 0.05)',
                borderRadius: '4px',
                overflow: 'hidden',
                position: 'relative'
              }}>
                <div style={{
                  width: `${pct}%`,
                  height: '100%',
                  background: `linear-gradient(90deg, ${barColor} 0%, #38bdf8 100%)`,
                  borderRadius: '4px',
                  transition: 'width 0.8s ease-out'
                }}></div>
              </div>

              <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '0.4rem', fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                <span>Contradiction Rate: {(r.claim_contradiction_rate * 100).toFixed(1)}% ({r.contradicted_claims}/{r.total_claims_checked} claims)</span>
                <span>Framing Distance: {r.framing_distance.toFixed(4)}</span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Detailed Metrics Table */}
      <div style={{ overflowX: 'auto' }}>
        <table className="data-table">
          <thead>
            <tr>
              <th>Rank</th>
              <th>Channel Name</th>
              <th>Bias Index</th>
              <th>Contradiction Rate</th>
              <th>Framing Distance</th>
              <th>Claims Verified</th>
              <th>Factual Accuracy</th>
            </tr>
          </thead>
          <tbody>
            {rankings.map((r, idx) => (
              <tr key={r.channel}>
                <td style={{ fontWeight: '700', color: 'var(--text-accent)' }}>#{idx + 1}</td>
                <td style={{ fontWeight: '600', textTransform: 'uppercase' }}>{r.channel}</td>
                <td style={{ fontFamily: 'var(--font-mono)', fontWeight: '700', color: '#f8fafc' }}>
                  {r.bias_index.toFixed(4)}
                </td>
                <td style={{ fontFamily: 'var(--font-mono)' }}>{(r.claim_contradiction_rate * 100).toFixed(1)}%</td>
                <td style={{ fontFamily: 'var(--font-mono)' }}>{r.framing_distance.toFixed(4)}</td>
                <td>{r.supported_claims} Supported / {r.contradicted_claims} Contradicted</td>
                <td>
                  <span className="badge badge-emerald">{r.factual_adherence_percent}%</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
