import React, { useEffect, useState } from 'react';
import { AlertCircle, ExternalLink, Loader2 } from 'lucide-react';
import VerdictBadge from '../components/VerdictBadge';
import { fetchMethodology, fetchVerifiedCorpus } from '../services/api';

export default function MethodologyPage() {
  const [methodology, setMethodology] = useState(null);
  const [corpus, setCorpus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    Promise.all([fetchMethodology(), fetchVerifiedCorpus()])
      .then(([meth, corp]) => {
        if (active) {
          setMethodology(meth);
          setCorpus(corp);
        }
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return (
      <div className="tl-row tl-muted">
        <Loader2 size={18} className="tl-spin" /> Loading methodology...
      </div>
    );
  }

  if (error) {
    return (
      <div className="tl-banner tl-banner-error">
        <AlertCircle size={18} /> <span>{error}</span>
      </div>
    );
  }

  return (
    <div className="tl-stack">
      <div>
        <h1 className="tl-h1">About &amp; Verification Methodology</h1>
        <p className="tl-lead">{methodology?.promise}</p>
      </div>

      <section className="tl-card">
        <h2 className="tl-h2">How Verdicts Are Assigned (9-Class Non-Binary Taxonomy)</h2>
        <p className="tl-muted" style={{ marginTop: 0, marginBottom: '1rem' }}>
          TruthLens never forces a binary TRUE/FALSE label when evidence is partial, contextual, outdated, non-factual, or missing.
        </p>
        <div className="tl-grid-2">
          {(methodology?.verdict_taxonomy || []).map((item) => (
            <div key={item.code} className="tl-card-subtle">
              <div style={{ marginBottom: '0.45rem' }}>
                <VerdictBadge verdict={item.code} showKannada verdictKn={item.label_kn} />
              </div>
              <p style={{ margin: 0, fontSize: '0.88rem', color: 'var(--text-secondary)' }}>
                {item.description}
              </p>
            </div>
          ))}
        </div>
      </section>

      <section className="tl-card">
        <h2 className="tl-h2">Source Categories &amp; Transparency Caveats</h2>
        <p className="tl-muted" style={{ marginTop: 0, marginBottom: '1rem' }}>
          No single publisher — government or independent — is treated as infallible. Duplicated wire copies are clustered by source lineage so repetition is never mistaken for independent corroboration.
        </p>
        <div className="tl-stack" style={{ gap: '0.7rem' }}>
          {Object.entries(methodology?.source_categories || {}).map(([key, spec]) => (
            <div key={key} className="tl-card-subtle">
              <strong>{spec.label}</strong> <span className="tl-mono tl-muted">(Priority {spec.priority_rank})</span>
              <p className="tl-muted" style={{ margin: '0.25rem 0 0' }}>{spec.caveat}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="tl-card">
        <h2 className="tl-h2">Research Integrity Guarantees</h2>
        <ul style={{ margin: 0, paddingLeft: '1.25rem', color: 'var(--text-secondary)' }}>
          {(methodology?.integrity_guarantees || []).map((g, i) => (
            <li key={i} style={{ marginBottom: '0.4rem' }}>{g}</li>
          ))}
        </ul>
      </section>

      {corpus && (
        <section className="tl-card">
          <details>
            <summary style={{ cursor: 'pointer', fontWeight: 700, fontSize: '1.05rem' }}>
              Technical Evidence Corpus Inspector ({corpus.total} verified local records)
            </summary>
            <div className="tl-table-wrap" style={{ marginTop: '1rem' }}>
              <table className="tl-table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Publisher</th>
                    <th>Category</th>
                    <th>Date</th>
                    <th>Excerpt</th>
                  </tr>
                </thead>
                <tbody>
                  {corpus.passages.map((p) => (
                    <tr key={p.passage_id}>
                      <td className="tl-mono">{p.passage_id}</td>
                      <td>
                        <strong>{p.publisher}</strong>
                        {p.source_url && (
                          <div>
                            <a href={p.source_url} target="_blank" rel="noopener noreferrer" style={{ fontSize: '0.78rem' }}>
                              Source <ExternalLink size={11} />
                            </a>
                          </div>
                        )}
                      </td>
                      <td><span className="tl-chip">{p.source_category}</span></td>
                      <td className="tl-mono">{p.publication_date || '—'}</td>
                      <td style={{ fontSize: '0.84rem' }}>{p.excerpt.slice(0, 180)}{p.excerpt.length > 180 ? '…' : ''}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </section>
      )}
    </div>
  );
}
