import React, { useState } from 'react';

export default function ChyronDivergenceView() {
  const [selectedCase, setSelectedCase] = useState('case_budget');

  const cases = [
    {
      id: 'case_budget',
      title: 'Union Budget 2024 (Republic TV vs NDTV)',
      event: 'Union Budget',
      chyronText: 'BREAKING: HISTORIC TAX REVOLUTION! MIDDLE CLASS CELEBRATES RECORD BONANZA AS REFORMS CRUSH INFLATION!',
      audioTranscript: 'The Finance Minister presented the budget with revised tax slab rates under the new income tax regime, offering standard deductions while preserving capital expenditure allocations.',
      sensationalismScore: 0.88,
      divergenceCategory: 'High Sensational Hyperbole in Chyron vs Analytical Spoken Report',
      blameTarget: 'Opposition Cynics / Systemic Inefficiency',
      sympathyTarget: 'Middle Class Taxpayers',
      airtime: { closeUp: 45, wide: 35, reaction: 20 }
    },
    {
      id: 'case_neet',
      title: 'NEET UG Exam Row (Times Now vs India Today)',
      event: 'NEET UG Exam Controversy',
      chyronText: 'EXPLOSIVE: NATIONWIDE MAFIA SCAM EXPOSED! MILLIONS OF STUDENTS IN CHAOS AS OPPOSITION SLAMS SYSTEMIC COLLAPSE!',
      audioTranscript: 'The Supreme Court heard petitions alleging question paper irregularities at specific testing centers in Bihar and Gujarat, directing the testing agency to furnish data logs.',
      sensationalismScore: 0.82,
      divergenceCategory: 'Aggressive Conflict Framing in Chyron vs Measured Judicial Context in Audio',
      blameTarget: 'Testing Agency & Local Mafias',
      sympathyTarget: 'Aspiring Medical Students',
      airtime: { closeUp: 38, wide: 42, reaction: 20 }
    },
    {
      id: 'case_cauvery',
      title: 'Cauvery Water Allocation (TV9 Kannada vs Public TV)',
      event: 'Cauvery Water Dispute',
      chyronText: 'BREAKING: ಕಾವೇರಿ ನೀರಿಗಾಗಿ ಕನ್ನಡಿಗರ ರಣಕಹಳೆ! ತಮಿಳುನಾಡಿಗೆ ನೀರು ಬಿಡದಂತೆ ರೈತರ ಉಗ್ರ ಹೋರಾಟ!',
      audioTranscript: 'ಕಾವೇರಿ ನೀರು ನಿರ್ವಹಣಾ ಪ್ರಾಧಿಕಾರದ ಆದೇಶದಂತೆ ಅಣೆಕಟ್ಟುಗಳಿಂದ ನೀರು ಹರಿಸುವುದನ್ನು ವಿರೋಧಿಸಿ ಮಂಡ್ಯ ಮತ್ತು ಮೈಸೂರು ಭಾಗದಲ್ಲಿ ರೈತ ಸಂಘಟನೆಗಳು ಪ್ರತಿಭಟನೆ ನಡೆಸುತ್ತಿವೆ.',
      sensationalismScore: 0.76,
      divergenceCategory: 'High Valence Emotional Ticker vs Ground Fact Coverage',
      blameTarget: 'Neighboring State Demand & Central CWMA',
      sympathyTarget: 'Karnataka Farmers & Bengaluru Citizens',
      airtime: { closeUp: 52, wide: 36, reaction: 12 }
    }
  ];

  const current = cases.find((c) => c.id === selectedCase) || cases[0];

  return (
    <div className="panel">
      <div className="panel-header">
        <div>
          <div className="panel-title">
            <span>⚡</span> Chyron Ticker vs Spoken Transcript Divergence
          </div>
          <div className="panel-subtitle">
            Comparative multi-modal analysis between visual OCR chyron text and spoken audio transcripts
          </div>
        </div>
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          {cases.map((c) => (
            <button
              key={c.id}
              className={`btn btn-outline ${selectedCase === c.id ? 'btn-active' : ''}`}
              style={{ padding: '0.4rem 0.8rem', fontSize: '0.75rem' }}
              onClick={() => setSelectedCase(c.id)}
            >
              {c.event}
            </button>
          ))}
        </div>
      </div>

      <div className="dashboard-grid-2">
        {/* Chyron Ticker Box */}
        <div style={{
          background: 'rgba(244, 63, 94, 0.05)',
          border: '1px solid rgba(244, 63, 94, 0.25)',
          borderRadius: 'var(--radius-md)',
          padding: '1.25rem'
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
            <span className="badge badge-rose">Visual Chyron / Ticker OCR</span>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Lower-Third Banner</span>
          </div>
          <div style={{
            fontSize: '1rem',
            fontWeight: '800',
            color: '#f8fafc',
            lineHeight: 1.4,
            marginBottom: '1rem',
            fontFamily: 'var(--font-sans)',
            letterSpacing: '0.02em',
            background: 'rgba(0, 0, 0, 0.3)',
            padding: '1rem',
            borderRadius: 'var(--radius-sm)'
          }}>
            {current.chyronText}
          </div>
          <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
            Sensationalism Index: <strong style={{ color: '#fb7185' }}>{(current.sensationalismScore * 100).toFixed(0)}% (High Valence)</strong>
          </div>
        </div>

        {/* Audio Transcript Box */}
        <div style={{
          background: 'rgba(56, 189, 248, 0.05)',
          border: '1px solid rgba(56, 189, 248, 0.25)',
          borderRadius: 'var(--radius-md)',
          padding: '1.25rem'
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
            <span className="badge badge-cyan">Whisper Audio Transcript</span>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Spoken Narration</span>
          </div>
          <div style={{
            fontSize: '0.95rem',
            color: '#f8fafc',
            lineHeight: 1.5,
            marginBottom: '1rem',
            background: 'rgba(0, 0, 0, 0.3)',
            padding: '1rem',
            borderRadius: 'var(--radius-sm)'
          }}>
            "{current.audioTranscript}"
          </div>
          <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
            Linguistic Tone: <strong style={{ color: '#38bdf8' }}>Factual / Contextual Reporting</strong>
          </div>
        </div>
      </div>

      {/* Divergence Metrics & Actor Attribution */}
      <div className="dashboard-grid-3">
        <div style={{
          background: 'rgba(15, 23, 42, 0.5)',
          padding: '1rem',
          borderRadius: 'var(--radius-md)',
          border: '1px solid var(--border-subtle)'
        }}>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: '0.25rem' }}>DIVERGENCE PATTERN</div>
          <div style={{ fontSize: '0.9rem', fontWeight: '700', color: '#f8fafc' }}>
            {current.divergenceCategory}
          </div>
        </div>

        <div style={{
          background: 'rgba(15, 23, 42, 0.5)',
          padding: '1rem',
          borderRadius: 'var(--radius-md)',
          border: '1px solid var(--border-subtle)'
        }}>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: '0.25rem' }}>PRIMARY BLAME TARGET</div>
          <div style={{ fontSize: '0.9rem', fontWeight: '700', color: '#fb7185' }}>
            ⚠️ {current.blameTarget}
          </div>
        </div>

        <div style={{
          background: 'rgba(15, 23, 42, 0.5)',
          padding: '1rem',
          borderRadius: 'var(--radius-md)',
          border: '1px solid var(--border-subtle)'
        }}>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: '0.25rem' }}>PRIMARY SYMPATHY TARGET</div>
          <div style={{ fontSize: '0.9rem', fontWeight: '700', color: '#34d399' }}>
            🤝 {current.sympathyTarget}
          </div>
        </div>
      </div>
    </div>
  );
}
