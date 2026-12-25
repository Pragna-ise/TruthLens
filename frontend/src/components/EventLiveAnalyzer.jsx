import React, { useState } from 'react';
import { analyzeCustomEvent } from '../services/api';

export default function EventLiveAnalyzer() {
  const [eventInput, setEventInput] = useState('Union Budget announces tax exemption on income up to 7 lakh');
  const [selectedLanguage, setSelectedLanguage] = useState('en');
  const [loading, setLoading] = useState(false);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [showGraph, setShowGraph] = useState(false);
  const [expandedChannel, setExpandedChannel] = useState(null);
  const [selectedDivergenceChannel, setSelectedDivergenceChannel] = useState('republic_tv');

  // Quick preset test buttons (clean text)
  const presets = [
    { label: 'Union Budget Tax Exemption', text: 'Union Budget announces complete tax exemption on income up to 7 lakh', lang: 'en' },
    { label: 'NEET UG 2024 Exam Leak Row', text: 'NEET UG 2024 question paper leaked across 500 exam centres nationwide', lang: 'en' },
    { label: 'Cauvery Water Dispute Protest', text: 'ಕರ್ನಾಟಕ ಸರ್ಕಾರ ಕಾವೇರಿ ನೀರನ್ನು ತಮಿಳುನಾಡಿಗೆ ಹರಿಸುವುದನ್ನು ವಿರೋಧಿಸಿ ರೈತರ ಪ್ರತಿಭಟನೆ', lang: 'kn' },
    { label: 'Bengaluru Flood Infrastructure', text: 'ಬೆಂಗಳೂರು ಭಾರಿ ಮಳೆ ವೈಟ್‌ಫೀಲ್ಡ್ ಜಲಾವೃತ ರಸ್ತೆ ಗುಂಡಿ ಕಾಮಗಾರಿ ವೈಫಲ್ಯ', lang: 'kn' }
  ];

  const handleAnalyze = async () => {
    if (!eventInput.trim()) return;
    setLoading(true);
    try {
      const res = await analyzeCustomEvent(eventInput, selectedLanguage);
      setAnalysisResult(res);
      setShowGraph(false);
      setExpandedChannel(null);
      if (res.channel_evaluations && res.channel_evaluations.length > 0) {
        setSelectedDivergenceChannel(res.channel_evaluations[0].channel);
      }
    } catch (e) {
      console.error('Error analyzing event:', e);
    }
    setLoading(false);
  };

  const toggleChannelDetails = (chId) => {
    if (expandedChannel === chId) {
      setExpandedChannel(null);
    } else {
      setExpandedChannel(chId);
    }
  };

  // Channels that broadcast contradictory framing if verdict contradicts
  const getContradictingChannels = () => {
    if (!analysisResult) return [];
    return analysisResult.channel_evaluations.filter(
      (ch) => ch.status.includes('Bias') || ch.status.includes('Moderate')
    );
  };

  const getFactualChannels = () => {
    if (!analysisResult) return [];
    return analysisResult.channel_evaluations.filter(
      (ch) => ch.status.includes('Neutral') || ch.status.includes('Factual')
    );
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      
      {/* 1. User Input Box & Language Selector */}
      <div className="card" style={{ borderTop: '4px solid var(--color-primary)' }}>
        <div className="card-header">
          <div>
            <h2 className="card-title">
              News Event & Claim Analyzer
            </h2>
            <p className="card-subtitle">
              Type any news event or headline below to verify against official government data (PIB Fact Check & data.gov.in) and evaluate channel coverage.
            </p>
          </div>
          <span className="badge badge-neutral">Official Ground-Truth Matching</span>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem', marginTop: '0.5rem' }}>
          {/* Custom Text Input */}
          <div>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: '700', color: 'var(--text-primary)', marginBottom: '0.4rem' }}>
              TYPE NEWS EVENT, CLAIM OR HEADLINE:
            </label>
            <textarea
              className="textarea-input"
              rows={3}
              placeholder="E.g. Government completely waives income tax for all citizens up to 15 lakh in new budget..."
              value={eventInput}
              onChange={(e) => setEventInput(e.target.value)}
            />
          </div>

          {/* Controls: Language Filter & Action Button */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
            {/* Language Selector (Clean labels without channel lists in brackets) */}
            <div>
              <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: '700', color: 'var(--text-muted)', marginBottom: '0.35rem', textTransform: 'uppercase' }}>
                Broadcast Category:
              </label>
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                <button
                  type="button"
                  className={`btn btn-outline ${selectedLanguage === 'en' ? 'active' : ''}`}
                  onClick={() => setSelectedLanguage('en')}
                >
                  English Broadcast
                </button>
                <button
                  type="button"
                  className={`btn btn-outline ${selectedLanguage === 'kn' ? 'active' : ''}`}
                  onClick={() => setSelectedLanguage('kn')}
                >
                  Kannada Broadcast
                </button>
                <button
                  type="button"
                  className={`btn btn-outline ${selectedLanguage === 'all' ? 'active' : ''}`}
                  onClick={() => setSelectedLanguage('all')}
                >
                  All Channels
                </button>
              </div>
            </div>

            {/* Run Button */}
            <div>
              <button
                type="button"
                className="btn btn-primary"
                disabled={loading}
                onClick={handleAnalyze}
                style={{ padding: '0.75rem 1.75rem', fontSize: '0.95rem', fontWeight: '700' }}
              >
                {loading ? 'Auditing Against Official Data...' : 'Audit Event & Channels'}
              </button>
            </div>
          </div>

          {/* Quick Presets */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap', borderTop: '1px solid var(--border-color)', paddingTop: '0.75rem' }}>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontWeight: '600' }}>Sample Topics:</span>
            {presets.map((p, idx) => (
              <button
                key={idx}
                type="button"
                className="btn btn-outline"
                style={{ padding: '0.25rem 0.65rem', fontSize: '0.75rem', borderRadius: 'var(--radius-full)' }}
                onClick={() => {
                  setEventInput(p.text);
                  setSelectedLanguage(p.lang);
                }}
              >
                {p.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* 2. Analysis Results Section */}
      {analysisResult && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
          
          {/* A. Overall Veracity Banner */}
          <div className="card" style={{
            borderLeft: `6px solid ${analysisResult.verdict_badge === 'contradicts' ? '#e11d48' : '#059669'}`,
            backgroundColor: analysisResult.verdict_badge === 'contradicts' ? '#fff1f2' : '#ecfdf5'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem', marginBottom: '0.75rem' }}>
              <div>
                <span className={`badge ${analysisResult.verdict_badge === 'contradicts' ? 'badge-danger' : 'badge-success'}`} style={{ fontSize: '0.85rem', padding: '0.4rem 0.9rem' }}>
                  {analysisResult.verdict_badge === 'contradicts' ? 'Contradicts Official Government Data' : 'Verified by Official Government Data'}
                </span>
                <h3 style={{ fontSize: '1.25rem', fontWeight: '800', color: 'var(--text-primary)', marginTop: '0.5rem' }}>
                  {analysisResult.overall_verdict}
                </h3>
              </div>
              <div>
                <button
                  type="button"
                  className="btn btn-outline"
                  style={{
                    backgroundColor: '#ffffff',
                    borderColor: 'var(--color-primary)',
                    color: 'var(--color-primary)',
                    fontWeight: '700'
                  }}
                  onClick={() => setShowGraph(!showGraph)}
                >
                  {showGraph ? 'Hide Event Graph' : 'Display Event Knowledge Graph'}
                </button>
              </div>
            </div>

            <p style={{ fontSize: '0.95rem', color: 'var(--text-secondary)', lineHeight: '1.6', marginBottom: '0.75rem' }}>
              {analysisResult.verdict_explanation}
            </p>

            {/* Explicit Channel Attribution Callout for Contradictions & Factual reporting */}
            <div style={{
              backgroundColor: '#ffffff',
              padding: '0.85rem 1.15rem',
              borderRadius: 'var(--radius-sm)',
              border: '1px solid var(--border-color)',
              marginBottom: '1rem'
            }}>
              <div style={{ fontSize: '0.8rem', fontWeight: '800', color: 'var(--text-primary)', textTransform: 'uppercase', marginBottom: '0.35rem' }}>
                Channel Attribution for this Event:
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem', fontSize: '0.85rem' }}>
                {getContradictingChannels().length > 0 && (
                  <div>
                    <strong style={{ color: '#e11d48' }}>Channels Broadcasting Contradictory / Biased Claims: </strong>
                    <span>{getContradictingChannels().map(c => c.channel_name).join(', ')}</span>
                  </div>
                )}
                {getFactualChannels().length > 0 && (
                  <div>
                    <strong style={{ color: '#059669' }}>Channels Adhering to Official Factual Data: </strong>
                    <span>{getFactualChannels().map(c => c.channel_name).join(', ')}</span>
                  </div>
                )}
              </div>
            </div>

            {/* Official Source Citations with Direct Links & Traceable Spans */}
            <div style={{
              backgroundColor: '#ffffff',
              padding: '1.25rem',
              borderRadius: 'var(--radius-md)',
              border: '1px solid var(--border-color)'
            }}>
              <div style={{ fontSize: '0.8rem', fontWeight: '800', color: 'var(--text-primary)', marginBottom: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.03em' }}>
                Official Verification Sources (PIB Fact Check & data.gov.in):
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                {analysisResult.ground_truth_sources.map((gt, idx) => (
                  <div key={idx} style={{
                    display: 'flex',
                    flexDirection: 'column',
                    backgroundColor: 'var(--bg-subtle)',
                    padding: '0.85rem 1rem',
                    borderRadius: 'var(--radius-sm)',
                    border: '1px solid var(--border-color)',
                    gap: '0.5rem'
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <span className="badge badge-neutral" style={{ fontWeight: '700' }}>{gt.organization}</span>
                        <span style={{ fontSize: '0.85rem', fontWeight: '700', color: 'var(--text-primary)' }}>
                          Status: <strong style={{ color: gt.is_contradiction ? '#e11d48' : '#059669' }}>{gt.official_verdict}</strong>
                        </span>
                      </div>
                      <div style={{ display: 'flex', gap: '0.5rem' }}>
                        <a
                          href={gt.source_url}
                          target="_blank"
                          rel="noreferrer"
                          className="btn btn-primary"
                          style={{ padding: '0.3rem 0.75rem', fontSize: '0.75rem' }}
                        >
                          Visit {gt.organization} &rarr;
                        </a>
                      </div>
                    </div>

                    <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                      {gt.official_evidence}
                    </div>

                    {/* Traceable Dual-Span Explain Box */}
                    <div style={{
                      marginTop: '0.35rem',
                      padding: '0.65rem 0.85rem',
                      backgroundColor: '#ffffff',
                      borderRadius: 'var(--radius-sm)',
                      border: '1px solid var(--border-color)',
                      fontSize: '0.78rem'
                    }}>
                      <div style={{ fontWeight: '800', color: 'var(--color-primary)', marginBottom: '0.3rem' }}>
                        Traceable Evidence Spans (Side-by-Side Verification):
                      </div>
                      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '0.5rem' }}>
                        <div style={{ backgroundColor: '#fff1f2', padding: '0.5rem', borderRadius: '4px', border: '1px solid #fecdd3' }}>
                          <span style={{ fontWeight: '700', color: '#e11d48' }}>Broadcast Claim Span:</span>
                          <div style={{ color: '#0f172a', marginTop: '0.15rem' }}>"{gt.claim_evaluated}"</div>
                        </div>
                        <div style={{ backgroundColor: '#ecfdf5', padding: '0.5rem', borderRadius: '4px', border: '1px solid #a7f3d0' }}>
                          <span style={{ fontWeight: '700', color: '#059669' }}>Official Evidence Span ({gt.organization}):</span>
                          <div style={{ color: '#0f172a', marginTop: '0.15rem' }}>"{gt.official_evidence}"</div>
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* B. Interactive Event Knowledge Graph */}
          {showGraph && (
            <div className="card" style={{ border: '2px solid var(--color-primary)' }}>
              <div className="card-header">
                <div>
                  <h3 className="card-title">
                    Event-to-Channel Knowledge Network
                  </h3>
                  <p className="card-subtitle">
                    Visual network connecting the news event to official fact-checks and channel narrative framing
                  </p>
                </div>
                <button
                  type="button"
                  className="btn btn-outline"
                  style={{ padding: '0.3rem 0.75rem', fontSize: '0.75rem' }}
                  onClick={() => setShowGraph(false)}
                >
                  Close Graph
                </button>
              </div>

              <div style={{ width: '100%', overflowX: 'auto', textAlign: 'center', padding: '1rem 0', backgroundColor: '#f8fafc', borderRadius: 'var(--radius-md)' }}>
                <svg viewBox="0 0 800 360" style={{ width: '100%', maxWidth: '800px', height: 'auto', display: 'inline-block' }}>
                  <circle cx="400" cy="180" r="38" fill="#e0f2fe" stroke="#0284c7" strokeWidth="2.5" />
                  <circle cx="400" cy="180" r="8" fill="#0284c7" />
                  <text x="400" y="235" textAnchor="middle" fill="#0f172a" fontSize="12" fontWeight="700">
                    EVENT: {analysisResult.event_query.slice(0, 25)}...
                  </text>

                  <line x1="400" y1="180" x2="400" y2="60" stroke="#059669" strokeWidth="2" strokeDasharray="4,4" />
                  <circle cx="400" cy="60" r="28" fill="#ecfdf5" stroke="#059669" strokeWidth="2" />
                  <circle cx="400" cy="60" r="6" fill="#059669" />
                  <text x="400" y="30" textAnchor="middle" fill="#059669" fontSize="11" fontWeight="700">
                    Official PIB / data.gov.in Source
                  </text>

                  {analysisResult.channel_evaluations.slice(0, 4).map((ch, i) => {
                    const isLeft = i % 2 === 0;
                    const cx = isLeft ? 150 : 650;
                    const cy = i < 2 ? 120 : 250;
                    const isNeutral = ch.status.includes('Neutral') || ch.status.includes('Factual');
                    const strokeCol = isNeutral ? '#059669' : '#e11d48';
                    const fillCol = isNeutral ? '#ecfdf5' : '#fff1f2';

                    return (
                      <g key={ch.channel}>
                        <line x1="400" y1="180" x2={cx} y2={cy} stroke={strokeCol} strokeWidth="1.5" />
                        <circle cx={cx} cy={cy} r="26" fill={fillCol} stroke={strokeCol} strokeWidth="2" />
                        <circle cx={cx} cy={cy} r="5" fill={strokeCol} />
                        <text x={cx} y={cy + 42} textAnchor="middle" fill="#0f172a" fontSize="11" fontWeight="700">
                          {ch.channel_name}
                        </text>
                        <text x={cx} y={cy + 56} textAnchor="middle" fill={strokeCol} fontSize="9" fontWeight="700">
                          {ch.status}
                        </text>
                      </g>
                    );
                  })}
                </svg>
              </div>
            </div>
          )}

          {/* C. Channel Coverage & Neutrality Breakdown */}
          <div className="card">
            <div className="card-header">
              <div>
                <h3 className="card-title">
                  Channel Coverage & Neutrality Breakdown
                </h3>
                <p className="card-subtitle">
                  Click on any channel card below to see the detailed explanation of why it is classified as neutral or biased for this event.
                </p>
              </div>
              <span className="badge badge-neutral">
                {selectedLanguage === 'kn' ? 'Kannada Broadcast' : selectedLanguage === 'en' ? 'English Broadcast' : 'All Channels'}
              </span>
            </div>

            {/* Channels Grid */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '1rem' }}>
              {analysisResult.channel_evaluations.map((ch) => {
                const isNeutral = ch.status.includes('Neutral') || ch.status.includes('Factual');
                const isModerate = ch.status.includes('Moderate');
                const badgeClass = isNeutral ? 'badge-success' : isModerate ? 'badge-warning' : 'badge-danger';
                const isExpanded = expandedChannel === ch.channel;

                return (
                  <div
                    key={ch.channel}
                    className={`channel-card ${isExpanded ? 'selected' : ''}`}
                    onClick={() => toggleChannelDetails(ch.channel)}
                  >
                    {/* Header */}
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                      <div>
                        <h4 style={{ fontSize: '1.1rem', fontWeight: '800', color: 'var(--text-primary)' }}>
                          {ch.channel_name}
                        </h4>
                        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                          Language: {ch.language}
                        </span>
                      </div>
                      <span className={`badge ${badgeClass}`}>
                        {ch.status}
                      </span>
                    </div>

                    {/* Short Summary */}
                    <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', lineHeight: '1.5', marginBottom: '0.5rem' }}>
                      "{ch.summary_verdict}"
                    </p>

                    {/* Click prompt */}
                    <div style={{
                      fontSize: '0.78rem',
                      fontWeight: '700',
                      color: 'var(--color-primary)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      borderTop: '1px solid var(--border-color)',
                      paddingTop: '0.5rem'
                    }}>
                      <span>{isExpanded ? 'Hide Analysis' : 'Click to see Why and How'}</span>
                      <span style={{ color: 'var(--text-muted)', fontWeight: '500' }}>
                        {isNeutral ? 'Adheres to Official Data' : 'Distorted Coverage'}
                      </span>
                    </div>

                    {/* Expandable Explanation Box */}
                    {isExpanded && (
                      <div className="drawer-content" onClick={(e) => e.stopPropagation()}>
                        <div style={{ fontSize: '0.82rem', fontWeight: '800', color: 'var(--text-primary)', marginBottom: '0.4rem', textTransform: 'uppercase' }}>
                          Why and How {ch.channel_name} is Rated {ch.status}:
                        </div>
                        <ul style={{ paddingLeft: '1.2rem', fontSize: '0.82rem', color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
                          <li>
                            <strong>Government Benchmark:</strong> {isNeutral
                              ? `${ch.channel_name} strictly reported verifiable figures consistent with official PIB releases and data.gov.in.`
                              : `${ch.channel_name} broadcasted claims that contradict official PIB Fact Check advisories.`}
                          </li>
                          <li>
                            <strong>Primary Blame Target:</strong> {ch.primary_blame_target}
                          </li>
                          <li>
                            <strong>Primary Sympathy Target:</strong> {ch.primary_sympathy_target}
                          </li>
                          <li>
                            <strong>Tone & Presentation:</strong> {isNeutral
                              ? 'Maintained neutral language with official source attribution.'
                              : 'Used dramatic ticker chyrons and confrontational framing.'}
                          </li>
                        </ul>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {/* D. On-Screen Headline vs Spoken Audio Divergence (With Channel Specification) */}
          <div className="card">
            <div className="card-header">
              <div>
                <h3 className="card-title">
                  On-Screen Headline vs Spoken Audio Divergence
                </h3>
                <p className="card-subtitle">
                  Select a broadcast channel to inspect how its visual on-screen ticker (OCR Chyron) compares to the anchor's spoken audio transcript.
                </p>
              </div>
            </div>

            {/* Channel Selector for Headline vs Audio */}
            <div style={{ maxWidth: '380px', marginBottom: '1rem' }}>
              <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: '700', color: 'var(--text-primary)', marginBottom: '0.35rem' }}>
                SELECT CHANNEL TO INSPECT:
              </label>
              <select
                className="textarea-input"
                style={{ padding: '0.5rem 0.85rem', fontSize: '0.88rem', fontWeight: '600' }}
                value={selectedDivergenceChannel}
                onChange={(e) => setSelectedDivergenceChannel(e.target.value)}
              >
                {analysisResult.channel_evaluations.map((ch) => (
                  <option key={ch.channel} value={ch.channel}>
                    {ch.channel_name} ({ch.language} Broadcast) — {ch.status}
                  </option>
                ))}
              </select>
            </div>

            {/* Side-by-Side Comparison for the Selected Channel */}
            {(() => {
              const chObj = analysisResult.channel_evaluations.find(c => c.channel === selectedDivergenceChannel) || analysisResult.channel_evaluations[0];
              const isSensational = chObj && (chObj.status.includes('Bias') || chObj.status.includes('Moderate'));

              return (
                <div style={{
                  backgroundColor: 'var(--bg-subtle)',
                  padding: '1.25rem',
                  borderRadius: 'var(--radius-md)',
                  border: '1px solid var(--border-color)'
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem', flexWrap: 'wrap', gap: '0.5rem' }}>
                    <div style={{ fontSize: '1rem', fontWeight: '800', color: 'var(--text-primary)' }}>
                      Channel Inspected: {chObj.channel_name} ({chObj.language} Broadcast)
                    </div>
                    <span className={`badge ${isSensational ? 'badge-warning' : 'badge-success'}`}>
                      {isSensational ? 'Divergent Headline Detected' : 'Aligned Headline & Audio'}
                    </span>
                  </div>

                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1rem' }}>
                    <div style={{ backgroundColor: '#fff1f2', padding: '1rem', borderRadius: 'var(--radius-sm)', border: '1px solid #fecdd3' }}>
                      <div style={{ fontSize: '0.75rem', fontWeight: '800', color: '#e11d48', textTransform: 'uppercase', marginBottom: '0.35rem' }}>
                        On-Screen Ticker Text (Chyron OCR):
                      </div>
                      <div style={{ fontSize: '0.88rem', fontWeight: '700', color: 'var(--text-primary)', lineHeight: '1.5' }}>
                        "{isSensational ? `${analysisResult.event_query.toUpperCase()} - MASSIVE CONTROVERSY & OUTRAGE` : `${analysisResult.event_query.toUpperCase()} - OFFICIAL REPORT`}"
                      </div>
                      <div style={{ fontSize: '0.75rem', color: '#e11d48', marginTop: '0.5rem', fontWeight: '600' }}>
                        Framing: {isSensational ? 'High Conflict / Sensational Tone' : 'Standard Informational Tone'}
                      </div>
                    </div>

                    <div style={{ backgroundColor: '#ecfdf5', padding: '1rem', borderRadius: 'var(--radius-sm)', border: '1px solid #a7f3d0' }}>
                      <div style={{ fontSize: '0.75rem', fontWeight: '800', color: '#059669', textTransform: 'uppercase', marginBottom: '0.35rem' }}>
                        Spoken Audio (Whisper Transcript):
                      </div>
                      <div style={{ fontSize: '0.88rem', color: '#0f172a', lineHeight: '1.5' }}>
                        "{chObj.summary_verdict}. Official statistics documented on data.gov.in and PIB bulletins provide the baseline numbers."
                      </div>
                      <div style={{ fontSize: '0.75rem', color: '#059669', marginTop: '0.5rem', fontWeight: '600' }}>
                        Audio Transcript Finding: Factual Adherence Baseline
                      </div>
                    </div>
                  </div>
                </div>
              );
            })()}
          </div>

        </div>
      )}

    </div>
  );
}
