import React from 'react';

const UNRESOLVED_ITEMS = [
  {
    id: "story_coalition_seat_rumor",
    title: "Alleged Internal Coalition Seat-Sharing Rift Speculation",
    date: "May 2024",
    channel: "Times Now",
    reason: "Story relies entirely on anonymous closed-door gossip without public minutes, signed manifestos, or statutory records. Single-channel coverage prevents cross-channel consistency scoring.",
    sourcesChecked: [
      "Press Information Bureau Fact Check: No Official Advisory / Unindexed",
      "Election Commission of India Gazette: No Formal Notification Filed",
      "Press Trust of India (PTI) Wire: Marked as Anonymous Attribution Only"
    ],
    policyBadge: "Zero RRDS Assigned &bull; Preserving Presumption of Neutrality"
  },
  {
    id: "story_unverified_sting_leak",
    title: "Unverified Covert Video Leak of Local Municipality Official",
    date: "April 2024",
    channel: "TV9 Kannada",
    reason: "Video clip authenticity disputed; no official Lokayukta FIR lodged at time of broadcast. No independent channel covered the identical raw footage to establish consensus.",
    sourcesChecked: [
      "Karnataka Lokayukta / Anti-Corruption Bureau: No Formal Complaint Registered",
      "State CID Cyber Division: Forensic Video Authenticity Unverified"
    ],
    policyBadge: "Zero RRDS Assigned &bull; Awaiting Institutional Documentation"
  }
];

export default function UnresolvedStoriesPage() {
  return (
    <div className="page-container">
      <div className="page-header-block">
        <h1 className="page-title">Unresolved Stories (Tier 3 Review Queue)</h1>
        <p className="page-subtitle">
          Stories where neither external institutional verification nor multi-channel consensus exists. In accordance with NarrativeFlux methodology, <strong>no RRDS score is assigned</strong> to prevent speculative guessing.
        </p>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
        {UNRESOLVED_ITEMS.map(item => (
          <div
            key={item.id}
            className="panel-box"
            style={{ padding: '1.5rem', borderLeft: '3px solid var(--tier-unresolved)' }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '0.75rem' }}>
              <div>
                <span style={{ fontSize: '0.72rem', textTransform: 'uppercase', letterSpacing: '0.08em', color: 'var(--tier-unresolved)', fontWeight: 700 }}>
                  Tier 3: Unresolved (Review Queue)
                </span>
                <h2 style={{ fontFamily: 'var(--font-serif)', fontSize: '1.25rem', color: 'var(--text-primary)', marginTop: '0.2rem' }}>
                  {item.title}
                </h2>
              </div>
              <span style={{ fontSize: '0.75rem', fontFamily: 'var(--font-mono)', color: 'var(--text-muted)' }}>
                {item.date} &bull; Covered by {item.channel}
              </span>
            </div>

            <div style={{ backgroundColor: 'var(--bg-main)', border: '1px solid var(--border-color)', padding: '1rem', marginBottom: '1rem' }}>
              <span className="quote-label">Reason for Zero Score:</span>
              <p style={{ fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
                {item.reason}
              </p>
            </div>

            <div style={{ marginBottom: '1rem' }}>
              <span className="quote-label">Institutional Sources Audited:</span>
              <ul style={{ listStyle: 'none', paddingLeft: 0, marginTop: '0.4rem', display: 'flex', flexDirection: 'column', gap: '0.35rem' }}>
                {item.sourcesChecked.map((src, idx) => (
                  <li key={idx} style={{ fontSize: '0.82rem', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <span style={{ width: '4px', height: '4px', borderRadius: '50%', backgroundColor: 'var(--tier-unresolved)' }}></span>
                    <span>{src}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div style={{ borderTop: '1px solid var(--border-color)', paddingTop: '0.75rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontSize: '0.75rem', color: 'var(--accent-amber)', fontWeight: 600 }} dangerouslySetInnerHTML={{ __html: item.policyBadge }}></span>
              <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.08em' }}>
                Logged in Review Queue
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
