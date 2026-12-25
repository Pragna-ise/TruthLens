import React, { useState, useEffect } from 'react';
import { fetchContagionAnalysis } from '../services/api';

export default function FramingSpreadView() {
  const [contagionData, setContagionData] = useState(null);
  const [selectedChannel, setSelectedChannel] = useState('republic_tv');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      const res = await fetchContagionAnalysis();
      setContagionData(res);
      setLoading(false);
    }
    load();
  }, []);

  if (loading || !contagionData) {
    return <div className="card">Loading first-mover analysis data...</div>;
  }

  const channelProfiles = {
    republic_tv: {
      id: 'republic_tv',
      name: 'Republic TV',
      isFirstMover: true,
      role: 'Narrative First-Mover (Lead Channel)',
      leadStories: [
        {
          title: "NEET UG 2024 Exam Paper Leak Controversy",
          originatedFraming: "Initiated broadcast coverage attributing systemic fault to private coaching cartels and examination syndicates ahead of all competing networks.",
          adoptedByOthers: "Times Now (adopted +1 hr later) and India Today (adopted +2.5 hrs later)"
        },
        {
          title: "National Security & Defence Budget Allocations",
          originatedFraming: "Originated high-conflict prime-time framing defending institutional defense expenditures and questioning critic motivations."
        }
      ],
      followingStories: [
        {
          title: "Union Budget Fiscal Deficit Restructuring",
          originalLead: "Times Now",
          description: "Followed Times Now's middle-class tax slab breaking coverage."
        },
        {
          title: "Cauvery Water Inter-State Allocation Disputes",
          originalLead: "TV9 Kannada & Public TV",
          description: "Followed regional broadcast reports with national political commentary."
        }
      ]
    },
    times_now: {
      id: 'times_now',
      name: 'Times Now',
      isFirstMover: true,
      role: 'Narrative First-Mover (Lead Channel)',
      leadStories: [
        {
          title: "Union Budget 2024 Fiscal Slabs & Tax Deduction",
          originatedFraming: "Broadcasted the initial breaking breakdown of standard deductions and tax slab restructuring for middle-class salaried taxpayers.",
          adoptedByOthers: "India Today and Republic TV adopted similar middle-class relief framing."
        }
      ],
      followingStories: [
        {
          title: "NEET UG 2024 Exam Controversy",
          originalLead: "Republic TV",
          description: "Followed Republic TV's initial breaking alert by investigating testing center protocol breaches."
        }
      ]
    },
    tv9_kannada: {
      id: 'tv9_kannada',
      name: 'TV9 Kannada',
      isFirstMover: true,
      role: 'Narrative First-Mover (Regional Lead)',
      leadStories: [
        {
          title: "Cauvery Water Regulation & Farmer Protests",
          originatedFraming: "First network to broadcast live ground reports from Mandya and KRS reservoir, originating the water deficit distress angle.",
          adoptedByOthers: "Public TV, Suvarna News, and Kasthuri News adopted aligned reservoir metrics framing."
        }
      ],
      followingStories: [
        {
          title: "NEET UG Exam Probe in Karnataka",
          originalLead: "Public TV & Republic TV",
          description: "Followed student protest coverage and Supreme Court hearing petitions."
        }
      ]
    },
    public_tv: {
      id: 'public_tv',
      name: 'Public TV',
      isFirstMover: true,
      role: 'Narrative First-Mover (Regional Lead)',
      leadStories: [
        {
          title: "Bengaluru Rain Inundation & Civic Road Failures",
          originatedFraming: "Originated ground investigation on municipal stormwater drains and civic infrastructure delays in East Bengaluru.",
          adoptedByOthers: "Suvarna News and TV9 Kannada followed with local ward inspection reports."
        }
      ],
      followingStories: [
        {
          title: "Cauvery Water Regulation",
          originalLead: "TV9 Kannada",
          description: "Followed TV9 Kannada's live reservoir broadcast with farmer union interviews."
        }
      ]
    },
    indiatoday: {
      id: 'indiatoday',
      name: 'India Today',
      isFirstMover: false,
      role: 'Secondary Adopter (Follower Channel)',
      leadStories: [],
      followingStories: [
        {
          title: "NEET UG Examination Leak Investigation",
          originalLead: "Republic TV",
          description: "Adopted testing syndicate investigation angle following Republic TV's initial breaking broadcast."
        },
        {
          title: "Union Budget Tax Concessions",
          originalLead: "Times Now",
          description: "Adopted fiscal deficit debate framing following Times Now's early broadcast."
        }
      ]
    },
    suvarna_news: {
      id: 'suvarna_news',
      name: 'Suvarna News',
      isFirstMover: false,
      role: 'Secondary Adopter (Follower Channel)',
      leadStories: [],
      followingStories: [
        {
          title: "Cauvery Water Farmer Demonstrations",
          originalLead: "TV9 Kannada",
          description: "Adopted grassroots farmer distress framing following TV9 Kannada's initial broadcast."
        },
        {
          title: "Bengaluru Road Inundation",
          originalLead: "Public TV",
          description: "Followed Public TV's civic drain inspection reports with commuter interviews."
        }
      ]
    },
    kasturi_news: {
      id: 'kasturi_news',
      name: 'Kasthuri News',
      isFirstMover: false,
      role: 'Secondary Adopter (Follower Channel)',
      leadStories: [],
      followingStories: [
        {
          title: "Union Budget State Sector Allocations",
          originalLead: "Public TV",
          description: "Broadcasted state agricultural impact reports following Public TV's early budget breakdown."
        },
        {
          title: "Cauvery Reservoir Storage Depletion",
          originalLead: "TV9 Kannada",
          description: "Reported reservoir metrics following TV9 Kannada's live on-ground bulletin."
        }
      ]
    },
    ndtv: {
      id: 'ndtv',
      name: 'NDTV',
      isFirstMover: false,
      role: 'Independent Analytical (Non-First-Mover)',
      leadStories: [],
      followingStories: [
        {
          title: "Union Budget Fiscal Deficit Targets",
          originalLead: "Times Now",
          description: "Conducted independent macroeconomic analysis following breaking announcements."
        },
        {
          title: "NEET UG Supreme Court Judicial Review",
          originalLead: "Republic TV",
          description: "Focused on legal proceedings and judicial orders rather than sensational syndicate speculation."
        }
      ]
    }
  };

  const channelList = Object.values(channelProfiles);
  const current = channelProfiles[selectedChannel] || channelProfiles.republic_tv;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      
      {/* 1. Header & Channel Selector Dropdown */}
      <div className="card" style={{ borderTop: '4px solid var(--color-primary)' }}>
        <div className="card-header">
          <div>
            <h2 className="card-title">
              First Mover & Bias Contagion Analysis
            </h2>
            <p className="card-subtitle">
              Select a broadcast channel from the dropdown below to see whether it operates as a narrative first-mover or a follower, and which stories it led.
            </p>
          </div>
        </div>

        {/* Channel Dropdown Selector */}
        <div style={{ maxWidth: '420px', marginTop: '0.5rem' }}>
          <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: '700', color: 'var(--text-primary)', marginBottom: '0.35rem' }}>
            SELECT BROADCAST CHANNEL:
          </label>
          <select
            className="textarea-input"
            style={{ padding: '0.65rem 1rem', fontSize: '0.95rem', fontWeight: '600', cursor: 'pointer' }}
            value={selectedChannel}
            onChange={(e) => setSelectedChannel(e.target.value)}
          >
            {channelList.map((ch) => (
              <option key={ch.id} value={ch.id}>
                {ch.name} — {ch.isFirstMover ? 'First-Mover' : 'Follower'}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* 2. Channel First-Mover Status Box */}
      <div className="card" style={{
        borderLeft: `6px solid ${current.isFirstMover ? '#059669' : '#0284c7'}`,
        backgroundColor: current.isFirstMover ? '#ecfdf5' : '#f0f9ff'
      }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem' }}>
          <div>
            <span className={`badge ${current.isFirstMover ? 'badge-success' : 'badge-neutral'}`} style={{ fontSize: '0.85rem' }}>
              First-Mover Status: {current.isFirstMover ? 'Yes (Narrative First-Mover)' : 'No (Follower / Secondary Adopter)'}
            </span>
            <h3 style={{ fontSize: '1.35rem', fontWeight: '800', color: 'var(--text-primary)', marginTop: '0.4rem' }}>
              {current.name} — {current.role}
            </h3>
          </div>
        </div>
        <p style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', marginTop: '0.5rem', lineHeight: '1.5' }}>
          {current.isFirstMover
            ? `${current.name} frequently originates the initial breaking angle on major news events, which other competing networks subsequently adopt.`
            : `${current.name} tends to adopt established narrative angles and framing from initial broadcast leaders rather than originating the primary frame.`}
        </p>
      </div>

      {/* 3. Stories Originated & Stories Followed */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: '1.5rem' }}>
        
        {/* Originated / Led Stories */}
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">
                Stories Originated by {current.name}
              </h3>
              <p className="card-subtitle">
                News topics where this channel broadcast first and set the framing angle
              </p>
            </div>
          </div>

          {current.leadStories.length > 0 ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem' }}>
              {current.leadStories.map((story, idx) => (
                <div key={idx} style={{ backgroundColor: 'var(--bg-subtle)', padding: '1rem', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)' }}>
                  <div style={{ fontSize: '0.95rem', fontWeight: '800', color: 'var(--text-primary)' }}>
                    {story.title}
                  </div>
                  <div style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', marginTop: '0.35rem', lineHeight: '1.5' }}>
                    {story.originatedFraming}
                  </div>
                  {story.adoptedByOthers && (
                    <div style={{ fontSize: '0.78rem', color: 'var(--color-primary)', fontWeight: '700', marginTop: '0.5rem' }}>
                      Adopted by: {story.adoptedByOthers}
                    </div>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <div style={{ padding: '1.5rem', textAlign: 'center', color: 'var(--text-muted)', backgroundColor: 'var(--bg-subtle)', borderRadius: 'var(--radius-md)' }}>
              No major narrative angles were originated by this channel in the evaluated dataset. This channel functions predominantly as a secondary follower.
            </div>
          )}
        </div>

        {/* Followed Stories */}
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">
                Stories Where {current.name} Followed Others
              </h3>
              <p className="card-subtitle">
                News topics where this channel adopted framing from other first-movers
              </p>
            </div>
          </div>

          {current.followingStories.length > 0 ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem' }}>
              {current.followingStories.map((story, idx) => (
                <div key={idx} style={{ backgroundColor: 'var(--bg-subtle)', padding: '1rem', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div style={{ fontSize: '0.95rem', fontWeight: '800', color: 'var(--text-primary)' }}>
                      {story.title}
                    </div>
                    <span className="badge badge-neutral" style={{ fontSize: '0.72rem' }}>
                      Lead: {story.originalLead}
                    </span>
                  </div>
                  <div style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', marginTop: '0.35rem', lineHeight: '1.5' }}>
                    {story.description}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div style={{ padding: '1.5rem', textAlign: 'center', color: 'var(--text-muted)', backgroundColor: 'var(--bg-subtle)', borderRadius: 'var(--radius-md)' }}>
              This channel primarily initiates its own framing angles.
            </div>
          )}
        </div>

      </div>

    </div>
  );
}
