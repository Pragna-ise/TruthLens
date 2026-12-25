import React, { useState } from 'react';
import { AlertCircle, GitCompare, Info, Loader2 } from 'lucide-react';
import { compareNews } from '../services/api';

const STATUS_BADGE = {
  CONSISTENT: { label: 'Consistent Across Languages', color: '#065f46', bg: '#ecfdf5', border: '#a7f3d0' },
  CONTEXTUAL_OR_EDITORIAL_DIFFERENCE: { label: 'Contextual / Editorial Difference', color: '#1e40af', bg: '#eff6ff', border: '#bfdbfe' },
  FACTUAL_DISCREPANCY_DETECTED: { label: 'Factual Discrepancy Detected', color: '#991b1b', bg: '#fef2f2', border: '#fecaca' },
  DIFFERENT_TOPICS: { label: 'Different Topics', color: '#475569', bg: '#f1f5f9', border: '#cbd5e1' },
};

export default function ComparePage() {
  const [labelA, setLabelA] = useState('English Report');
  const [textA, setTextA] = useState('');
  const [labelB, setLabelB] = useState('Kannada Report');
  const [textB, setTextB] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  const handleCompare = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res = await compareNews({
        text_a: textA,
        text_b: textB,
        label_a: labelA,
        label_b: labelB,
      });
      setResult(res);
    } catch (err) {
      setError(err.message);
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  const badge = result ? (STATUS_BADGE[result.consistency_status] || STATUS_BADGE.DIFFERENT_TOPICS) : null;

  return (
    <div className="tl-stack">
      <div>
        <h1 className="tl-h1">Cross-Lingual News Comparison (EN ↔ ಕನ್ನಡ)</h1>
        <p className="tl-lead">
          Compare reporting on the same event across English and Kannada to spot differences in numbers, dates, entities, polarity, and scope qualifiers — without mistaking normal translation phrasing for misinformation.
        </p>
      </div>

      <section className="tl-card">
        <form onSubmit={handleCompare} className="tl-stack">
          <div className="tl-grid-2">
            <div className="tl-stack" style={{ gap: '0.6rem' }}>
              <div>
                <label htmlFor="cmp-label-a" className="tl-label">Source A Label</label>
                <input id="cmp-label-a" className="tl-input" value={labelA} onChange={(e) => setLabelA(e.target.value)} />
              </div>
              <div>
                <label htmlFor="cmp-text-a" className="tl-label">Source A Text (e.g., English)</label>
                <textarea
                  id="cmp-text-a"
                  className="tl-textarea"
                  value={textA}
                  onChange={(e) => setTextA(e.target.value)}
                  placeholder="Example: Union Budget 2024 allocated Rs 11.11 lakh crore for capital expenditure."
                  required
                />
              </div>
            </div>

            <div className="tl-stack" style={{ gap: '0.6rem' }}>
              <div>
                <label htmlFor="cmp-label-b" className="tl-label">Source B Label</label>
                <input id="cmp-label-b" className="tl-input" value={labelB} onChange={(e) => setLabelB(e.target.value)} />
              </div>
              <div>
                <label htmlFor="cmp-text-b" className="tl-label">Source B Text (e.g., Kannada)</label>
                <textarea
                  id="cmp-text-b"
                  className="tl-textarea"
                  value={textB}
                  onChange={(e) => setTextB(e.target.value)}
                  placeholder="ಉದಾಹರಣೆ: ಕೇಂದ್ರ ಬಜೆಟ್ 2024 ರಲ್ಲಿ ಬಂಡವಾಳ ವೆಚ್ಚಕ್ಕಾಗಿ ರೂ 11.11 ಲಕ್ಷ ಕೋಟಿ ಮೀಸಲಿಡಲಾಗಿದೆ."
                  required
                />
              </div>
            </div>
          </div>

          {error && (
            <div className="tl-banner tl-banner-error" role="alert">
              <AlertCircle size={18} style={{ flexShrink: 0, marginTop: '2px' }} />
              <span>{error}</span>
            </div>
          )}

          <div className="tl-row" style={{ justifyContent: 'flex-end' }}>
            <button type="submit" className="tl-btn tl-btn-primary" disabled={loading || !textA.trim() || !textB.trim()}>
              {loading ? <Loader2 size={16} className="tl-spin" /> : <GitCompare size={16} />}
              {loading ? 'Comparing Reports...' : 'Compare Consistency'}
            </button>
          </div>
        </form>
      </section>

      {result && badge && (
        <section className="tl-card tl-stack">
          <div className="tl-row" style={{ justifyContent: 'space-between' }}>
            <span
              style={{
                padding: '0.4rem 0.9rem',
                borderRadius: '999px',
                fontWeight: 700,
                fontSize: '0.9rem',
                color: badge.color,
                backgroundColor: badge.bg,
                border: `1px solid ${badge.border}`,
              }}
            >
              {badge.label}
            </span>
            <span className="tl-mono tl-muted">
              {result.source_a.language.name} vs {result.source_b.language.name}
            </span>
          </div>

          <p style={{ margin: 0, fontSize: '0.98rem' }}>{result.summary}</p>

          <div className="tl-grid-3">
            <div className="tl-card-subtle">
              <div className="tl-muted">Cross-Lingual Lexical Overlap</div>
              <strong>{(result.alignment_metrics.cross_lingual_lexical_overlap * 100).toFixed(1)}%</strong>
            </div>
            <div className="tl-card-subtle">
              <div className="tl-muted">Shared Entities</div>
              <strong>{result.alignment_metrics.shared_entities.join(', ') || 'None'}</strong>
            </div>
            <div className="tl-card-subtle">
              <div className="tl-muted">Shared Numbers</div>
              <strong>{result.alignment_metrics.shared_numbers.join(', ') || 'None'}</strong>
            </div>
          </div>

          <div className="tl-grid-2">
            <div>
              <h3 className="tl-h3">Substantive Factual Differences ({result.factual_differences.length})</h3>
              {result.factual_differences.length === 0 ? (
                <div className="tl-card-subtle tl-muted">No numerical, date, or polarity contradictions detected.</div>
              ) : (
                <div className="tl-stack" style={{ gap: '0.6rem' }}>
                  {result.factual_differences.map((d, idx) => (
                    <div key={idx} className="tl-banner tl-banner-error">
                      <div>
                        <strong>{d.type.replace(/_/g, ' ')}:</strong> {d.detail}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div>
              <h3 className="tl-h3">Contextual &amp; Scope Differences ({result.contextual_differences.length})</h3>
              {result.contextual_differences.length === 0 ? (
                <div className="tl-card-subtle tl-muted">No scope quantifier or entity omissions detected.</div>
              ) : (
                <div className="tl-stack" style={{ gap: '0.6rem' }}>
                  {result.contextual_differences.map((d, idx) => (
                    <div key={idx} className="tl-banner tl-banner-warning">
                      <div>
                        <strong>{d.type.replace(/_/g, ' ')}:</strong> {d.detail}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          <div className="tl-banner tl-banner-info">
            <Info size={16} style={{ flexShrink: 0, marginTop: '2px' }} />
            <span>{result.editorial_caveat}</span>
          </div>
        </section>
      )}
    </div>
  );
}
