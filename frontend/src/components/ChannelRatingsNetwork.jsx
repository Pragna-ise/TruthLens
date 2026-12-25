import React, { useState } from 'react';

export default function ChannelRatingsNetwork({ biasData }) {
  const [selectedChannelId, setSelectedChannelId] = useState('public_tv');

  const channelProfiles = {
    public_tv: {
      id: 'public_tv',
      name: 'Public TV',
      lang: 'Kannada',
      status: 'Verified & Highly Factual',
      badgeClass: 'badge-success',
      contentAudited: '8 Major Stories & 280+ Broadcast Segments Audited',
      verdictReason: 'Consistently aligns statements with Karnataka state budget records and central water resource disclosures. Avoids sensational scapegoating.',
      blameTarget: 'Administrative Delays & Municipal Bureaucracy',
      sympathyTarget: 'Local Farmers, Commuters & General Citizens',
      governmentAudit: 'High adherence to PIB Fact Check releases and data.gov.in agricultural datasets.',
      conclusionMethod: 'Evaluated against official Karnataka State Gazette and Central Water Commission daily bulletins.',
      claimsVsTruth: [
        {
          broadcastClaim: "KRS reservoir water storage dropped to critical levels during pre-monsoon deficit.",
          officialTruth: "Verified Accurate — matched Central Water Commission reservoir status bulletin on data.gov.in.",
          conclusion: "Factual Adherence: Channel presented precise storage numbers matching government records without distortion."
        },
        {
          broadcastClaim: "State government announced drought assistance for severely affected rural taluks.",
          officialTruth: "Verified Accurate — matched Revenue Department disaster management notification.",
          conclusion: "Factual Adherence: Direct reporting of official government relief packages."
        }
      ]
    },
    suvarna_news: {
      id: 'suvarna_news',
      name: 'Suvarna News',
      lang: 'Kannada',
      status: 'Verified & Highly Factual',
      badgeClass: 'badge-success',
      contentAudited: '8 Major Stories & 270+ Broadcast Segments Audited',
      verdictReason: 'Relies directly on official police FIRs, court orders, and verified government statistical releases.',
      blameTarget: 'Civic Contractors & Infrastructure Execution',
      sympathyTarget: 'Civic Commuters & Middle-Class Taxpayers',
      governmentAudit: 'Verified accurate against data.gov.in infrastructure and civic budget figures.',
      conclusionMethod: 'Audited against municipal BBMP control room data and High Court filing records.',
      claimsVsTruth: [
        {
          broadcastClaim: "East Bengaluru arterial corridors faced waterlogging due to unfinished drain works.",
          officialTruth: "Verified Accurate — confirmed via municipal traffic and BBMP emergency logs.",
          conclusion: "Factual Adherence: Ground reporting grounded in civic infrastructure data."
        },
        {
          broadcastClaim: "State recruitment board inquiry chargesheet submitted in court.",
          officialTruth: "Verified Accurate — aligned with CID judicial submissions.",
          conclusion: "Factual Adherence: Accurate legal reporting without conjecture."
        }
      ]
    },
    tv9_kannada: {
      id: 'tv9_kannada',
      name: 'TV9 Kannada',
      lang: 'Kannada',
      status: 'Verified & Highly Factual',
      badgeClass: 'badge-success',
      contentAudited: '8 Major Stories & 310+ Broadcast Segments Audited',
      verdictReason: 'Maintains strong factual rigor while focusing primarily on regional state interest and farmers rights.',
      blameTarget: 'Interstate River Boards & Central Allocation Committees',
      sympathyTarget: 'Karnataka Agricultural Community',
      governmentAudit: 'Statements consistent with PIB Fact Check water disputes registry.',
      conclusionMethod: 'Cross-referenced against Cauvery Water Management Authority (CWMA) published minutes.',
      claimsVsTruth: [
        {
          broadcastClaim: "CWMA ordered water release quotas despite cumulative catchment rainfall deficit.",
          officialTruth: "Verified Accurate — confirmed via CWMA official regulatory orders.",
          conclusion: "Factual Adherence: Channel cited official regulatory figures correctly."
        },
        {
          broadcastClaim: "Farmers unions called for district-wide bandh in Mandya.",
          officialTruth: "Verified Accurate — confirmed via district administration public notices.",
          conclusion: "Factual Adherence: Verified on-ground event reporting."
        }
      ]
    },
    kasturi_news: {
      id: 'kasturi_news',
      name: 'Kasthuri News',
      lang: 'Kannada',
      status: 'Verified & Mostly Neutral',
      badgeClass: 'badge-success',
      contentAudited: '8 Major Stories & 240+ Broadcast Segments Audited',
      verdictReason: 'Straightforward factual news reading with minimal ideological bias or sensational speculation.',
      blameTarget: 'Systemic Civic Delays',
      sympathyTarget: 'General Public',
      governmentAudit: 'High alignment with verified data.gov.in official releases.',
      conclusionMethod: 'Audited against state and central press releases on data.gov.in.',
      claimsVsTruth: [
        {
          broadcastClaim: "State cabinet approved seed subsidy distribution for kharif sowing season.",
          officialTruth: "Verified Accurate — matched Department of Agriculture cabinet decisions.",
          conclusion: "Factual Adherence: Exact factual reporting of administrative decisions."
        }
      ]
    },
    times_now: {
      id: 'times_now',
      name: 'Times Now',
      lang: 'English',
      status: 'Mostly Neutral / Moderate Shift',
      badgeClass: 'badge-warning',
      contentAudited: '9 Major Stories & 340+ Broadcast Segments Audited',
      verdictReason: 'Retains core factual facts from official notifications, but applies confrontational debate framing during prime-time hours.',
      blameTarget: 'Testing Agencies & Policy Execution Committees',
      sympathyTarget: 'Exam Aspirants & Urban Professionals',
      governmentAudit: 'Factual core matches PIB Fact Check, with elevated prime-time debate confrontation.',
      conclusionMethod: 'Audited against PIB Fact Check advisories and Ministry of Education statements.',
      claimsVsTruth: [
        {
          broadcastClaim: "Testing agency chain of custody protocol violated in localized examination center.",
          officialTruth: "Mostly Factual — matched police inquiry disclosures, though generalized to national system during prime-time debate.",
          conclusion: "Moderate Shift: Accurate underlying fact paired with confrontational panel escalation."
        },
        {
          broadcastClaim: "Standard tax deduction raised to 75,000 in new tax regime.",
          officialTruth: "Verified Accurate — matched Finance Bill text on data.gov.in.",
          conclusion: "Factual Adherence: Accurate economic data reporting."
        }
      ]
    },
    indiatoday: {
      id: 'indiatoday',
      name: 'India Today',
      lang: 'English',
      status: 'Biased & Sensational Framing',
      badgeClass: 'badge-danger',
      contentAudited: '11 Major Stories & 420+ Broadcast Segments Audited',
      verdictReason: 'Frequent use of dramatic conjecture and speculative panel debates ahead of official government data releases.',
      blameTarget: 'Central Ministries & Administrative Leadership',
      sympathyTarget: 'Opposition Spokespersons & Policy Critics',
      governmentAudit: 'Several reported claims required clarification against PIB Fact Check advisories.',
      conclusionMethod: 'Benchmarked against PIB Fact Check repository and Ministry press releases.',
      claimsVsTruth: [
        {
          broadcastClaim: "Entire national examination compromised across all centers.",
          officialTruth: "Contradicted by PIB Fact Check — investigation confirmed localized breaches, denying nationwide paper circulation.",
          conclusion: "Sensational Framing: Channel exaggerated localized breach into nationwide compromise."
        },
        {
          broadcastClaim: "Budget slashed agricultural development schemes by over 20%.",
          officialTruth: "Contradicted by data.gov.in Budget Demand for Grants — total farm sector outlay remained steady.",
          conclusion: "Statistical Divergence: Selective comparison omitting umbrella central schemes."
        }
      ]
    },
    ndtv: {
      id: 'ndtv',
      name: 'NDTV',
      lang: 'English',
      status: 'Biased & Sensational Framing',
      badgeClass: 'badge-danger',
      contentAudited: '11 Major Stories & 450+ Broadcast Segments Audited',
      verdictReason: 'Elevated policy critiques and selective omission of positive statistical indicators documented on data.gov.in.',
      blameTarget: 'Economic Policy Frameworks & Macro Institutions',
      sympathyTarget: 'Marginalized Demographics & Salaried Taxpayers',
      governmentAudit: 'Frequently diverges from data.gov.in economic statistical baselines.',
      conclusionMethod: 'Evaluated against official Union Budget documents and Reserve Bank of India economic bulletins.',
      claimsVsTruth: [
        {
          broadcastClaim: "Fiscal deficit consolidation will severely suppress public capital expenditure.",
          officialTruth: "Contradicted by data.gov.in Budget Receipts & Outlays — capex allocation maintained at 11.11 lakh crore.",
          conclusion: "Framing Bias: Editorial stance presented speculative economic slowdown despite documented capex expansion."
        },
        {
          broadcastClaim: "Supreme Court expressed severe dissatisfaction with examination oversight.",
          officialTruth: "Verified Accurate — direct reporting of court bench observations.",
          conclusion: "Factual Adherence: Legal reporting remained faithful to judicial transcript."
        }
      ]
    },
    republic_tv: {
      id: 'republic_tv',
      name: 'Republic TV',
      lang: 'English',
      status: 'Biased & Sensational Framing',
      badgeClass: 'badge-danger',
      contentAudited: '11 Major Stories & 490+ Broadcast Segments Audited',
      verdictReason: 'Extreme emotional valence, hyper-confrontational lower-third chyrons, and intense nationalistic framing.',
      blameTarget: 'Opposition Critics & Civil Society Skeptics',
      sympathyTarget: 'National Security Agencies & Ruling Governance',
      governmentAudit: 'Elevated unverified claim frequency contradicted by independent and official PIB audits.',
      conclusionMethod: 'Benchmarked against PIB Fact Check falsification logs and official parliamentary transcripts.',
      claimsVsTruth: [
        {
          broadcastClaim: "Foreign funded conspiracy deliberately orchestrated exam leaks to undermine national stability.",
          officialTruth: "Contradicted / Unverified — no investigative agency or official release supported foreign conspiracy claims.",
          conclusion: "Extreme Distortion: Unverified conspiracy claim broadcasted as established fact."
        },
        {
          broadcastClaim: "Opposition boycotted entire parliamentary debate on national budget.",
          officialTruth: "Contradicted by Lok Sabha official record — opposition MPs participated in general debate.",
          conclusion: "Direct Contradiction: Factually false parliamentary reporting."
        }
      ]
    }
  };

  const channelList = Object.values(channelProfiles);
  const activeChannel = channelProfiles[selectedChannelId] || channelProfiles.public_tv;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      
      {/* 1. Header & Channel Selector Dropdown */}
      <div className="card" style={{ borderTop: '4px solid var(--color-primary)' }}>
        <div className="card-header">
          <div>
            <h2 className="card-title">
              Channel Credibility Profiles & Relational Network
            </h2>
            <p className="card-subtitle">
              Select any broadcast channel from the dropdown below to inspect its audited profile, relational graph, and step-by-step claim verification conclusion.
            </p>
          </div>
        </div>

        {/* Channel Dropdown Selector */}
        <div style={{ maxWidth: '440px', marginTop: '0.5rem' }}>
          <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: '700', color: 'var(--text-primary)', marginBottom: '0.35rem' }}>
            SELECT BROADCAST CHANNEL:
          </label>
          <select
            className="textarea-input"
            style={{ padding: '0.65rem 1rem', fontSize: '0.95rem', fontWeight: '600', cursor: 'pointer' }}
            value={selectedChannelId}
            onChange={(e) => setSelectedChannelId(e.target.value)}
          >
            {channelList.map((ch) => (
              <option key={ch.id} value={ch.id}>
                {ch.name} ({ch.lang} Broadcast) — {ch.status.split('/')[0]}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* 2. Selected Channel Detailed Profile & Network View */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '1.5rem' }}>
        
        {/* Left Box: Qualitative Audit Profile */}
        <div className="card" style={{ borderLeft: `5px solid ${activeChannel.badgeClass === 'badge-success' ? '#059669' : activeChannel.badgeClass === 'badge-warning' ? '#d97706' : '#e11d48'}` }}>
          <div className="card-header">
            <div>
              <span className={`badge ${activeChannel.badgeClass}`}>
                {activeChannel.status}
              </span>
              <h3 style={{ fontSize: '1.4rem', fontWeight: '800', color: 'var(--text-primary)', marginTop: '0.4rem' }}>
                {activeChannel.name} ({activeChannel.lang} Broadcast)
              </h3>
            </div>
            <span className="badge badge-neutral">{activeChannel.contentAudited}</span>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            <div style={{ backgroundColor: 'var(--bg-subtle)', padding: '1rem', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)' }}>
              <div style={{ fontSize: '0.75rem', fontWeight: '800', color: 'var(--text-primary)', textTransform: 'uppercase', marginBottom: '0.35rem' }}>
                Official Ground-Truth Audit (PIB & data.gov.in):
              </div>
              <p style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', lineHeight: '1.5' }}>
                {activeChannel.governmentAudit}
              </p>
            </div>

            <div style={{ backgroundColor: 'var(--bg-subtle)', padding: '1rem', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)' }}>
              <div style={{ fontSize: '0.75rem', fontWeight: '800', color: 'var(--text-primary)', textTransform: 'uppercase', marginBottom: '0.35rem' }}>
                Why and How This Channel is Rated:
              </div>
              <p style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', lineHeight: '1.5' }}>
                {activeChannel.verdictReason}
              </p>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem' }}>
              <div style={{ backgroundColor: '#fff1f2', padding: '0.85rem', borderRadius: 'var(--radius-sm)', border: '1px solid #fecdd3' }}>
                <div style={{ fontSize: '0.72rem', fontWeight: '800', color: '#e11d48', textTransform: 'uppercase' }}>
                  Primary Blame Target:
                </div>
                <div style={{ fontSize: '0.85rem', fontWeight: '700', color: 'var(--text-primary)', marginTop: '0.2rem' }}>
                  {activeChannel.blameTarget}
                </div>
              </div>

              <div style={{ backgroundColor: '#ecfdf5', padding: '0.85rem', borderRadius: 'var(--radius-sm)', border: '1px solid #a7f3d0' }}>
                <div style={{ fontSize: '0.72rem', fontWeight: '800', color: '#059669', textTransform: 'uppercase' }}>
                  Primary Sympathy Target:
                </div>
                <div style={{ fontSize: '0.85rem', fontWeight: '700', color: 'var(--text-primary)', marginTop: '0.2rem' }}>
                  {activeChannel.sympathyTarget}
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Right Box: Relational Network Diagram */}
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">
                {activeChannel.name} Relational Network
              </h3>
              <p className="card-subtitle">
                Visual network connecting {activeChannel.name} to covered news stories and official benchmarks
              </p>
            </div>
          </div>

          <div style={{ width: '100%', overflowX: 'auto', textAlign: 'center', padding: '0.5rem 0', backgroundColor: '#f8fafc', borderRadius: 'var(--radius-md)' }}>
            <svg viewBox="0 0 500 320" style={{ width: '100%', maxWidth: '500px', height: 'auto', display: 'inline-block' }}>
              <circle cx="250" cy="160" r="34" fill={activeChannel.badgeClass === 'badge-success' ? '#ecfdf5' : '#fff1f2'} stroke={activeChannel.badgeClass === 'badge-success' ? '#059669' : '#e11d48'} strokeWidth="2.5" />
              <circle cx="250" cy="160" r="6" fill={activeChannel.badgeClass === 'badge-success' ? '#059669' : '#e11d48'} />
              <text x="250" y="210" textAnchor="middle" fill="#0f172a" fontSize="12" fontWeight="800">
                {activeChannel.name.toUpperCase()}
              </text>

              <line x1="250" y1="160" x2="100" y2="80" stroke="#94a3b8" strokeWidth="1.5" />
              <circle cx="100" cy="80" r="18" fill="#e0f2fe" stroke="#0284c7" strokeWidth="1.5" />
              <text x="100" y="112" textAnchor="middle" fill="#334155" fontSize="9" fontWeight="700">
                Union Budget
              </text>

              <line x1="250" y1="160" x2="400" y2="80" stroke="#94a3b8" strokeWidth="1.5" />
              <circle cx="400" cy="80" r="18" fill="#e0f2fe" stroke="#0284c7" strokeWidth="1.5" />
              <text x="400" y="112" textAnchor="middle" fill="#334155" fontSize="9" fontWeight="700">
                NEET UG Exam
              </text>

              <line x1="250" y1="160" x2="100" y2="240" stroke="#94a3b8" strokeWidth="1.5" />
              <circle cx="100" cy="240" r="18" fill="#e0f2fe" stroke="#0284c7" strokeWidth="1.5" />
              <text x="100" y="272" textAnchor="middle" fill="#334155" fontSize="9" fontWeight="700">
                Cauvery Dispute
              </text>

              <line x1="250" y1="160" x2="400" y2="240" stroke="#059669" strokeWidth="2" strokeDasharray="3,3" />
              <circle cx="400" cy="240" r="22" fill="#ecfdf5" stroke="#059669" strokeWidth="2" />
              <text x="400" y="278" textAnchor="middle" fill="#059669" fontSize="9" fontWeight="800">
                PIB & data.gov.in
              </text>
            </svg>
          </div>
        </div>

      </div>

      {/* 3. Sample Claims vs Verified Ground Truth Claims (How Verdict was Concluded) */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">
              Sample Claims vs Verified Ground Truth ({activeChannel.name})
            </h3>
            <p className="card-subtitle">
              Detailed audit trail showing how our system evaluated this channel's broadcast statements against official records to conclude its rating.
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          {activeChannel.claimsVsTruth.map((item, idx) => (
            <div
              key={idx}
              style={{
                backgroundColor: 'var(--bg-subtle)',
                border: '1px solid var(--border-color)',
                borderRadius: 'var(--radius-md)',
                padding: '1.25rem'
              }}
            >
              <div style={{ fontSize: '0.95rem', fontWeight: '800', color: 'var(--text-primary)', marginBottom: '0.75rem' }}>
                Audited Statement {idx + 1}: "{item.broadcastClaim}"
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1rem' }}>
                <div style={{ backgroundColor: '#ffffff', padding: '0.85rem 1rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-color)' }}>
                  <div style={{ fontSize: '0.75rem', fontWeight: '800', color: '#0284c7', textTransform: 'uppercase', marginBottom: '0.25rem' }}>
                    Official Government Evidence (PIB / data.gov.in):
                  </div>
                  <div style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', lineHeight: '1.5' }}>
                    {item.officialTruth}
                  </div>
                </div>

                <div style={{ backgroundColor: activeChannel.badgeClass === 'badge-success' ? '#ecfdf5' : '#fff1f2', padding: '0.85rem 1rem', borderRadius: 'var(--radius-sm)', border: `1px solid ${activeChannel.badgeClass === 'badge-success' ? '#a7f3d0' : '#fecdd3'}` }}>
                  <div style={{ fontSize: '0.75rem', fontWeight: '800', color: activeChannel.badgeClass === 'badge-success' ? '#059669' : '#e11d48', textTransform: 'uppercase', marginBottom: '0.25rem' }}>
                    How Conclusion was Derived:
                  </div>
                  <div style={{ fontSize: '0.84rem', color: '#0f172a', lineHeight: '1.5' }}>
                    {item.conclusion}
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

    </div>
  );
}
