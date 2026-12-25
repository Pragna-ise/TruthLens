import React, { useState } from 'react';
import ManualNewsInputBar from '../components/common/ManualNewsInputBar';
import StatutoryRebuttalModal from '../components/visualizers/StatutoryRebuttalModal';
import { getManualNewsState, buildReportFromManualInput } from '../utils/customNewsStore';

export default function VoiceAdvisoryPage() {
  const [manualState, setManualState] = useState(getManualNewsState());
  const report = buildReportFromManualInput(manualState);

  return (
    <div style={{ maxWidth: '1200px', margin: '0 auto', paddingBottom: '2.5rem' }}>
      <div style={{ marginBottom: '1.25rem' }}>
        <h1 style={{ fontSize: '1.85rem', fontWeight: 800, color: '#f8fafc', margin: '0 0 0.25rem 0' }}>
          Official English &amp; Kannada Voice Clarification
        </h1>
        <p style={{ color: '#94a3b8', fontSize: '0.9rem', margin: 0 }}>
          Enter any news claim below to generate an official clarification notice in English and Kannada and read it aloud using voice synthesis.
        </p>
      </div>

      {/* Manual Input Form */}
      <ManualNewsInputBar onUpdate={(next) => setManualState({ ...next })} />

      {/* Working Feature */}
      <StatutoryRebuttalModal
        key={manualState.updatedAt}
        inlineMode={true}
        isOpen={true}
        report={report}
        location={manualState.location}
      />
    </div>
  );
}
