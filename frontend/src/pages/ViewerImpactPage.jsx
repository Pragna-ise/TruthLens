import React, { useState } from 'react';
import ManualNewsInputBar from '../components/common/ManualNewsInputBar';
import CognitiveSplitSimulator from '../components/visualizers/CognitiveSplitSimulator';
import { getManualNewsState, buildReportFromManualInput } from '../utils/customNewsStore';

export default function ViewerImpactPage() {
  const [manualState, setManualState] = useState(getManualNewsState());
  const report = buildReportFromManualInput(manualState);

  return (
    <div style={{ maxWidth: '1200px', margin: '0 auto', paddingBottom: '2.5rem' }}>
      <div style={{ marginBottom: '1.25rem' }}>
        <h1 style={{ fontSize: '1.85rem', fontWeight: 800, color: '#f8fafc', margin: '0 0 0.25rem 0' }}>
          Muted TV Viewer vs. Audio Listener Comparison
        </h1>
        <p style={{ color: '#94a3b8', fontSize: '0.9rem', margin: 0 }}>
          Enter any news headline below to compare how a person watching a muted TV reacts compared to someone listening to the full audio.
        </p>
      </div>

      {/* Manual Input Form */}
      <ManualNewsInputBar onUpdate={(next) => setManualState({ ...next })} />

      {/* Working Feature */}
      <CognitiveSplitSimulator key={manualState.updatedAt} report={report} />
    </div>
  );
}
