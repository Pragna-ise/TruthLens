import React from 'react';
import { useParams, Link } from 'react-router-dom';

const CLIP_FACTCHECKS = {
  clip_republic_neet_01: {
    clipId: "clip_republic_neet_01",
    channelName: "Republic TV",
    channelId: "republic_tv",
    storyId: "neet_ug_2024",
    storyTitle: "NEET UG Exam Paper Leak Controversy",
    broadcastTime: "2024-06-12 19:30:00 IST",
    claims: [
      {
        claimId: "C1",
        claimText: "Entire nationwide NEET UG 2024 examination paper was leaked on Telegram 24 hours prior to exam across all centers.",
        verdict: "Contradicted (False)",
        confidence: 0.96,
        sourceMatched: "PIB Fact Check & CBI Investigation",
        sourceUrl: "https://pib.gov.in/factcheck/detail.aspx?id=1291",
        sourceEvidenceSpan: "CBI investigation confirmed localized physical timing compromise at select centers in Patna and Hazaribagh; no advance nationwide digital leakage established.",
        claimSpan: "Entire nationwide NEET UG 2024 examination paper was leaked on Telegram 24 hours prior to exam across all centers."
      },
      {
        claimId: "C2",
        claimText: "All candidates scoring above 650 will have marks cancelled by Ministry of Education.",
        verdict: "Contradicted (False)",
        confidence: 0.94,
        sourceMatched: "Google Fact Check Tools / BOOM Live",
        sourceUrl: "https://boomlive.in",
        sourceEvidenceSpan: "Supreme Court and Ministry of Education maintained merit list validity; cancellations limited to 1,563 candidates who received compensatory grace marks.",
        claimSpan: "All candidates scoring above 650 will have marks cancelled"
      }
    ]
  },
  clip_ndtv_neet_01: {
    clipId: "clip_ndtv_neet_01",
    channelName: "NDTV 24x7",
    channelId: "ndtv",
    storyId: "neet_ug_2024",
    storyTitle: "NEET UG Exam Investigation",
    broadcastTime: "2024-06-13 09:00:00 IST",
    claims: [
      {
        claimId: "C1",
        claimText: "CBI registered FIR to probe localized irregularities in Bihar and Gujarat examination centers.",
        verdict: "Supported (True)",
        confidence: 0.94,
        sourceMatched: "Press Trust of India (PTI) Wire Record",
        sourceUrl: "https://ptinews.com",
        sourceEvidenceSpan: "CBI took over FIRs from Bihar Police EOU to investigate localized breaches under IPC Section 420/120B.",
        claimSpan: "CBI registered FIR to probe localized irregularities in Bihar and Gujarat"
      }
    ]
  },
  clip_republic_budget_01: {
    clipId: "clip_republic_budget_01",
    channelName: "Republic TV",
    channelId: "republic_tv",
    storyId: "union_budget_2024",
    storyTitle: "Union Budget & Tax Policy",
    broadcastTime: "2024-07-23 11:15:00 IST",
    claims: [
      {
        claimId: "C1",
        claimText: "Union Budget 2024 provides 100% tax exemption on all income up to Rs 15 lakh under revised new regime.",
        verdict: "Contradicted (False)",
        confidence: 0.92,
        sourceMatched: "Ministry of Finance & PIB Fact Check",
        sourceUrl: "https://pib.gov.in/factcheck/detail.aspx?id=1284",
        sourceEvidenceSpan: "Full tax rebate applies up to Rs 7 lakh under Section 87A. Slabs between 7 to 15 lakh attract 5% to 15% income tax rates.",
        claimSpan: "100% tax exemption on all income up to Rs 15 lakh"
      }
    ]
  }
};

export default function FactCheckDetailPage() {
  const { clipId } = useParams();
  const data = CLIP_FACTCHECKS[clipId] || CLIP_FACTCHECKS.clip_republic_neet_01;

  return (
    <div className="page-view factcheck-detail-page">
      {/* Structured Breadcrumbs */}
      <nav className="breadcrumb-nav">
        <Link to="/" className="crumb-link">Home</Link>
        <span className="crumb-sep">&gt;</span>
        <Link to={`/channel/${data.channelId}`} className="crumb-link">Channel: {data.channelName}</Link>
        <span className="crumb-sep">&gt;</span>
        <Link to={`/story/${data.storyId}`} className="crumb-link">Story: {data.storyTitle}</Link>
        <span className="crumb-sep">&gt;</span>
        <span className="crumb-current">Fact-Check: {data.clipId}</span>
      </nav>

      {/* Clip Header Banner */}
      <div className="factcheck-header-card">
        <div className="factcheck-header-meta">
          <span className="channel-badge">{data.channelName}</span>
          <span className="timestamp-badge">{data.broadcastTime}</span>
        </div>
        <h1 className="main-heading">Clip Fact-Check &amp; Explainability Audit</h1>
        <p className="main-subheading">
          Dual-span verification linking broadcast spoken clauses against official government registries and IFCN fact-check databases.
        </p>
      </div>

      {/* Claims Breakdown List */}
      <div className="claims-audit-list">
        {data.claims.map((clm, idx) => (
          <div key={idx} className="claim-audit-card">
            <div className="claim-card-top">
              <span className="claim-id-badge">Claim Assertion #{idx + 1}</span>
              <span className={`status-pill ${clm.verdict.includes('Supported') ? 'badge-green' : 'badge-red'}`}>
                {clm.verdict} ({(clm.confidence * 100).toFixed(0)}% Confidence)
              </span>
            </div>

            <div className="claim-text-highlight">
              &ldquo;{clm.claimText}&rdquo;
            </div>

            {/* Traceable Dual-Spans Grid */}
            <div className="dual-spans-grid">
              <div className="span-box span-broadcast">
                <span className="span-lbl">Broadcast Claim Span (Spoken Audio):</span>
                <div className="span-content">{clm.claimSpan}</div>
              </div>
              <div className="span-box span-official">
                <span className="span-lbl">Official Benchmark Truth ({clm.sourceMatched}):</span>
                <div className="span-content">{clm.sourceEvidenceSpan}</div>
              </div>
            </div>

            <div className="claim-footer-action">
              <a href={clm.sourceUrl} target="_blank" rel="noreferrer" className="official-source-link">
                Verify Source Record at {clm.sourceMatched} &rarr;
              </a>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
