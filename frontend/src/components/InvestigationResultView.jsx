import React, { useState } from 'react';
import {
  AlertCircle,
  Check,
  Copy,
  Download,
  ExternalLink,
  Info,
  Share2,
  ShieldCheck,
} from 'lucide-react';
import { Link } from 'react-router-dom';
import VerdictBadge from './VerdictBadge';
import EvidenceCard from './EvidenceCard';
import ConflictGraphView from './ConflictGraphView';
import { getMarkdownReportUrl, submitHumanReview } from '../services/api';

const REVIEW_VERDICTS = [
  'SUPPORTED',
  'CONTRADICTED',
  'MISLEADING_CONTEXT',
  'PARTIALLY_SUPPORTED',
  'OUTDATED_INFORMATION',
  'OPINION_OR_NON_FACTUAL',
  'SATIRE_OR_PARODY',
  'UNVERIFIABLE',
  'INSUFFICIENT_EVIDENCE',
];

export default function InvestigationResultView({ investigation, onReviewAdded }) {
  const [copied, setCopied] = useState(false);
  const [showReviewForm, setShowReviewForm] = useState(false);
  const [reviewerName, setReviewerName] = useState('');
  const [assessedVerdict, setAssessedVerdict] = useState(investigation?.overall_verdict || 'INSUFFICIENT_EVIDENCE');
  const [reviewNotes, setReviewNotes] = useState('');
  const [reviewSubmitting, setReviewSubmitting] = useState(false);
  const [reviewError, setReviewError] = useState('');

  if (!investigation) return null;

  const shareUrl = investigation.share_token
    ? `${window.location.origin}/report/${investigation.share_token}`
    : '';

  const handleCopyShare = async () => {
    if (!shareUrl) return;
    try {
      await navigator.clipboard.writeText(shareUrl);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // clipboard blocked
    }
  };

  const handleReviewSubmit = async (e) => {
    e.preventDefault();
    setReviewError('');
    setReviewSubmitting(true);
    try {
      const created = await submitHumanReview(investigation.investigation_id, {
        reviewer_name: reviewerName,
        assessed_verdict: assessedVerdict,
        notes: reviewNotes,
      });
      setReviewerName('');
      setReviewNotes('');
      setShowReviewForm(false);
      if (onReviewAdded) onReviewAdded(created);
    } catch (err) {
      setReviewError(err.message);
    } finally {
      setReviewSubmitting(false);
    }
  };

  const supporting = investigation.supporting_sources || [];
  const contradicting = investigation.contradicting_sources || [];
  const contextSources = investigation.context_sources || [];
  const claims = investigation.claims || [];
  const isKannada = ['kn', 'mixed'].includes(investigation.detected_language?.code) || investigation.requested_language === 'kn';

  return (
    <div className="tl-stack" aria-live="polite">
      {/* 1. Verdict Header Card */}
      <section className="tl-card">
        <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '1rem' }}>
          <VerdictBadge
            verdict={investigation.overall_verdict}
            size="lg"
            showKannada={isKannada}
            verdictKn={investigation.overall_verdict_kn}
          />
          <div className="tl-row" style={{ gap: '0.5rem' }}>
            <span className="tl-chip">
              Language: {investigation.detected_language?.name || 'Unknown'}
            </span>
            <span className="tl-mono tl-muted">
              {investigation.created_at ? new Date(investigation.created_at).toLocaleString() : ''}
            </span>
          </div>
        </div>

        <div style={{ marginBottom: '1rem' }}>
          <div className="tl-label" style={{ textTransform: 'uppercase', fontSize: '0.75rem', letterSpacing: '0.04em' }}>
            What the claim says
          </div>
          <blockquote
            style={{
              margin: 0,
              padding: '0.85rem 1rem',
              background: 'var(--bg-subtle)',
              borderLeft: '3px solid var(--accent-primary)',
              borderRadius: '0 8px 8px 0',
              fontSize: '1rem',
              color: 'var(--text-primary)',
            }}
          >
            {investigation.original_input}
          </blockquote>
          {investigation.source_url && (
            <div style={{ marginTop: '0.45rem', fontSize: '0.84rem' }}>
              Submitted URL:{' '}
              <a href={investigation.source_url} target="_blank" rel="noopener noreferrer">
                {investigation.source_url} <ExternalLink size={12} />
              </a>
            </div>
          )}
        </div>

        <div style={{ marginBottom: '1rem' }}>
          <h3 className="tl-h3">What the evidence establishes</h3>
          <p style={{ margin: '0 0 0.5rem', color: 'var(--text-secondary)' }}>
            {investigation.reasoning_summary}
          </p>
          {isKannada && investigation.reasoning_summary_kn && (
            <p style={{ margin: 0, color: 'var(--text-secondary)', background: 'var(--bg-subtle)', padding: '0.65rem 0.85rem', borderRadius: '8px' }}>
              {investigation.reasoning_summary_kn}
            </p>
          )}
        </div>

        {/* Shareable Report & Metadata Actions */}
        <div
          className="tl-row"
          style={{
            justifyContent: 'space-between',
            paddingTop: '0.9rem',
            borderTop: '1px solid var(--border-subtle)',
          }}
        >
          <span className="tl-mono tl-muted">
            ID: {investigation.investigation_id}
          </span>
          <div className="tl-row" style={{ gap: '0.5rem' }}>
            {investigation.share_token && (
              <>
                <button type="button" className="tl-btn tl-btn-secondary" onClick={handleCopyShare}>
                  {copied ? <Check size={15} /> : <Copy size={15} />}
                  {copied ? 'Link Copied' : 'Copy Share Link'}
                </button>
                <Link to={`/report/${investigation.share_token}`} className="tl-btn tl-btn-secondary">
                  <Share2 size={15} /> Open Report
                </Link>
                <a
                  href={getMarkdownReportUrl(investigation.share_token)}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="tl-btn tl-btn-ghost"
                >
                  <Download size={15} /> Markdown
                </a>
              </>
            )}
          </div>
        </div>
      </section>

      {/* 2. Extracted Atomic Claims Breakdown */}
      {claims.length > 0 && (
        <section className="tl-card">
          <h3 className="tl-h2">Extracted Statements ({claims.length})</h3>
          <div className="tl-stack" style={{ gap: '0.85rem' }}>
            {claims.map((clm) => (
              <div key={clm.claim_index} className="tl-card-subtle">
                <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '0.4rem' }}>
                  <div className="tl-row" style={{ gap: '0.45rem' }}>
                    <span className="tl-mono tl-muted">#{clm.claim_index}</span>
                    <span className="tl-chip">{clm.statement_type.replace('_', ' ')}</span>
                    <VerdictBadge verdict={clm.verdict} />
                  </div>
                  {clm.sufficiency?.sufficiency_level && clm.sufficiency.sufficiency_level !== 'not_applicable' && (
                    <span className="tl-muted" style={{ fontSize: '0.8rem' }}>
                      Evidence sufficiency: <strong>{clm.sufficiency.sufficiency_level}</strong>
                    </span>
                  )}
                </div>
                <p style={{ margin: '0 0 0.35rem', fontWeight: 500 }}>{clm.text}</p>
                <p className="tl-muted" style={{ margin: 0 }}>{clm.reasoning_summary}</p>
                {clm.sufficiency?.abstention_reasons?.length > 0 && (
                  <div className="tl-banner tl-banner-warning" style={{ marginTop: '0.6rem', padding: '0.6rem 0.8rem' }}>
                    <AlertCircle size={15} style={{ marginTop: '2px', flexShrink: 0 }} />
                    <span>
                      <strong>Abstention reason:</strong> {clm.sufficiency.abstention_reasons.join(' ')}
                    </span>
                  </div>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      {/* 3. Supporting & Contradicting Evidence Comparison */}
      <div className="tl-grid-2">
        <section className="tl-stack" style={{ gap: '0.75rem' }}>
          <h3 className="tl-h2" style={{ margin: 0 }}>
            Supporting Evidence ({supporting.length})
          </h3>
          {supporting.length === 0 ? (
            <div className="tl-card-subtle tl-muted">
              No directly supporting passages met the relevance threshold.
            </div>
          ) : (
            supporting.map((p) => <EvidenceCard key={`supp-${p.passage_id}`} passage={p} />)
          )}
        </section>

        <section className="tl-stack" style={{ gap: '0.75rem' }}>
          <h3 className="tl-h2" style={{ margin: 0 }}>
            Contradicting Evidence ({contradicting.length})
          </h3>
          {contradicting.length === 0 ? (
            <div className="tl-card-subtle tl-muted">
              No directly contradicting passages met the relevance threshold.
            </div>
          ) : (
            contradicting.map((p) => <EvidenceCard key={`contra-${p.passage_id}`} passage={p} />)
          )}
        </section>
      </div>

      {/* 4. Additional Context Sources */}
      {contextSources.length > 0 && (
        <section className="tl-stack" style={{ gap: '0.75rem' }}>
          <h3 className="tl-h2" style={{ margin: 0 }}>
            Additional Context &amp; Qualifying Sources ({contextSources.length})
          </h3>
          <div className="tl-grid-2">
            {contextSources.map((p) => (
              <EvidenceCard key={`ctx-${p.passage_id}`} passage={p} />
            ))}
          </div>
        </section>
      )}

      {/* 5. Innovation 1: Evidence Conflict Graph (only shown when meaningful) */}
      <ConflictGraphView graph={investigation.conflict_graph} />

      {/* 6. Uncertainty, Limitations & Provenance */}
      <section className="tl-card">
        <h3 className="tl-h2">Context, Uncertainty &amp; Limitations</h3>
        <div className="tl-banner tl-banner-info" style={{ marginBottom: '0.9rem' }}>
          <Info size={18} style={{ flexShrink: 0, marginTop: '2px' }} />
          <div>
            <strong>Uncertainty Assessment ({(investigation.uncertainty?.level || '').replace(/_/g, ' ')}):</strong>{' '}
            {investigation.uncertainty?.explanation}
          </div>
        </div>

        <ul style={{ margin: '0 0 1rem', paddingLeft: '1.25rem', color: 'var(--text-secondary)' }}>
          {(investigation.limitations || []).map((lim, i) => (
            <li key={i} style={{ marginBottom: '0.3rem' }}>{lim}</li>
          ))}
        </ul>

        <details style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
          <summary style={{ cursor: 'pointer', fontWeight: 600, color: 'var(--text-secondary)' }}>
            Technical Provenance &amp; Retrieval Details
          </summary>
          <div style={{ marginTop: '0.65rem' }} className="tl-card-subtle tl-mono">
            <div>Engine: {investigation.provenance?.engine_version}</div>
            <div>Retrieved At: {investigation.provenance?.retrieval_timestamp}</div>
            <div>Corpus Size: {investigation.provenance?.corpus_size} verified passages</div>
            <div>Methods: {(investigation.provenance?.retrieval_methods || []).join(', ') || 'none'}</div>
          </div>
        </details>
      </section>

      {/* 6B. Unified Multimodal Sections (Modules Plan, Extracted Content, Emotion, Forensic Screening) */}
      {investigation.unified_sections && (
        <section className="tl-card tl-stack" style={{ gap: '1rem' }}>
          <h3 className="tl-h3" style={{ margin: 0 }}>
            Unified Investigation Modules &amp; Multimodal Signals ({investigation.unified_sections.input_type?.toUpperCase()})
          </h3>

          {/* Executed vs Skipped Modules */}
          {investigation.unified_sections.modules_plan && (
            <div className="tl-card-subtle">
              <div style={{ fontSize: '0.8rem', fontWeight: 700, marginBottom: '0.45rem', color: '#93c5fd' }}>
                Modules Executed for This Input
              </div>
              <div className="tl-row" style={{ gap: '0.4rem', flexWrap: 'wrap', marginBottom: '0.5rem' }}>
                {(investigation.unified_sections.modules_plan.executed || []).map((m, idx) => (
                  <span key={idx} className="tl-chip" style={{ fontSize: '0.76rem' }}>
                    {m.module}: <strong>{m.status}</strong>
                  </span>
                ))}
              </div>
              {(investigation.unified_sections.modules_plan.skipped_irrelevant || []).length > 0 && (
                <div className="tl-muted" style={{ fontSize: '0.76rem' }}>
                  Skipped irrelevant modules: {investigation.unified_sections.modules_plan.skipped_irrelevant.join(', ')}
                </div>
              )}
              {(investigation.unified_sections.modules_plan.unsupported_or_pending || []).length > 0 && (
                <div style={{ fontSize: '0.76rem', color: '#fbbf24', marginTop: '0.3rem' }}>
                  Pending / unsupported scope: {investigation.unified_sections.modules_plan.unsupported_or_pending.join(' · ')}
                </div>
              )}
            </div>
          )}

          {/* Emotion Analysis Snapshot */}
          {investigation.unified_sections.emotion_analysis && (
            <div className="tl-card-subtle">
              <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '0.4rem' }}>
                <strong>Emotion Intelligence (Decoupled from Factual Truth)</strong>
                <span className="tl-chip">
                  Tone: {investigation.unified_sections.emotion_analysis.combined_tone?.dominant_emotion}
                </span>
              </div>
              {investigation.unified_sections.emotion_analysis.vocal_emotion?.aligned_timeline?.length > 0 && (
                <div className="tl-stack" style={{ gap: '0.35rem', marginTop: '0.5rem' }}>
                  <div style={{ fontSize: '0.78rem', fontWeight: 600, color: '#93c5fd' }}>Synchronized Vocal + Transcript Timeline</div>
                  {investigation.unified_sections.emotion_analysis.vocal_emotion.aligned_timeline.map((seg, i) => (
                    <div key={i} style={{ fontSize: '0.8rem', padding: '0.4rem 0.6rem', background: 'rgba(15,23,42,0.55)', borderRadius: '6px' }}>
                      <span className="tl-mono" style={{ color: '#60a5fa', marginRight: '0.5rem' }}>{seg.time_range}</span>
                      <strong>Vocal: {seg.emotion}</strong>
                      {seg.textual_emotion && <span style={{ marginLeft: '0.5rem', color: '#c4b5fd' }}>· Text: {seg.textual_emotion}</span>}
                      {seg.transcript_excerpt && <div className="tl-muted" style={{ marginTop: '0.2rem' }}>“{seg.transcript_excerpt}”</div>}
                    </div>
                  ))}
                </div>
              )}
              <p className="tl-muted" style={{ fontSize: '0.76rem', margin: '0.45rem 0 0' }}>
                {investigation.unified_sections.emotion_analysis.combined_tone?.note}
              </p>
            </div>
          )}

          {/* Media Forensic Screening Snapshot */}
          {investigation.unified_sections.forensic_screening && (
            <div className="tl-card-subtle">
              <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '0.4rem' }}>
                <strong>Media Forensic Screening (Signal-Level; Neural Deepfake Model Pending)</strong>
                <span className="tl-chip">{investigation.unified_sections.forensic_screening.verdict}</span>
              </div>
              <p style={{ fontSize: '0.84rem', margin: '0 0 0.4rem' }}>
                {investigation.unified_sections.forensic_screening.summary}
              </p>
              {investigation.unified_sections.forensic_screening.previews?.ela_heatmap_preview && (
                <img
                  src={investigation.unified_sections.forensic_screening.previews.ela_heatmap_preview}
                  alt="JPEG Error Level Analysis heatmap"
                  style={{ maxWidth: '320px', borderRadius: '8px', border: '1px solid var(--border-subtle)', marginTop: '0.35rem' }}
                />
              )}
            </div>
          )}
        </section>
      )}

      {/* 6.5. TruthLens 2.4 — Verdict Stability Explorer (Part D) */}
      {investigation.verdict_stability && (
        <section className="tl-card" aria-label="Verdict Stability Explorer">
          <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '0.75rem' }}>
            <div className="tl-row" style={{ gap: '0.45rem' }}>
              <AlertCircle size={18} color="var(--accent-violet)" />
              <h3 className="tl-h3" style={{ margin: 0 }}>
                Verdict Stability Explorer
              </h3>
            </div>
            <span className="tl-chip">
              {String(investigation.verdict_stability.stability_classification || '').replace(/_/g, ' ')}
            </span>
          </div>
          <p className="tl-muted" style={{ marginTop: 0, fontSize: '0.86rem' }}>
            {investigation.verdict_stability.disclaimer}
          </p>
          <div className="tl-grid-2" style={{ marginTop: '0.75rem', gap: '0.75rem' }}>
            <div className="tl-card-subtle">
              <strong style={{ display: 'block', marginBottom: '0.35rem', fontSize: '0.88rem' }}>
                Missing Information &amp; Coverage Gaps
              </strong>
              <ul style={{ margin: 0, paddingLeft: '1.1rem', fontSize: '0.85rem' }}>
                {(investigation.verdict_stability.missing_information || []).map((item, idx) => (
                  <li key={`miss-${idx}`}>{item}</li>
                ))}
              </ul>
            </div>
            <div className="tl-card-subtle">
              <strong style={{ display: 'block', marginBottom: '0.35rem', fontSize: '0.88rem' }}>
                Weakly Supported Assumptions
              </strong>
              <ul style={{ margin: 0, paddingLeft: '1.1rem', fontSize: '0.85rem' }}>
                {(investigation.verdict_stability.weakly_supported_assumptions || []).map((item, idx) => (
                  <li key={`weak-${idx}`}>{item}</li>
                ))}
              </ul>
            </div>
          </div>
          {(investigation.verdict_stability.hypothetical_revision_conditions || []).length > 0 && (
            <div className="tl-card-subtle" style={{ marginTop: '0.75rem' }}>
              <strong style={{ display: 'block', marginBottom: '0.4rem', fontSize: '0.88rem' }}>
                Evidence Sensitivity — Conditions Under Which This Verdict May Change
              </strong>
              <div className="tl-stack" style={{ gap: '0.5rem' }}>
                {investigation.verdict_stability.hypothetical_revision_conditions.map((cond, idx) => (
                  <div key={`cond-${idx}`} style={{ fontSize: '0.85rem' }}>
                    <span className="tl-chip" style={{ marginRight: '0.45rem', fontSize: '0.72rem' }}>
                      {cond.label}
                    </span>
                    <span>{cond.trigger}</span>
                    <div className="tl-muted" style={{ marginTop: '0.2rem' }}>
                      Potential impact: {cond.potential_impact}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </section>
      )}

      {/* 7. Human Review Notes (Optional Collaborative Fact-Check Record) */}
      <section className="tl-card">
        <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '0.75rem' }}>
          <div className="tl-row" style={{ gap: '0.45rem' }}>
            <ShieldCheck size={18} color="var(--accent-primary)" />
            <h3 className="tl-h3" style={{ margin: 0 }}>
              Human Reviewer Notes ({(investigation.human_reviews || []).length})
            </h3>
          </div>
          <button
            type="button"
            className="tl-btn tl-btn-secondary"
            onClick={() => setShowReviewForm((v) => !v)}
          >
            {showReviewForm ? 'Cancel' : 'Add Reviewer Note'}
          </button>
        </div>

        {showReviewForm && (
          <form onSubmit={handleReviewSubmit} className="tl-card-subtle tl-stack" style={{ marginBottom: '1rem', gap: '0.8rem' }}>
            <div className="tl-grid-2">
              <div>
                <label className="tl-label" htmlFor="rev-name">Reviewer Name</label>
                <input
                  id="rev-name"
                  className="tl-input"
                  value={reviewerName}
                  onChange={(e) => setReviewerName(e.target.value)}
                  placeholder="Your name or newsroom"
                  required
                />
              </div>
              <div>
                <label className="tl-label" htmlFor="rev-verdict">Assessed Verdict</label>
                <select
                  id="rev-verdict"
                  className="tl-select"
                  value={assessedVerdict}
                  onChange={(e) => setAssessedVerdict(e.target.value)}
                >
                  {REVIEW_VERDICTS.map((v) => (
                    <option key={v} value={v}>{v.replace(/_/g, ' ')}</option>
                  ))}
                </select>
              </div>
            </div>
            <div>
              <label className="tl-label" htmlFor="rev-notes">Evidence Notes</label>
              <textarea
                id="rev-notes"
                className="tl-textarea"
                style={{ minHeight: '80px' }}
                value={reviewNotes}
                onChange={(e) => setReviewNotes(e.target.value)}
                placeholder="Document additional primary links or contextual rationale..."
                required
              />
            </div>
            {reviewError && <div className="tl-banner tl-banner-error">{reviewError}</div>}
            <div>
              <button type="submit" className="tl-btn tl-btn-primary" disabled={reviewSubmitting}>
                {reviewSubmitting ? 'Saving...' : 'Save Review Note'}
              </button>
            </div>
          </form>
        )}

        {(investigation.human_reviews || []).length === 0 ? (
          <p className="tl-muted" style={{ margin: 0 }}>
            No human review notes recorded for this investigation yet.
          </p>
        ) : (
          <div className="tl-stack" style={{ gap: '0.65rem' }}>
            {investigation.human_reviews.map((rev) => (
              <div key={rev.id} className="tl-card-subtle">
                <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '0.35rem' }}>
                  <strong>{rev.reviewer_name}</strong>
                  <VerdictBadge verdict={rev.assessed_verdict} />
                </div>
                <p style={{ margin: '0 0 0.25rem' }}>{rev.notes}</p>
                <span className="tl-mono tl-muted">{new Date(rev.created_at).toLocaleString()}</span>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
