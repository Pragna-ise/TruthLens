import React from 'react';
import { useNavigate } from 'react-router-dom';

const LEADERBOARD_CHANNELS = [
  {
    id: "public_tv",
    rank: 1,
    name: "Public TV Kannada",
    language: "Kannada",
    rrds: "0.185",
    rigor: "89%",
    verifiedStories: 4,
    crossStories: 4,
    unresolvedStories: 0,
    status: "High Factual Adherence"
  },
  {
    id: "ndtv",
    rank: 2,
    name: "NDTV 24x7",
    language: "English",
    rrds: "0.198",
    rigor: "91%",
    verifiedStories: 4,
    crossStories: 2,
    unresolvedStories: 0,
    status: "High Factual Adherence"
  },
  {
    id: "suvarna_news",
    rank: 3,
    name: "Suvarna News",
    language: "Kannada",
    rrds: "0.285",
    rigor: "78%",
    verifiedStories: 4,
    crossStories: 3,
    unresolvedStories: 0,
    status: "Low Divergence"
  },
  {
    id: "indiatoday",
    rank: 4,
    name: "India Today",
    language: "English",
    rrds: "0.362",
    rigor: "76%",
    verifiedStories: 3,
    crossStories: 1,
    unresolvedStories: 0,
    status: "Moderate Divergence"
  },
  {
    id: "tv9_kannada",
    rank: 5,
    name: "TV9 Kannada",
    language: "Kannada",
    rrds: "0.520",
    rigor: "64%",
    verifiedStories: 3,
    crossStories: 3,
    unresolvedStories: 1,
    status: "Ticker Sensationalism"
  },
  {
    id: "times_now",
    rank: 6,
    name: "Times Now",
    language: "English",
    rrds: "0.612",
    rigor: "58%",
    verifiedStories: 3,
    crossStories: 1,
    unresolvedStories: 1,
    status: "High Framing Divergence"
  }
];

export default function LeaderboardPage() {
  const navigate = useNavigate();

  return (
    <div className="page-container">
      <div className="page-header-block">
        <h1 className="page-title">Channel Reliability &amp; Divergence Leaderboard</h1>
        <p className="page-subtitle">
          Ranked by Reporting Reliability &amp; Divergence Score (RRDS). Lower scores denote higher alignment with verified institutional ground-truth records.
        </p>
      </div>

      <div className="panel-box">
        <table className="editorial-table">
          <thead>
            <tr>
              <th style={{ width: '60px' }}>Rank</th>
              <th>Channel Network</th>
              <th>Language</th>
              <th>RRDS Score</th>
              <th>Rigor Score</th>
              <th>Evidence Tier Coverage</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {LEADERBOARD_CHANNELS.map(ch => (
              <tr
                key={ch.id}
                className="clickable-tr"
                onClick={() => navigate(`/channel/${ch.id}`)}
              >
                <td style={{ fontFamily: 'var(--font-serif)', fontWeight: 700, color: 'var(--text-muted)' }}>
                  #{ch.rank}
                </td>
                <td>
                  <strong style={{ color: 'var(--text-primary)' }}>{ch.name}</strong>
                </td>
                <td>
                  <span className="channel-lang-badge">{ch.language}</span>
                </td>
                <td>
                  <span style={{ fontFamily: 'var(--font-serif)', fontSize: '1.25rem', fontWeight: 700, color: 'var(--accent-amber)' }}>
                    {ch.rrds}
                  </span>
                </td>
                <td>
                  <span style={{ fontFamily: 'var(--font-serif)', fontSize: '1.15rem', color: 'var(--text-primary)' }}>
                    {ch.rigor}
                  </span>
                </td>
                <td>
                  <div className="tier-dots-wrap">
                    {/* Render Verified Dots */}
                    {Array.from({ length: ch.verifiedStories }).map((_, i) => (
                      <span key={`v-${i}`} className="tier-dot verified" title="Tier 1: Verified"></span>
                    ))}
                    {/* Render Cross-Channel Dots */}
                    {Array.from({ length: ch.crossStories }).map((_, i) => (
                      <span key={`c-${i}`} className="tier-dot cross" title="Tier 2: Cross-Channel"></span>
                    ))}
                    {/* Render Unresolved Dots */}
                    {Array.from({ length: ch.unresolvedStories }).map((_, i) => (
                      <span key={`u-${i}`} className="tier-dot unresolved" title="Tier 3: Unresolved"></span>
                    ))}
                  </div>
                </td>
                <td>
                  <span style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                    {ch.status}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div style={{ display: 'flex', gap: '1.5rem', fontSize: '0.78rem', color: 'var(--text-muted)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
          <span className="tier-dot verified"></span>
          <span>Tier 1: Externally Verified</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
          <span className="tier-dot cross"></span>
          <span>Tier 2: Cross-Channel Comparable</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
          <span className="tier-dot unresolved"></span>
          <span>Tier 3: Unresolved Review Queue</span>
        </div>
      </div>
    </div>
  );
}
