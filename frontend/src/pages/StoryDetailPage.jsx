import React, { useState } from 'react';
import { useParams, Link } from 'react-router-dom';

const STORIES_DETAIL_MAP = {
  story_neet_ug: {
    id: "story_neet_ug",
    title: "NEET UG 2024 Exam Paper Leak Inquiry",
    category: "National Medical Entrance Examination",
    date: "June – July 2024",
    tier: "tier-1",
    tierName: "Tier 1: Externally Verified",
    tierColor: "#4ADE80",
    summary: "CBI confirmed localized physical paper compromises at select centers in Patna and Hazaribagh. Supreme Court dismissed nationwide re-test petitions citing absence of systemic compromise across 24 lakh candidates.",
    officialBenchmark: "PIB Fact Check #1291 & Supreme Court CJI Bench Judgment",
    timelinePoints: [
      { channel: "Times Now", time: "19:30 IST", isFirstMover: true },
      { channel: "TV9 Kannada", time: "21:15 IST", isFirstMover: false },
      { channel: "India Today", time: "22:00 IST", isFirstMover: false },
      { channel: "Public TV", time: "08:30 IST (+1)", isFirstMover: false },
      { channel: "NDTV 24x7", time: "09:00 IST (+1)", isFirstMover: false }
    ],
    channelsCoverage: [
      {
        channelId: "times_now",
        channelName: "Times Now",
        language: "English",
        rrds: "0.64",
        tier: "tier-1",
        firstMover: true,
        firstMoverLabel: "First-Mover (t0 Lead)",
        blame: "Testing Agency & Coaching Mafia",
        sympathy: "Urban Aspirants",
        tone: "Hostile / High Conflict",
        claim: "Entire nationwide examination paper was leaked on Telegram 24 hours prior to exam across all centers.",
        verdict: "Contradicted (False)",
        verdictColor: "#EF4444",
        quotedSource: "PIB Fact Check #1291: CBI investigation confirmed localized timing compromise at select centers in Patna and Hazaribagh; no advance nationwide digital breach found on social media."
      },
      {
        channelId: "tv9_kannada",
        channelName: "TV9 Kannada",
        language: "Kannada",
        rrds: "0.54",
        tier: "tier-1",
        firstMover: false,
        firstMoverLabel: "+1.75h Follower",
        blame: "National Testing Agency",
        sympathy: "Karnataka Aspirants",
        tone: "Sensational / Urgent",
        claim: "ರಾಜ್ಯಾದ್ಯಂತ ನೀಟ್ ಅಕ್ರಮ: ಎಲ್ಲಾ 24 ಲಕ್ಷ ಅಭ್ಯರ್ಥಿಗಳಿಗೆ ಮರುಪರೀಕ್ಷೆ ಕಡ್ಡಾಯವಾಗಲಿದೆ.",
        verdict: "Contradicted (False)",
        verdictColor: "#EF4444",
        quotedSource: "Supreme Court Ruling: Dismissed nationwide re-test petitions citing absence of systemic compromise across 24 lakh candidates."
      },
      {
        channelId: "ndtv",
        channelName: "NDTV 24x7",
        language: "English",
        rrds: "0.18",
        tier: "tier-1",
        firstMover: false,
        firstMoverLabel: "+13.5h Factual Verification",
        blame: "None / Administrative Reporting",
        sympathy: "General Public & Students",
        tone: "Calm & Objective",
        claim: "CBI registered FIR to probe localized irregularities in Bihar and Gujarat examination centers.",
        verdict: "Supported (True)",
        verdictColor: "#4ADE80",
        quotedSource: "Press Trust of India (PTI) Wire: CBI took over probe from Bihar Police EOU to investigate localized breaches under IPC Section 420/120B."
      },
      {
        channelId: "public_tv",
        channelName: "Public TV Kannada",
        language: "Kannada",
        rrds: "0.19",
        tier: "tier-1",
        firstMover: false,
        firstMoverLabel: "+13.0h Factual Verification",
        blame: "Administrative Execution Delays",
        sympathy: "State Aspirants & Families",
        tone: "Balanced & Informative",
        claim: "ನೀಟ್ ಪರೀಕ್ಷಾ ಅಕ್ರಮದ ಕುರಿತು ಸಿಬಿಐ ತನಿಖೆ ಚುರುಕುಗೊಂಡಿದ್ದು, ಸುಪ್ರೀಂ ಕೋರ್ಟ್ ವಿಚಾರಣೆ ನಡೆಯುತ್ತಿದೆ.",
        verdict: "Supported (True)",
        verdictColor: "#4ADE80",
        quotedSource: "Supreme Court Cause List & PTI: Chief Justice bench scheduled hearing on counseling process."
      }
    ]
  },
  story_union_budget: {
    id: "story_union_budget",
    title: "Union Budget 2024 Standard Deduction & Middle-Class Tax Policy",
    category: "Fiscal & Economic Policy",
    date: "July 2024",
    tier: "tier-1",
    tierName: "Tier 1: Externally Verified",
    tierColor: "#4ADE80",
    summary: "Standard deduction increased to Rs 75,000 in new tax regime. Full tax rebate applies up to Rs 7 lakh under Section 87A; slabs between 7 to 15 lakh attract 5% to 15% rates.",
    officialBenchmark: "Ministry of Finance Gazette & PIB Advisory #1284",
    timelinePoints: [
      { channel: "Times Now", time: "11:15 IST", isFirstMover: true },
      { channel: "NDTV 24x7", time: "11:30 IST", isFirstMover: false },
      { channel: "Public TV", time: "11:45 IST", isFirstMover: false }
    ],
    channelsCoverage: [
      {
        channelId: "times_now",
        channelName: "Times Now",
        language: "English",
        rrds: "0.58",
        tier: "tier-1",
        firstMover: true,
        firstMoverLabel: "First-Mover (t0 Lead)",
        blame: "Opposition Economic Critics",
        sympathy: "Urban Taxpayers",
        tone: "Sensational / Euphoric",
        claim: "Union Budget completely waives all income tax for middle class earners up to Rs 15 lakh.",
        verdict: "Contradicted (False)",
        verdictColor: "#EF4444",
        quotedSource: "Ministry of Finance & PIB Fact Check #1284: Full tax rebate applies up to Rs 7 lakh under Section 87A. Slabs between 7 to 15 lakh attract 5% to 15% income tax rates."
      },
      {
        channelId: "ndtv",
        channelName: "NDTV 24x7",
        language: "English",
        rrds: "0.19",
        tier: "tier-1",
        firstMover: false,
        firstMoverLabel: "+0.25h Factual Verification",
        blame: "None / Economic Analysis",
        sympathy: "Salaried Employees",
        tone: "Calm & Objective",
        claim: "Standard deduction for salaried employees in new tax regime increased from Rs 50,000 to Rs 75,000.",
        verdict: "Supported (True)",
        verdictColor: "#4ADE80",
        quotedSource: "Finance Bill 2024 Clause 24: Standard deduction under Section 16(ia) amended to Rs 75,000."
      }
    ]
  },
  story_bengaluru_potholes: {
    id: "story_bengaluru_potholes",
    title: "Bengaluru Civic Pothole Repair & BBMP Emergency Fund",
    category: "Urban Municipal Infrastructure",
    date: "October 2024",
    tier: "tier-2",
    tierName: "Tier 2: Cross-Channel Comparable",
    tierColor: "#60A5FA",
    summary: "Cross-channel consensus established 88.75% factual agreement on BBMP's 15-day deadline and Rs 20 Crore arterial road repair allocation.",
    officialBenchmark: "Cross-Channel Consistency Consensus (4 Regional Channels)",
    timelinePoints: [
      { channel: "Public TV", time: "08:00 IST", isFirstMover: true },
      { channel: "Suvarna News", time: "08:45 IST", isFirstMover: false },
      { channel: "TV9 Kannada", time: "09:30 IST", isFirstMover: false }
    ],
    channelsCoverage: [
      {
        channelId: "public_tv",
        channelName: "Public TV Kannada",
        language: "Kannada",
        rrds: "0.18",
        tier: "tier-2",
        firstMover: true,
        firstMoverLabel: "First-Mover (t0 Lead)",
        blame: "Civic Execution Delays",
        sympathy: "Daily Commuters",
        tone: "Constructive & Grounded",
        claim: "ಬಿಬಿಎಂಪಿ 15 ದಿನಗಳ ಒಳಗಾಗಿ ಪ್ರಮುಖ ರಸ್ತೆಗಳ ಗುಂಡಿ ಮುಚ್ಚಲು 20 ಕೋಟಿ ರೂ ತುರ್ತು ನಿಧಿ ಬಿಡುಗಡೆ ಮಾಡಿದೆ.",
        verdict: "Consensus Alignment",
        verdictColor: "#60A5FA",
        quotedSource: "Cross-Channel Consistency (4 Channels): Suvarna, TV9, and NDTV reports align on the 15-day timeline and emergency funding."
      },
      {
        channelId: "tv9_kannada",
        channelName: "TV9 Kannada",
        language: "Kannada",
        rrds: "0.46",
        tier: "tier-2",
        firstMover: false,
        firstMoverLabel: "+1.5h Follower",
        blame: "Municipal Contractors",
        sympathy: "Two-Wheeler Riders",
        tone: "High Drama / Confrontational",
        claim: "ನಗರದಾದ್ಯಂತ ರಸ್ತೆಗಳು ಸಂಪೂರ್ಣ ನಾಶ; ಅಧಿಕಾರಿಗಳು ನಾಪತ್ತೆ.",
        verdict: "Moderate Divergence (Consistency Outlier)",
        verdictColor: "#F59E0B",
        quotedSource: "Cross-Channel Consistency: Other channels report ongoing emergency repair teams in central zones."
      }
    ]
  }
};

export default function StoryDetailPage() {
  const { storyId } = useParams();
  const story = STORIES_DETAIL_MAP[storyId] || STORIES_DETAIL_MAP.story_neet_ug;

  // Track expanded channel rows
  const [expandedRows, setExpandedRows] = useState({
    [story.channelsCoverage[0]?.channelId]: true
  });

  const toggleRow = (chId) => {
    setExpandedRows(prev => ({
      ...prev,
      [chId]: !prev[chId]
    }));
  };

  return (
    <div className="page-container">
      {/* 1. Breadcrumbs */}
      <nav className="breadcrumb-trail">
        <Link to="/">Home</Link>
        <span>&gt;</span>
        <Link to="/leaderboard">Leaderboard</Link>
        <span>&gt;</span>
        <span className="breadcrumb-current">{story.title}</span>
      </nav>

      {/* 2. Story Header */}
      <div className="page-header-block">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.5rem' }}>
          <span style={{ width: '10px', height: '10px', borderRadius: '50%', backgroundColor: story.tierColor, display: 'inline-block' }}></span>
          <span style={{ fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.08em', color: story.tierColor, fontWeight: 700 }}>
            {story.tierName}
          </span>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>&bull; {story.date}</span>
        </div>

        <h1 className="page-title">{story.title}</h1>
        <p className="page-subtitle">{story.summary}</p>
        <div style={{ marginTop: '0.75rem', fontSize: '0.82rem', color: 'var(--text-muted)' }}>
          Institutional Ground-Truth Benchmark: <strong style={{ color: 'var(--text-secondary)' }}>{story.officialBenchmark}</strong>
        </div>
      </div>

      {/* 3. Contagion Mini-Timeline at Top */}
      <div className="contagion-timeline-card">
        <h3 style={{ fontFamily: 'var(--font-serif)', fontSize: '1.1rem', color: 'var(--text-primary)', marginBottom: '0.5rem' }}>
          Narrative Diffusion Timeline (First-Mover &amp; Follower Lag)
        </h3>
        <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
          Traces chronological broadcast order. Highlighted in amber: first channel to air the breaking angle.
        </p>

        <div className="timeline-track">
          <div className="timeline-line"></div>
          {story.timelinePoints.map((pt, idx) => (
            <div key={idx} className="timeline-node">
              <span className={`timeline-dot ${pt.isFirstMover ? 'first-mover' : ''}`}></span>
              <span className="timeline-channel-name" style={{ color: pt.isFirstMover ? 'var(--accent-amber)' : 'var(--text-primary)' }}>
                {pt.channel}
              </span>
              <span className="timeline-time-tag">{pt.time}</span>
            </div>
          ))}
        </div>
      </div>

      {/* 4. One Row Per Channel Covering Story (Expandable Inline Section) */}
      <div style={{ marginTop: '2rem' }}>
        <h3 style={{ fontFamily: 'var(--font-serif)', fontSize: '1.25rem', color: 'var(--text-primary)', marginBottom: '1rem' }}>
          Cross-Channel Framing &amp; Claim Verification Breakdown
        </h3>

        {story.channelsCoverage.map(ch => {
          const isExpanded = !!expandedRows[ch.channelId];

          return (
            <div key={ch.channelId} className="story-channel-row-card">
              {/* Row Header (Clickable to Expand/Collapse in place) */}
              <div
                className="story-channel-row-header"
                onClick={() => toggleRow(ch.channelId)}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                  <div>
                    <strong style={{ fontSize: '1.05rem', color: 'var(--text-primary)' }}>{ch.channelName}</strong>
                    <span className="channel-lang-badge" style={{ marginLeft: '0.5rem' }}>{ch.language}</span>
                  </div>
                  <span style={{ fontSize: '0.78rem', color: ch.firstMover ? 'var(--accent-amber)' : 'var(--text-muted)', fontWeight: 600 }}>
                    {ch.firstMoverLabel}
                  </span>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '2rem' }}>
                  <div style={{ display: 'flex', gap: '1.25rem', fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                    <span>Blame: <strong style={{ color: 'var(--text-secondary)' }}>{ch.blame}</strong></span>
                    <span>Tone: <strong style={{ color: 'var(--text-secondary)' }}>{ch.tone}</strong></span>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'baseline', gap: '0.5rem' }}>
                    <span style={{ fontSize: '0.68rem', textTransform: 'uppercase', letterSpacing: '0.08em', color: 'var(--text-muted)' }}>RRDS</span>
                    <span style={{ fontFamily: 'var(--font-serif)', fontSize: '1.35rem', fontWeight: 700, color: 'var(--accent-amber)' }}>
                      {ch.rrds}
                    </span>
                  </div>

                  <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                    {isExpanded ? '▲ Collapse' : '▼ Expand Evidence'}
                  </span>
                </div>
              </div>

              {/* Expandable Inline Section: Claim, Verdict, Quoted Source Line */}
              {isExpanded && (
                <div className="expandable-quote-block">
                  <div style={{ marginBottom: '0.75rem' }}>
                    <span className="quote-label">Broadcast Claim / chyron:</span>
                    <p style={{ fontSize: '0.92rem', color: 'var(--text-primary)', fontWeight: 500 }}>
                      &ldquo;{ch.claim}&rdquo;
                    </p>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
                    <span className="quote-label" style={{ marginBottom: 0 }}>Verification Verdict:</span>
                    <strong style={{ fontSize: '0.85rem', color: ch.verdictColor }}>
                      {ch.verdict}
                    </strong>
                  </div>

                  <div className={`evidence-quote-box ${ch.tier}`}>
                    <span className="quote-label">Cited Institutional Source Line:</span>
                    <p className="quote-content">
                      &ldquo;{ch.quotedSource}&rdquo;
                    </p>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
