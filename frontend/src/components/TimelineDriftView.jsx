import React, { useState } from 'react';

export default function TimelineDriftView() {
  const [selectedChannel, setSelectedChannel] = useState('republic_tv');
  const [selectedStory, setSelectedStory] = useState('neet');

  const storyMilestones = {
    neet: {
      title: "NEET UG 2024 Exam Controversy",
      stages: [
        { stage: "Stage 1: Day 1 Breaking Alert", time: "Day 1 (Breaking)", stance: "Sensational Blame on Testing Agency", summary: "High conflict framing questioning central examination protocols." },
        { stage: "Stage 2: Day 3 Supreme Court Petition", time: "Day 3 (Judicial)", stance: "Shift toward Student Sympathy", summary: "Reframed coverage around affected student distress and court hearings." },
        { stage: "Stage 3: Day 7 CBI Investigation", time: "Day 7 (Institutional)", stance: "Institutional Investigation Focus", summary: "Aligned reports with official CBI disclosures and police chargesheets." }
      ]
    },
    budget: {
      title: "Union Budget 2024 Fiscal Slabs",
      stages: [
        { stage: "Stage 1: Day 1 Speech Live Broadcast", time: "Day 1 (Speech)", stance: "Macro Economic Headline Analysis", summary: "Direct reading of tax slabs and fiscal deficit targets from budget speech." },
        { stage: "Stage 2: Day 2 Sectoral Allocation Review", time: "Day 2 (Industry)", stance: "Middle-Class & Industry Reaction", summary: "Debates focusing on salaried taxpayer deductions vs corporate tax cuts." },
        { stage: "Stage 3: Day 5 Parliamentary Discussion", time: "Day 5 (Debate)", stance: "Political Opposition vs Treasury Defense", summary: "Partisan analysis of state-level capital expenditure allocations." }
      ]
    }
  };

  const current = storyMilestones[selectedStory] || storyMilestones.neet;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      
      {/* 1. Header */}
      <div className="card" style={{ borderTop: '4px solid var(--color-primary)' }}>
        <div className="card-header">
          <div>
            <h2 className="card-title">
              Media Framing Drift Across Story Lifecycles
            </h2>
            <p className="card-subtitle">
              Observe how broadcast narrative angles evolve from initial breaking speculation to institutional and factual baselines over multi-day coverage.
            </p>
          </div>
        </div>

        {/* Story Selector Buttons */}
        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginTop: '0.5rem' }}>
          <button
            type="button"
            className={`btn btn-outline ${selectedStory === 'neet' ? 'active' : ''}`}
            onClick={() => setSelectedStory('neet')}
          >
            NEET UG Exam Controversy
          </button>
          <button
            type="button"
            className={`btn btn-outline ${selectedStory === 'budget' ? 'active' : ''}`}
            onClick={() => setSelectedStory('budget')}
          >
            Union Budget 2024
          </button>
        </div>
      </div>

      {/* 2. Timeline Progression Cards */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">
              {current.title} — Narrative Evolution Timeline
            </h3>
            <p className="card-subtitle">
              Chronological framing shifts across broadcast milestones
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', marginTop: '0.5rem' }}>
          {current.stages.map((st, idx) => (
            <div
              key={idx}
              style={{
                display: 'flex',
                alignItems: 'flex-start',
                gap: '1rem',
                backgroundColor: 'var(--bg-subtle)',
                border: '1px solid var(--border-color)',
                borderRadius: 'var(--radius-md)',
                padding: '1.25rem'
              }}
            >
              <div style={{
                width: '36px',
                height: '36px',
                borderRadius: '50%',
                backgroundColor: 'var(--color-primary)',
                color: '#ffffff',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontWeight: '800',
                fontSize: '0.9rem',
                flexShrink: 0
              }}>
                {idx + 1}
              </div>

              <div style={{ flex: 1 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap' }}>
                  <span style={{ fontSize: '1rem', fontWeight: '800', color: 'var(--text-primary)' }}>
                    {st.stage}
                  </span>
                  <span className="badge badge-neutral" style={{ fontSize: '0.75rem' }}>
                    {st.time}
                  </span>
                </div>

                <div style={{ fontSize: '0.88rem', fontWeight: '700', color: 'var(--color-primary)', marginTop: '0.35rem' }}>
                  Framing Stance: {st.stance}
                </div>

                <div style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', marginTop: '0.25rem', lineHeight: '1.5' }}>
                  {st.summary}
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

    </div>
  );
}
