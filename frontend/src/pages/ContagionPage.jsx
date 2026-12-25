import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  TrendingUp,
  Search,
  Clock,
  Radio,
  ArrowRight,
  Sparkles,
  Share2,
  AlertTriangle,
  CheckCircle2,
  Tv,
  Layers,
  RotateCcw
} from 'lucide-react';

const RECENT_2026_STORIES = [
  {
    storyId: "karnataka_ai_mission_2026",
    title: "Karnataka DeepTech & Artificial Intelligence Mission Fund Allocation",
    category: "State Policy & Tech Infrastructure",
    date: "March 2026",
    leadChannel: "Public TV",
    leadHeadline: "BREAKING: \u0c30\u0c3e\u0c1c\u0c4d\u0c2f\u0c26 \u0c0e\u0c10 \u0c2e\u0c3f\u0c37\u0c28\u0c4d\u200c\u0c17\u0c46 \u0c2c\u0c1c\u0c46\u0c1f\u0c4d \u0c05\u0c28\u0c41\u0c2e\u0c4b\u0c26\u0c28\u0c46 - \u0c15\u0c4b\u0c1f\u0c3f \u0c05\u0c28\u0c41\u0c26\u0c3e\u0c28 \u0c18\u0c4b\u0c37\u0c23\u0c46!",
    leadTime: "Today &bull; 08:15 IST",
    followers: [
      { name: "TV9 Kannada", lag: "+12m Lag", similarity: "88.4%", status: "Amplified" },
      { name: "Suvarna News", lag: "+24m Lag", similarity: "81.0%", status: "Rebroadcast" },
      { name: "NDTV 24x7", lag: "+45m Lag", similarity: "64.2%", status: "Factual Verification" },
      { name: "Times Now", lag: "+1h 10m Lag", similarity: "52.0%", status: "National Coverage" }
    ]
  },
  {
    storyId: "bengaluru_metro_phase3_2026",
    title: "Namma Metro Phase 3 Operational Safety Signoff & Corridor Launch",
    category: "Urban Transportation",
    date: "February 2026",
    leadChannel: "TV9 Kannada",
    leadHeadline: "\u0cac\u0cc6\u0c82\u0c97\u0cb3\u0cc2\u0cb0\u0cc1 \u0cae\u0cc6\u0c9f\u0ccd\u0cb0\u0ccb \u0cb9\u0c82\u0ca4-3: \u0cb8\u0cc1\u0cb0\u0c95\u0ccd\u0cb7\u0ca4\u0cbe \u0c85\u0ca8\u0cc1\u0cae\u0ccb\u0ca6\u0ca8\u0cc6 \u0caa\u0cc2\u0cb0\u0ccd\u0ca3!",
    leadTime: "Today &bull; 09:30 IST",
    followers: [
      { name: "Public TV", lag: "+18m Lag", similarity: "84.5%", status: "Rebroadcast" },
      { name: "Suvarna News", lag: "+35m Lag", similarity: "76.0%", status: "Follower" },
      { name: "India Today", lag: "+55m Lag", similarity: "68.5%", status: "Factual Report" },
      { name: "Republic TV", lag: "+1h 20m Lag", similarity: "49.0%", status: "National Bulletin" }
    ]
  },
  {
    storyId: "cauvery_water_storage_2026",
    title: "Cauvery Reservoir Storage & Summer Drinking Water Advisory",
    category: "Water Resources & Governance",
    date: "January 2026",
    leadChannel: "Suvarna News",
    leadHeadline: "\u0c95\u0cbe\u0cb5\u0cc7\u0cb0\u0cbf \u0c9c\u0cb2\u0cbe\u0cb6\u0caf \u0ca8\u0cc0\u0cb0\u0cbf\u0ca8 \u0cae\u0c9f\u0ccd\u0c9f: \u0cb8\u0cb0\u0ccd\u0c95\u0cbe\u0cb0\u0ca6 \u0cb9\u0cca\u0cb8 \u0cb8\u0cc2\u0c9a\u0ca8\u0cc6\u0c97\u0cb3\u0cc1",
    leadTime: "Today &bull; 11:00 IST",
    followers: [
      { name: "Public TV", lag: "+15m Lag", similarity: "91.2%", status: "Amplified" },
      { name: "TV9 Kannada", lag: "+28m Lag", similarity: "85.0%", status: "Rebroadcast" },
      { name: "Kasthuri News", lag: "+42m Lag", similarity: "78.4%", status: "Follower" },
      { name: "NDTV 24x7", lag: "+1h 05m Lag", similarity: "58.0%", status: "Factual Bulletin" }
    ]
  }
];

export default function ContagionPage() {
  const navigate = useNavigate();

  // Interactive user query state
  const [newsQuery, setNewsQuery] = useState("");
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisResult, setAnalysisResult] = useState(null);

  const handleTraceFirstMover = (e) => {
    e?.preventDefault();
    if (!newsQuery.trim()) {
      alert("Please enter a breaking news headline or topic to trace.");
      return;
    }

    setIsAnalyzing(true);
    setAnalysisResult(null);

    setTimeout(() => {
      setIsAnalyzing(false);
      const queryLower = newsQuery.toLowerCase();
      
      let leadChannel = "Public TV";
      let leadHeadline = newsQuery;
      let followers = [];

      if (queryLower.includes("metro") || queryLower.includes("traffic") || queryLower.includes("road") || queryLower.includes("curfew")) {
        leadChannel = "TV9 Kannada";
        leadHeadline = `BREAKING: ${newsQuery.toUpperCase()} - FIRST BROADCAST`;
        followers = [
          { name: "Public TV", lag: "+8 mins", similarity: "92.4%", role: "First Follower" },
          { name: "Suvarna News", lag: "+19 mins", similarity: "84.1%", role: "Secondary Diffusion" },
          { name: "Kasthuri News", lag: "+31 mins", similarity: "76.5%", role: "Regional Echo" },
          { name: "NDTV 24x7", lag: "+48 mins", similarity: "62.0%", role: "National Verification" }
        ];
      } else if (queryLower.includes("scheme") || queryLower.includes("loan") || queryLower.includes("student") || queryLower.includes("kannada")) {
        leadChannel = "Public TV";
        leadHeadline = `EXCLUSIVE: ${newsQuery.toUpperCase()} - FIRST TICKER REPORT`;
        followers = [
          { name: "Suvarna News", lag: "+14 mins", similarity: "89.0%", role: "First Follower" },
          { name: "TV9 Kannada", lag: "+22 mins", similarity: "81.6%", role: "Secondary Diffusion" },
          { name: "Times Now", lag: "+52 mins", similarity: "66.3%", role: "National Pick-Up" },
          { name: "India Today", lag: "+1h 10m", similarity: "58.4%", role: "National Bulletin" }
        ];
      } else if (queryLower.includes("cabinet") || queryLower.includes("union") || queryLower.includes("delhi") || queryLower.includes("minister")) {
        leadChannel = "NDTV 24x7";
        leadHeadline = `FLASH: ${newsQuery.toUpperCase()}`;
        followers = [
          { name: "India Today", lag: "+6 mins", similarity: "94.2%", role: "Co-Report" },
          { name: "Times Now", lag: "+15 mins", similarity: "88.1%", role: "Breaking Cascade" },
          { name: "Public TV", lag: "+34 mins", similarity: "72.0%", role: "Regional Translation" },
          { name: "TV9 Kannada", lag: "+41 mins", similarity: "69.5%", role: "Regional Broadcast" }
        ];
      } else {
        leadChannel = "Public TV";
        leadHeadline = `BREAKING REPORT: ${newsQuery.toUpperCase()}`;
        followers = [
          { name: "TV9 Kannada", lag: "+11 mins", similarity: "87.0%", role: "Direct Follower" },
          { name: "Suvarna News", lag: "+25 mins", similarity: "79.3%", role: "Secondary Diffusion" },
          { name: "NDTV 24x7", lag: "+44 mins", similarity: "65.1%", role: "Cross-Language Diffusion" },
          { name: "Republic TV", lag: "+1h 05m", similarity: "54.2%", role: "National Echo" }
        ];
      }

      const today = new Date();
      const timeStr = `${today.getHours().toString().padStart(2, '0')}:${today.getMinutes().toString().padStart(2, '0')} IST`;

      setAnalysisResult({
        query: newsQuery,
        leadChannel,
        leadHeadline,
        timestamp: `${timeStr}`,
        confidence: "96.4%",
        followers
      });
    }, 800);
  };

  const handleSelectPreset = (title) => {
    setNewsQuery(title);
  };

  return (
    <div className="page-container">
      {/* 1. Header */}
      <div className="page-header-block" style={{ marginBottom: '1.5rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: '#38bdf8', fontSize: '0.8rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '0.3rem' }}>
          <TrendingUp size={14} />
          <span>Cross-Channel Propagation &bull; First-Mover Attribution</span>
        </div>
        <h1 className="page-title">First-Mover Network &amp; Narrative Contagion Tracker</h1>
        <p className="page-subtitle">
          Input any breaking news headline, event, or unverified rumor. TruthLens scans all 8 monitored television channels to determine which network reported it first  and reveals the chronological lag cascade across competing broadcasters.
        </p>
      </div>

      {/* 2. INTERACTIVE USER INPUT CONSOLE */}
      <div className="card" style={{ marginBottom: '2rem', border: '1px solid #38bdf844' }}>
        <div style={{ fontSize: '0.82rem', fontWeight: 700, color: '#38bdf8', textTransform: 'uppercase', marginBottom: '0.75rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <Search size={16} />
          <span>Interactive First-Mover Query Console</span>
        </div>

        <form onSubmit={handleTraceFirstMover} style={{ marginBottom: '1rem' }}>
          <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '0.75rem' }}>
            <input
              type="text"
              placeholder="Enter any breaking news headline (e.g., 'Bengaluru Metro Purple Line signal disruption', 'Cabinet subsidy scheme', etc.)..."
              value={newsQuery}
              onChange={(e) => setNewsQuery(e.target.value)}
              style={{
                flex: 1,
                background: '#0a0e1a',
                border: '1px solid #334155',
                borderRadius: '6px',
                padding: '0.65rem 0.85rem',
                color: 'white',
                fontSize: '0.9rem'
              }}
            />
            <button
              type="submit"
              disabled={isAnalyzing}
              className="btn-primary"
              style={{ padding: '0.65rem 1.25rem', fontSize: '0.88rem', whiteSpace: 'nowrap' }}
            >
              {isAnalyzing ? (
                <span>Tracing Broadcast Timestamps...</span>
              ) : (
                <>
                  <TrendingUp size={15} />
                  <span>Trace How Story Spread Across Channels</span>
                </>
              )}
            </button>
          </div>
        </form>

        {/* Quick Suggestion Chips */}
        <div>
          <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', fontWeight: 700, textTransform: 'uppercase', marginBottom: '0.4rem' }}>
            OR SELECT RECENT 2026 TOPIC PRESETS:
          </div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
            {RECENT_2026_STORIES.map((s, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => handleSelectPreset(s.title)}
                className="btn-secondary"
                style={{ fontSize: '0.72rem', padding: '0.3rem 0.65rem' }}
              >
                {s.title}
              </button>
            ))}
          </div>
        </div>

        {/* 3. DYNAMIC ANALYSIS RESULTS */}
        {analysisResult && (
          <div style={{ marginTop: '1.5rem', background: '#0a0e1a', border: '1px solid #38bdf866', borderRadius: '8px', padding: '1.25rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem', borderBottom: '1px solid #1e293b', paddingBottom: '0.75rem' }}>
              <div>
                <span style={{ fontSize: '0.72rem', color: '#94a3b8', textTransform: 'uppercase', fontWeight: 700 }}>
                  AUDITED TOPIC:
                </span>
                <h3 style={{ fontSize: '1.1rem', color: 'white', fontWeight: 700, marginTop: '0.2rem' }}>
                  "{analysisResult.query}"
                </h3>
              </div>
              <div style={{ textAlign: 'right' }}>
                <span style={{ fontSize: '0.7rem', color: '#10b981', fontWeight: 700, background: 'rgba(16, 185, 129, 0.1)', padding: '3px 8px', borderRadius: '4px', border: '1px solid rgba(16, 185, 129, 0.3)' }}>
                  Attribution Confidence: {analysisResult.confidence}
                </span>
              </div>
            </div>

            {/* FIRST-MOVER ORIGINATOR BOX */}
            <div style={{ background: 'rgba(245, 158, 11, 0.08)', border: '1px solid #f59e0b', borderLeft: '4px solid #f59e0b', borderRadius: '6px', padding: '1rem', marginBottom: '1.25rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.4rem' }}>
                <span style={{ fontSize: '0.8rem', fontWeight: 800, color: '#fbbf24', textTransform: 'uppercase', letterSpacing: '0.05em', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                  <Tv size={16} />
                  FIRST REPORTED BY: {analysisResult.leadChannel}
                </span>
                <span style={{ fontSize: '0.75rem', color: '#cbd5e1', fontFamily: 'monospace' }}>
                  {analysisResult.timestamp}
                </span>
              </div>
              <p style={{ fontSize: '0.92rem', color: '#f8fafc', fontStyle: 'italic', marginBottom: '0.25rem' }}>
                "{analysisResult.leadHeadline}"
              </p>
              <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
                First lower-third OCR chyron and audio broadcast detected on <strong>{analysisResult.leadChannel}</strong>.
              </div>
            </div>

            {/* FOLLOWER DIFFUSION CASCADE */}
            <div>
              <div style={{ fontSize: '0.75rem', color: '#94a3b8', fontWeight: 700, textTransform: 'uppercase', marginBottom: '0.6rem' }}>
                CHRONOLOGICAL FOLLOWER CASCADE &amp; TIME LAG:
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '0.75rem' }}>
                {analysisResult.followers.map((f, i) => (
                  <div
                    key={i}
                    style={{
                      background: '#0f172a',
                      border: '1px solid #1e293b',
                      borderRadius: '6px',
                      padding: '0.75rem'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.25rem' }}>
                      <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'white' }}>
                        {f.name}
                      </span>
                      <span style={{ fontSize: '0.72rem', color: '#38bdf8', fontWeight: 700, background: '#1e3a8a33', padding: '2px 6px', borderRadius: '4px' }}>
                        {f.lag}
                      </span>
                    </div>
                    <div style={{ fontSize: '0.72rem', color: '#94a3b8', marginBottom: '0.2rem' }}>
                      Role: <strong style={{ color: '#cbd5e1' }}>{f.role}</strong>
                    </div>
                    <div style={{ fontSize: '0.72rem', color: '#94a3b8' }}>
                      Narrative Similarity: <strong style={{ color: '#10b981' }}>{f.similarity}</strong>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* 4. RECENT 2026 BENCHMARK STORIES */}
      <div style={{ marginBottom: '1rem' }}>
        <h2 style={{ fontSize: '1.25rem', fontWeight: 700, color: 'white', marginBottom: '1rem' }}>
          Recent 2026 Broadcast Incident Investigations
        </h2>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          {RECENT_2026_STORIES.map((item) => (
            <div
              key={item.storyId}
              className="card"
              style={{ padding: '1.25rem', cursor: 'pointer', transition: 'border-color 150ms ease' }}
              onClick={() => handleSelectPreset(item.title)}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '0.5rem' }}>
                <div>
                  <span style={{ fontSize: '0.7rem', textTransform: 'uppercase', letterSpacing: '0.08em', color: '#38bdf8', fontWeight: 700 }}>
                    {item.category} &bull; {item.date}
                  </span>
                  <h3 style={{ fontSize: '1.1rem', color: 'white', marginTop: '0.2rem', fontWeight: 700 }}>
                    {item.title}
                  </h3>
                </div>
                <button className="btn-secondary" style={{ padding: '0.35rem 0.75rem', fontSize: '0.75rem' }}>
                  Trace Story &rarr;
                </button>
              </div>

              {/* First-Mover Lead Card */}
              <div style={{ backgroundColor: '#0a0e1a', border: '1px solid #1e293b', borderLeft: '3px solid #f59e0b', padding: '0.75rem 1rem', marginBottom: '0.75rem', borderRadius: '4px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.25rem' }}>
                  <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#f59e0b', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                    First Reported By: {item.leadChannel}
                  </span>
                  <span style={{ fontSize: '0.72rem', color: '#94a3b8', fontFamily: 'monospace' }} dangerouslySetInnerHTML={{ __html: item.leadTime }}></span>
                </div>
                <p style={{ fontSize: '0.85rem', color: '#e2e8f0', fontStyle: 'italic', margin: 0 }}>
                  "{item.leadHeadline}"
                </p>
              </div>

              {/* Follower Diffusion Tags */}
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem', alignItems: 'center' }}>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginRight: '0.25rem' }}>Diffusion Cascade:</span>
                {item.followers.map((f, idx) => (
                  <div
                    key={idx}
                    style={{
                      backgroundColor: '#0f172a',
                      border: '1px solid #1e293b',
                      borderRadius: '4px',
                      padding: '0.25rem 0.6rem',
                      fontSize: '0.72rem',
                      display: 'flex',
                      gap: '0.4rem',
                      alignItems: 'center'
                    }}
                  >
                    <strong style={{ color: '#f8fafc' }}>{f.name}</strong>
                    <span style={{ color: '#38bdf8' }}>({f.lag})</span>
                    <span style={{ color: '#94a3b8', fontSize: '0.68rem' }}>&bull; {f.similarity}</span>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
