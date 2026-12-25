import React from 'react';
import { ExternalLink, GitBranch, Info } from 'lucide-react';

const STANCE_LABELS = {
  supports: { label: 'Supports Claim', color: '#6ee7b7', bg: 'rgba(16, 185, 129, 0.15)', border: 'rgba(16, 185, 129, 0.4)' },
  contradicts: { label: 'Contradicts Claim', color: '#fca5a5', bg: 'rgba(239, 68, 68, 0.16)', border: 'rgba(239, 68, 68, 0.42)' },
  adds_context: { label: 'Adds Context', color: '#93c5fd', bg: 'rgba(59, 130, 246, 0.16)', border: 'rgba(59, 130, 246, 0.42)' },
};

export default function EvidenceCard({ passage }) {
  const stanceStyle = STANCE_LABELS[passage.stance] || STANCE_LABELS.adds_context;
  const rerankScore = passage.scores?.rerank_score;

  return (
    <article className="tl-card" style={{ padding: '1.1rem 1.2rem' }}>
      <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '0.55rem' }}>
        <div className="tl-row" style={{ gap: '0.45rem' }}>
          <span
            style={{
              fontSize: '0.74rem',
              fontWeight: 700,
              padding: '0.2rem 0.55rem',
              borderRadius: '999px',
              color: stanceStyle.color,
              backgroundColor: stanceStyle.bg,
              border: `1px solid ${stanceStyle.border}`,
            }}
          >
            {stanceStyle.label}
          </span>
          <span className="tl-chip">{passage.category_label || passage.source_category}</span>
          {passage.is_independent_source === false && (
            <span
              className="tl-chip"
              title={passage.duplication_reason || 'Shares primary source lineage with another retrieved passage'}
              style={{ background: 'rgba(245, 158, 11, 0.14)', color: '#fcd34d', borderColor: 'rgba(245, 158, 11, 0.35)' }}
            >
              <GitBranch size={12} aria-hidden="true" />
              Shared Origin ({passage.lineage_cluster_id})
            </span>
          )}
        </div>

        <span className="tl-mono tl-muted">
          Pub: {passage.citation_verification?.publication_date_display || passage.publication_date || 'unknown'}
          {typeof rerankScore === 'number' ? ` · Rel ${rerankScore.toFixed(2)}` : ''}
        </span>
      </div>

      {passage.citation_verification && (
        <div className="tl-row" style={{ gap: '0.4rem', flexWrap: 'wrap', marginBottom: '0.45rem', fontSize: '0.74rem' }}>
          <span className="tl-chip" style={{ color: passage.citation_verification.has_valid_url ? '#6ee7b7' : '#cbd5e1' }}>
            Citation: {passage.citation_verification.citation_status}
          </span>
          {passage.citation_verification.excerpt_provenance && (
            <span className="tl-chip">Origin: {passage.citation_verification.excerpt_provenance}</span>
          )}
          {passage.retrieval_date && (
            <span className="tl-mono tl-muted">Retrieved: {new Date(passage.retrieval_date).toLocaleDateString()}</span>
          )}
        </div>
      )}

      <h4 className="tl-h3" style={{ marginBottom: '0.3rem' }}>{passage.publisher}</h4>
      <p style={{ margin: '0 0 0.65rem', color: 'var(--text-secondary)', fontSize: '0.92rem' }}>
        {passage.excerpt}
      </p>

      {passage.stance_rationale && (
        <p className="tl-muted" style={{ margin: '0 0 0.65rem', display: 'flex', alignItems: 'flex-start', gap: '0.4rem' }}>
          <Info size={14} style={{ marginTop: '3px', flexShrink: 0 }} aria-hidden="true" />
          <span>{passage.stance_rationale}</span>
        </p>
      )}

      <div className="tl-row" style={{ justifyContent: 'space-between', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
        <span className="tl-mono">
          Ref: {passage.document_ref || passage.passage_id}
          {passage.jurisdiction ? ` · ${passage.jurisdiction}` : ''}
        </span>
        {passage.source_url ? (
          <a
            href={passage.source_url}
            target="_blank"
            rel="noopener noreferrer"
            style={{ display: 'inline-flex', alignItems: 'center', gap: '0.3rem', fontWeight: 600 }}
          >
            Open Original Source <ExternalLink size={13} aria-hidden="true" />
          </a>
        ) : (
          <span>No external URL recorded</span>
        )}
      </div>
    </article>
  );
}
