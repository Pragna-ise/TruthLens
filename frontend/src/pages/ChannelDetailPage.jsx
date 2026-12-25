import React from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';

const CHANNELS_MAP = {
  public_tv: {
    id: "public_tv",
    name: "Public TV Kannada",
    language: "Kannada",
    rrds: "0.185",
    rigor: "89%",
    cluster: "Cluster 1: Public Institutional Compliance",
    description: "Regional Kannada broadcaster with high factual discipline, direct farmer reporting, and verified ground-level coverage.",
    stories: [
      { id: "story_cauvery_water", title: "Cauvery Water Regulation & KRS Storage Deficit", tier: "verified", rrds: "0.16" },
      { id: "story_neet_ug", title: "NEET UG 2024 Exam Paper Leak Inquiry", tier: "verified", rrds: "0.19" },
      { id: "story_union_budget", title: "Union Budget 2024 Tax Policy & Deduction", tier: "verified", rrds: "0.18" },
      { id: "story_bengaluru_potholes", title: "Bengaluru Civic Pothole Repair Drive", tier: "cross", rrds: "0.18" },
      { id: "story_kmf_nandini", title: "KMF Nandini Milk Price Revision", tier: "cross", rrds: "0.15" }
    ]
  },
  ndtv: {
    id: "ndtv",
    name: "NDTV 24x7",
    language: "English",
    rrds: "0.198",
    rigor: "91%",
    cluster: "Cluster 1: Public Institutional Compliance",
    description: "National English network maintaining high statutory adherence to official government bulletins and court records with neutral tone.",
    stories: [
      { id: "story_neet_ug", title: "NEET UG 2024 Exam Paper Leak Inquiry", tier: "verified", rrds: "0.18" },
      { id: "story_union_budget", title: "Union Budget 2024 Tax Policy & Deduction", tier: "verified", rrds: "0.19" },
      { id: "story_cauvery_water", title: "Cauvery Water Regulation & KRS Storage Deficit", tier: "verified", rrds: "0.22" },
      { id: "story_wayanad_rescue", title: "Wayanad Landslide Disaster Response", tier: "verified", rrds: "0.19" },
      { id: "story_bengaluru_potholes", title: "Bengaluru Civic Pothole Repair Drive", tier: "cross", rrds: "0.20" }
    ]
  },
  suvarna_news: {
    id: "suvarna_news",
    name: "Suvarna News",
    language: "Kannada",
    rrds: "0.285",
    rigor: "78%",
    cluster: "Cluster 2: Mainstream Commercial & Regional",
    description: "Major Kannada news channel providing balanced agricultural reporting with moderate narrative drift during breaking cycles.",
    stories: [
      { id: "story_cauvery_water", title: "Cauvery Water Regulation & KRS Storage Deficit", tier: "verified", rrds: "0.26" },
      { id: "story_neet_ug", title: "NEET UG 2024 Exam Paper Leak Inquiry", tier: "verified", rrds: "0.31" },
      { id: "story_bengaluru_potholes", title: "Bengaluru Civic Pothole Repair Drive", tier: "cross", rrds: "0.24" },
      { id: "story_kmf_nandini", title: "KMF Nandini Milk Price Revision", tier: "cross", rrds: "0.28" }
    ]
  },
  indiatoday: {
    id: "indiatoday",
    name: "India Today",
    language: "English",
    rrds: "0.362",
    rigor: "76%",
    cluster: "Cluster 2: Mainstream Commercial & Regional",
    description: "Mainstream English network with balanced daytime reporting and moderate sensationalism during prime-time debate segments.",
    stories: [
      { id: "story_neet_ug", title: "NEET UG 2024 Exam Paper Leak Inquiry", tier: "verified", rrds: "0.34" },
      { id: "story_union_budget", title: "Union Budget 2024 Tax Policy & Deduction", tier: "verified", rrds: "0.38" },
      { id: "story_wayanad_rescue", title: "Wayanad Landslide Disaster Response", tier: "verified", rrds: "0.37" },
      { id: "story_kmf_nandini", title: "KMF Nandini Milk Price Revision", tier: "cross", rrds: "0.35" }
    ]
  },
  tv9_kannada: {
    id: "tv9_kannada",
    name: "TV9 Kannada",
    language: "Kannada",
    rrds: "0.520",
    rigor: "64%",
    cluster: "Cluster 3: Confrontational Prime-Time",
    description: "Prominent Kannada broadcaster exhibiting frequent on-screen ticker exaggeration despite moderately factual spoken anchor dialogue.",
    stories: [
      { id: "story_neet_ug", title: "NEET UG 2024 Exam Paper Leak Inquiry", tier: "verified", rrds: "0.54" },
      { id: "story_cauvery_water", title: "Cauvery Water Regulation & KRS Storage Deficit", tier: "verified", rrds: "0.50" },
      { id: "story_bengaluru_potholes", title: "Bengaluru Civic Pothole Repair Drive", tier: "cross", rrds: "0.46" },
      { id: "story_unverified_sting_leak", title: "Unverified Covert Video Leak", tier: "unresolved", rrds: "—" }
    ]
  },
  times_now: {
    id: "times_now",
    name: "Times Now",
    language: "English",
    rrds: "0.612",
    rigor: "58%",
    cluster: "Cluster 3: Confrontational Prime-Time",
    description: "High-conflict prime-time broadcaster with aggressive on-screen chyrons and elevated blame attribution targeting state institutions.",
    stories: [
      { id: "story_neet_ug", title: "NEET UG 2024 Exam Paper Leak Inquiry", tier: "verified", rrds: "0.64" },
      { id: "story_union_budget", title: "Union Budget 2024 Tax Policy & Deduction", tier: "verified", rrds: "0.58" },
      { id: "story_cauvery_water", title: "Cauvery Water Regulation & KRS Storage Deficit", tier: "verified", rrds: "0.63" },
      { id: "story_coalition_seat_rumor", title: "Alleged Internal Coalition Seat-Sharing Rift", tier: "unresolved", rrds: "—" }
    ]
  }
};

export default function ChannelDetailPage() {
  const { channelId } = useParams();
  const navigate = useNavigate();
  const channel = CHANNELS_MAP[channelId] || CHANNELS_MAP.ndtv;

  return (
    <div className="page-container">
      {/* 1. Breadcrumb: Home > Leaderboard > Channel Name */}
      <nav className="breadcrumb-trail">
        <Link to="/">Home</Link>
        <span>&gt;</span>
        <Link to="/leaderboard">Leaderboard</Link>
        <span>&gt;</span>
        <span className="breadcrumb-current">{channel.name}</span>
      </nav>

      {/* 2. Channel Header: Name + Language + Large Dual Scores */}
      <div className="page-header-block" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.5rem' }}>
            <h1 className="page-title">{channel.name}</h1>
            <span className="channel-lang-badge">{channel.language}</span>
          </div>
          <p className="page-subtitle">{channel.description}</p>
          <div style={{ marginTop: '0.75rem', fontSize: '0.82rem', color: 'var(--text-muted)' }}>
            Assigned Editorial Group: <strong style={{ color: 'var(--text-secondary)' }}>{channel.cluster}</strong>
          </div>
        </div>

        {/* Large RRDS and Rigor Score Side by Side */}
        <div className="scores-dual-row" style={{ backgroundColor: 'var(--bg-surface)', padding: '1.25rem 1.75rem', border: '1px solid var(--border-color)' }}>
          <div className="score-stat-unit">
            <span className="score-val-rrds" style={{ fontSize: '2.75rem' }}>{channel.rrds}</span>
            <span className="score-label-sub">RRDS (DIVERGENCE)</span>
          </div>
          <div className="score-stat-unit">
            <span className="score-val-rigor" style={{ fontSize: '2.75rem' }}>{channel.rigor}</span>
            <span className="score-label-sub">RIGOR SCORE</span>
          </div>
        </div>
      </div>

      {/* 3. Horizontal Row of Stories Covered */}
      <div style={{ marginTop: '2rem' }}>
        <h2 style={{ fontFamily: 'var(--font-serif)', fontSize: '1.35rem', color: 'var(--text-primary)', marginBottom: '1rem' }}>
          Stories Covered &amp; Divergence Breakdown
        </h2>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: '1rem' }}>
          {channel.stories.map(st => (
            <div
              key={st.id}
              className="panel-box"
              style={{ padding: '1.25rem', cursor: 'pointer', display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}
              onClick={() => navigate(`/story/${st.id}`)}
            >
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
                  <span className={`tier-dot ${st.tier}`}></span>
                  <span style={{ fontSize: '0.7rem', textTransform: 'uppercase', letterSpacing: '0.08em', color: 'var(--text-muted)' }}>
                    {st.tier === 'verified' ? 'Tier 1: Verified' : st.tier === 'cross' ? 'Tier 2: Cross-Channel' : 'Tier 3: Unresolved'}
                  </span>
                </div>
                <h3 style={{ fontFamily: 'var(--font-serif)', fontSize: '1.05rem', color: 'var(--text-primary)', lineHeight: 1.3 }}>
                  {st.title}
                </h3>
              </div>

              <div style={{ marginTop: '1.25rem', display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', borderTop: '1px solid var(--border-color)', paddingTop: '0.75rem' }}>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>Story RRDS</span>
                <span style={{ fontFamily: 'var(--font-serif)', fontSize: '1.25rem', fontWeight: 700, color: st.rrds === '—' ? 'var(--text-muted)' : 'var(--accent-amber)' }}>
                  {st.rrds}
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
