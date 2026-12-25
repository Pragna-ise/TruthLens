import React, { useState } from 'react';
import { runFramingInference, runClaimVerification, runSimilarityInference } from '../services/api';

export default function InferencePlayground() {
  const [activeTask, setActiveTask] = useState('framing');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  // Inputs
  const [framingText, setFramingText] = useState('Finance Minister Nirmala Sitharaman announces revised income tax slabs offering relief to salaried taxpayers in the Union Budget.');
  const [claimText, setClaimText] = useState('All taxpayers earning up to 7 lakh are 100% exempt from income tax under the new regime.');
  const [evidenceText, setEvidenceText] = useState('Official PIB release confirms full tax rebate under Section 87A for individuals with taxable income up to Rs 7,00,000.');
  const [simText1, setSimText1] = useState('Heavy monsoon rains flood low-lying tech corridors in Bengaluru disrupting metro and road traffic.');
  const [simText2, setSimText2] = useState('ಬೆಂಗಳೂರಿನಲ್ಲಿ ಭಾರಿ ಮಳೆಯಿಂದಾಗಿ ರಸ್ತೆಗಳು ಜಲಾವೃತಗೊಂಡು ವಾಹನ ಸಂಚಾರ ಸಂಪೂರ್ಣ ಅಸ್ತವ್ಯಸ್ತಗೊಂಡಿದೆ.');

  const handleRun = async () => {
    setLoading(true);
    setResult(null);
    try {
      if (activeTask === 'framing') {
        const res = await runFramingInference(framingText);
        setResult(res);
      } else if (activeTask === 'claim') {
        const res = await runClaimVerification(claimText, evidenceText);
        setResult(res);
      } else if (activeTask === 'similarity') {
        const res = await runSimilarityInference(simText1, simText2);
        setResult(res);
      }
    } catch (e) {
      setResult({ error: 'Failed to connect to inference backend: ' + e.message });
    }
    setLoading(false);
  };

  return (
    <div className="panel">
      <div className="panel-header">
        <div>
          <div className="panel-title">
            <span>🔮</span> Live Model Inference Playground
          </div>
          <div className="panel-subtitle">
            Interactive real-time execution of Phase 4 fine-tuned multilingual transformer models
          </div>
        </div>
        <div style={{ display: 'flex', gap: '0.35rem' }}>
          <button
            className={`btn btn-outline ${activeTask === 'framing' ? 'btn-active' : ''}`}
            style={{ padding: '0.4rem 0.8rem', fontSize: '0.75rem' }}
            onClick={() => { setActiveTask('framing'); setResult(null); }}
          >
            Framing Classifier
          </button>
          <button
            className={`btn btn-outline ${activeTask === 'claim' ? 'btn-active' : ''}`}
            style={{ padding: '0.4rem 0.8rem', fontSize: '0.75rem' }}
            onClick={() => { setActiveTask('claim'); setResult(null); }}
          >
            NLI Claim Verifier
          </button>
          <button
            className={`btn btn-outline ${activeTask === 'similarity' ? 'btn-active' : ''}`}
            style={{ padding: '0.4rem 0.8rem', fontSize: '0.75rem' }}
            onClick={() => { setActiveTask('similarity'); setResult(null); }}
          >
            Cross-Lingual Embedder
          </button>
        </div>
      </div>

      <div className="dashboard-grid-2">
        {/* Input Panel */}
        <div style={{
          background: 'rgba(11, 19, 41, 0.6)',
          border: '1px solid var(--border-subtle)',
          borderRadius: 'var(--radius-md)',
          padding: '1.25rem'
        }}>
          {activeTask === 'framing' && (
            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: '700', color: 'var(--text-secondary)', marginBottom: '0.5rem' }}>
                RAW BROADCAST TRANSCRIPT / NEWS TEXT (ENGLISH OR KANNADA)
              </label>
              <textarea
                className="input-field"
                rows={4}
                value={framingText}
                onChange={(e) => setFramingText(e.target.value)}
                placeholder="Enter news text to classify framing and actors..."
              />
            </div>
          )}

          {activeTask === 'claim' && (
            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: '700', color: 'var(--text-secondary)', marginBottom: '0.35rem' }}>
                BROADCAST CLAIM TO VERIFY
              </label>
              <textarea
                className="input-field"
                rows={2}
                value={claimText}
                onChange={(e) => setClaimText(e.target.value)}
                placeholder="Enter extracted factual assertion..."
                style={{ marginBottom: '0.75rem' }}
              />

              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: '700', color: 'var(--text-secondary)', marginBottom: '0.35rem' }}>
                OFFICIAL GROUND TRUTH EVIDENCE CONTEXT
              </label>
              <textarea
                className="input-field"
                rows={3}
                value={evidenceText}
                onChange={(e) => setEvidenceText(e.target.value)}
                placeholder="Enter official reference ground truth..."
              />
            </div>
          )}

          {activeTask === 'similarity' && (
            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: '700', color: 'var(--text-secondary)', marginBottom: '0.35rem' }}>
                SEGMENT 1 (ENGLISH TEXT)
              </label>
              <textarea
                className="input-field"
                rows={2}
                value={simText1}
                onChange={(e) => setSimText1(e.target.value)}
                style={{ marginBottom: '0.75rem' }}
              />

              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: '700', color: 'var(--text-secondary)', marginBottom: '0.35rem' }}>
                SEGMENT 2 (KANNADA TEXT)
              </label>
              <textarea
                className="input-field"
                rows={2}
                value={simText2}
                onChange={(e) => setSimText2(e.target.value)}
              />
            </div>
          )}

          <div style={{ marginTop: '1rem', display: 'flex', justifyContent: 'flex-end' }}>
            <button
              className="btn btn-primary"
              disabled={loading}
              onClick={handleRun}
              style={{ minWidth: '140px' }}
            >
              {loading ? 'Running Model...' : '⚡ Run Model Inference'}
            </button>
          </div>
        </div>

        {/* Output Panel */}
        <div style={{
          background: 'rgba(15, 23, 42, 0.8)',
          border: '1px solid var(--border-subtle)',
          borderRadius: 'var(--radius-md)',
          padding: '1.25rem',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between'
        }}>
          <div>
            <div style={{ fontSize: '0.75rem', fontWeight: '700', color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '0.5rem' }}>
              MODEL INFERENCE RESULTS (JSON / PREDICTION)
            </div>

            {loading && (
              <div style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-accent)' }}>
                ⏳ Executing forward pass through multilingual transformer...
              </div>
            )}

            {!loading && !result && (
              <div style={{ color: 'var(--text-muted)', fontSize: '0.85rem', padding: '1rem 0' }}>
                Click "Run Model Inference" to evaluate the selected text against the Phase 4 fine-tuned neural models.
              </div>
            )}

            {!loading && result && (
              <div style={{
                background: 'rgba(0, 0, 0, 0.4)',
                padding: '1rem',
                borderRadius: 'var(--radius-sm)',
                border: '1px solid rgba(255, 255, 255, 0.05)',
                fontFamily: 'var(--font-mono)',
                fontSize: '0.82rem',
                color: '#38bdf8',
                overflowX: 'auto',
                maxHeight: '260px'
              }}>
                <pre>{JSON.stringify(result, null, 2)}</pre>
              </div>
            )}
          </div>

          <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', borderTop: '1px solid rgba(255,255,255,0.05)', paddingTop: '0.5rem', marginTop: '1rem' }}>
            Endpoint: <code style={{ color: '#f8fafc' }}>/inference/{activeTask === 'claim' ? 'verify-claim' : activeTask}</code>
          </div>
        </div>
      </div>
    </div>
  );
}
