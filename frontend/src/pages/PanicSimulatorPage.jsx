import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import ManualNewsInputBar from '../components/common/ManualNewsInputBar';
import EpidemicContagionSimulator from '../components/visualizers/EpidemicContagionSimulator';
import { getManualNewsState, buildReportFromManualInput } from '../utils/customNewsStore';

export default function PanicSimulatorPage() {
  const navigate = useNavigate();
  const [manualState, setManualState] = useState(getManualNewsState());
  const report = buildReportFromManualInput(manualState);

  return (
    <div style={{ maxWidth: '1200px', margin: '0 auto', paddingBottom: '2.5rem' }}>
      <div style={{ marginBottom: '1.25rem' }}>
        <h1 style={{ fontSize: '1.85rem', fontWeight: 800, color: '#f8fafc', margin: '0 0 0.25rem 0' }}>
          6-Hour Rumour Spread &amp; Public Panic Calculator
        </h1>
        <p style={{ color: '#94a3b8', fontSize: '0.9rem', margin: 0 }}>
          Enter any news headline below and move the sliders to test how anchor voice tone, banner style, and police response time affect rumour spread.
        </p>
      </div>

      {/* Manual Input Form */}
      <ManualNewsInputBar onUpdate={(next) => setManualState({ ...next })} />

      {/* Working Feature */}
      <EpidemicContagionSimulator
        key={manualState.updatedAt}
        report={report}
        onOpenRebuttal={() => navigate('/voice-advisory')}
      />
    </div>
  );
}
