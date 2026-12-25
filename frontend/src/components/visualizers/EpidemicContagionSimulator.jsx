import React, { useState, useMemo, useEffect } from 'react';
import {
  TrendingUp,
  Sliders,
  ShieldCheck,
  RotateCcw
} from 'lucide-react';

export default function EpidemicContagionSimulator({
  report,
  alertData,
  initialPitchHz,
  initialDivergence,
  credibilityScore: propCredibilityScore,
  rebuttalDeployed = false,
  onOpenRebuttal,
  onOpenRebuttalModal
}) {
  const triggerRebuttal = onOpenRebuttal || onOpenRebuttalModal;

  const claimTitle =
    report?.video_title ||
    report?.extracted_claims?.[0]?.claim_text ||
    alertData?.incident_title ||
    "Breaking News Broadcast";

  const channelName = report?.channel_name || alertData?.originator_channel || "TV Broadcast";
  const location = report?.location || alertData?.location || "Bengaluru Urban";
  const populationFactor = report?.populationFactor || 1.8;

  const derivedPitch =
    initialPitchHz ??
    report?.affective_analysis?.prosody_factors?.pitch_variance_hz ??
    (alertData?.verdict === 'FALSE' ? 84.5 : 68.4);

  const derivedDivergence =
    initialDivergence ??
    (report?.affective_analysis?.chyron_divergence_score
      ? report.affective_analysis.chyron_divergence_score / 100
      : alertData?.verdict === 'FALSE'
      ? 0.82
      : 0.58);

  const credibilityScore =
    propCredibilityScore ??
    report?.overall_credibility_score ??
    alertData?.credibility_score ??
    38;

  const [pitchHz, setPitchHz] = useState(Number(derivedPitch) || 78);
  const [divergence, setDivergence] = useState(Number(derivedDivergence) || 0.72);
  const [deployDelayMins, setDeployDelayMins] = useState(rebuttalDeployed ? 15 : 25);

  useEffect(() => {
    setPitchHz(Number(derivedPitch) || 78);
    setDivergence(Number(derivedDivergence) || 0.72);
  }, [derivedPitch, derivedDivergence, report?.updatedAt, report?.video_title, report?.channel_name, report?.location]);

  const spreadMetrics = useMemo(() => {
    const credFactor = (100 - (credibilityScore || 45)) / 100;
    const rawR0 = 0.75 + (1.45 * divergence) + (1.25 * (pitchHz / 100)) + (0.85 * credFactor);
    const r0 = Math.max(0.6, Math.min(4.5, rawR0));

    const uncheckedPoints = [];
    const mitigatedPoints = [];

    let peakUnchecked = 0;
    let peakMitigated = 0;

    for (let i = 0; i <= 12; i++) {
      const tHours = i * 0.5;
      const tMins = tHours * 60;

      const growthRate = (r0 - 0.5) * 0.72;
      const uncheckedVal = Math.min(
        96,
        Math.max(4, 10 * Math.exp(growthRate * tHours) * Math.exp(-0.24 * tHours * tHours))
      );
      if (uncheckedVal > peakUnchecked) peakUnchecked = uncheckedVal;
      uncheckedPoints.push({ x: (i / 12) * 560 + 40, y: 185 - (uncheckedVal / 100) * 155, val: uncheckedVal });

      let mitigatedVal = uncheckedVal;
      if (tMins >= deployDelayMins) {
        const timeSinceDeploy = (tMins - deployDelayMins) / 60;
        const suppression = Math.exp(-1.25 * timeSinceDeploy);
        mitigatedVal = Math.max(3, uncheckedVal * suppression * 0.48);
      }
      if (mitigatedVal > peakMitigated) peakMitigated = mitigatedVal;
      mitigatedPoints.push({ x: (i / 12) * 560 + 40, y: 185 - (mitigatedVal / 100) * 155, val: mitigatedVal });
    }

    const reductionPct = Math.max(18, Math.min(94, Math.round(((peakUnchecked - peakMitigated) / peakUnchecked) * 100)));

    return {
      uncheckedPoints,
      mitigatedPoints,
      reductionPct,
      withoutClarificationK: Math.max(5, Math.round(peakUnchecked * populationFactor)),
      afterClarificationK: Math.max(2, Math.round(peakMitigated * populationFactor))
    };
  }, [pitchHz, divergence, deployDelayMins, credibilityScore, populationFactor]);

  const uncheckedPath = spreadMetrics.uncheckedPoints.map((p, idx) => `${idx === 0 ? 'M' : 'L'} ${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(' ');
  const mitigatedPath = spreadMetrics.mitigatedPoints.map((p, idx) => `${idx === 0 ? 'M' : 'L'} ${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(' ');

  const handleReset = () => {
    setPitchHz(Number(derivedPitch) || 78);
    setDivergence(Number(derivedDivergence) || 0.72);
    setDeployDelayMins(20);
  };

  const bannerSensationalPct = Math.round(divergence * 100);

  return (
    <div className="card" style={{ padding: '1.5rem', border: '1px solid #1e293b', background: '#0a0e1a' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '1.25rem', borderBottom: '1px solid #1e293b', paddingBottom: '0.9rem' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', color: '#38bdf8', fontSize: '0.75rem', fontWeight: 700, textTransform: 'uppercase', marginBottom: '0.25rem' }}>
            <TrendingUp size={15} />
            <span>Rumour Spread Calculator &bull; {channelName} ({location})</span>
          </div>
          <h3 style={{ fontSize: '1.25rem', fontWeight: 800, color: '#f8fafc', margin: 0 }}>
            6-Hour Rumour Spread &amp; Public Panic Calculator
          </h3>
          <p style={{ fontSize: '0.84rem', color: '#94a3b8', margin: '0.25rem 0 0 0' }}>
            Active Headline: <strong style={{ color: '#e2e8f0' }}>"{claimTitle}"</strong>
          </p>
        </div>

        <div style={{ display: 'flex', gap: '0.65rem', alignItems: 'center', flexWrap: 'wrap' }}>
          <div style={{ background: 'rgba(239, 68, 68, 0.12)', border: '1px solid rgba(239, 68, 68, 0.45)', padding: '0.4rem 0.85rem', borderRadius: '6px', textAlign: 'center' }}>
            <div style={{ fontSize: '0.65rem', color: '#cbd5e1', fontWeight: 700 }}>WITHOUT POLICE NOTICE</div>
            <div style={{ fontSize: '1.1rem', fontWeight: 800, color: '#ef4444' }}>{spreadMetrics.withoutClarificationK}k People Misled</div>
          </div>

          <div style={{ background: 'rgba(16, 185, 129, 0.12)', border: '1px solid rgba(16, 185, 129, 0.45)', padding: '0.4rem 0.85rem', borderRadius: '6px', textAlign: 'center' }}>
            <div style={{ fontSize: '0.65rem', color: '#cbd5e1', fontWeight: 700 }}>AFTER POLICE NOTICE</div>
            <div style={{ fontSize: '1.1rem', fontWeight: 800, color: '#10b981' }}>{spreadMetrics.afterClarificationK}k People Misled</div>
          </div>

          <div style={{ background: 'rgba(56, 189, 248, 0.12)', border: '1px solid rgba(56, 189, 248, 0.45)', padding: '0.4rem 0.85rem', borderRadius: '6px', textAlign: 'center' }}>
            <div style={{ fontSize: '0.65rem', color: '#cbd5e1', fontWeight: 700 }}>PANIC REDUCED BY</div>
            <div style={{ fontSize: '1.1rem', fontWeight: 800, color: '#38bdf8' }}>{spreadMetrics.reductionPct}% Saved</div>
          </div>
        </div>
      </div>

      {/* Main Grid: Left = 6-Hour Graph, Right = Simple What-If Sliders */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(310px, 1fr))', gap: '1.25rem', alignItems: 'center' }}>
        {/* Left: Graph */}
        <div style={{ background: '#090d16', border: '1px solid #1e293b', borderRadius: '8px', padding: '1rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.76rem', marginBottom: '0.6rem', flexWrap: 'wrap', gap: '0.4rem' }}>
            <span style={{ color: '#f8fafc', fontWeight: 700 }}>6-Hour Rumour Spread Graph ({location})</span>
            <div style={{ display: 'flex', gap: '0.85rem', fontSize: '0.72rem' }}>
              <span style={{ color: '#ef4444', fontWeight: 700 }}>Red: Without Clarification</span>
              <span style={{ color: '#10b981', fontWeight: 700 }}>Green: After Clarification</span>
            </div>
          </div>

          <svg viewBox="0 0 620 215" style={{ width: '100%', height: 'auto', display: 'block' }}>
            {[40, 85, 135, 185].map((y, idx) => (
              <line key={idx} x1="40" y1={y} x2="600" y2={y} stroke="#1e293b" strokeDasharray="4 4" strokeWidth="1" />
            ))}

            {(() => {
              const deployX = 40 + (deployDelayMins / 360) * 560;
              return (
                <g>
                  <line x1={deployX} y1="25" x2={deployX} y2="185" stroke="#fbbf24" strokeWidth="1.5" strokeDasharray="3 3" />
                  <text x={deployX + 6} y="36" fill="#fbbf24" fontSize="10" fontWeight="700">
                    Clarification @ {deployDelayMins} mins
                  </text>
                </g>
              );
            })()}

            <path d={uncheckedPath} fill="none" stroke="#ef4444" strokeWidth="3" strokeLinecap="round" />
            <path d={mitigatedPath} fill="none" stroke="#10b981" strokeWidth="3" strokeLinecap="round" />

            {['Start', '1 hr', '2 hrs', '3 hrs', '4 hrs', '5 hrs', '6 hrs'].map((label, idx) => (
              <text key={idx} x={40 + (idx / 6) * 560} y="204" fill="#94a3b8" fontSize="10" textAnchor="middle">
                {label}
              </text>
            ))}
          </svg>
        </div>

        {/* Right: Simple What-If Sliders */}
        <div style={{ background: '#090d16', border: '1px solid #1e293b', borderRadius: '8px', padding: '1.1rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.85rem' }}>
            <span style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.8rem', fontWeight: 800, color: '#38bdf8' }}>
              <Sliders size={15} />
              <span>Test "What-If" Changes (Move Sliders)</span>
            </span>
            <button
              type="button"
              onClick={handleReset}
              style={{ background: 'transparent', border: '1px solid #334155', color: '#cbd5e1', borderRadius: '4px', padding: '3px 8px', fontSize: '0.72rem', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '4px' }}
            >
              <RotateCcw size={12} /> Reset
            </button>
          </div>

          {/* Slider 1: Anchor Voice Loudness / Pitch */}
          <div style={{ marginBottom: '0.95rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: '0.3rem' }}>
              <span style={{ color: '#e2e8f0', fontWeight: 600 }}>1. How Loud / Angry Anchor Speaks</span>
              <strong style={{ color: pitchHz > 60 ? '#ef4444' : '#10b981' }}>
                {pitchHz > 60 ? 'Loud Shouting' : 'Calm Normal Voice'} ({pitchHz.toFixed(0)} Hz)
              </strong>
            </div>
            <input
              type="range"
              min="18"
              max="95"
              step="1"
              value={pitchHz}
              onChange={(e) => setPitchHz(parseFloat(e.target.value))}
              style={{ width: '100%', accentColor: '#ef4444', cursor: 'pointer' }}
            />
          </div>

          {/* Slider 2: Screen Banner Sensationalism */}
          <div style={{ marginBottom: '0.95rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: '0.3rem' }}>
              <span style={{ color: '#e2e8f0', fontWeight: 600 }}>2. How Sensational TV Banner Is</span>
              <strong style={{ color: divergence > 0.45 ? '#f59e0b' : '#10b981' }}>
                {divergence > 0.45 ? 'Clickbait / Scary Banner' : 'Simple Honest Headline'} ({bannerSensationalPct}%)
              </strong>
            </div>
            <input
              type="range"
              min="0.05"
              max="0.95"
              step="0.01"
              value={divergence}
              onChange={(e) => setDivergence(parseFloat(e.target.value))}
              style={{ width: '100%', accentColor: '#f59e0b', cursor: 'pointer' }}
            />
          </div>

          {/* Slider 3: Police Response Speed */}
          <div style={{ marginBottom: '1rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: '0.3rem' }}>
              <span style={{ color: '#e2e8f0', fontWeight: 600 }}>3. How Fast Police Issue Clarification</span>
              <strong style={{ color: '#10b981' }}>
                After {deployDelayMins} mins ({deployDelayMins <= 30 ? 'Fast Response' : 'Slow Response'})
              </strong>
            </div>
            <input
              type="range"
              min="5"
              max="120"
              step="5"
              value={deployDelayMins}
              onChange={(e) => setDeployDelayMins(parseInt(e.target.value, 10))}
              style={{ width: '100%', accentColor: '#10b981', cursor: 'pointer' }}
            />
          </div>

          {triggerRebuttal && (
            <button
              type="button"
              onClick={triggerRebuttal}
              className="btn-primary"
              style={{ width: '100%', justifyContent: 'center', background: '#10b981', color: '#022c22', fontWeight: 800, fontSize: '0.82rem', padding: '0.6rem' }}
            >
              <ShieldCheck size={16} />
              <span>Open Official English &amp; Kannada Voice Clarification</span>
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
