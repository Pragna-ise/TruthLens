import React, { Suspense, lazy, useCallback, useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { motion, useReducedMotion } from 'framer-motion';

const EvidenceNetwork3D = lazy(() => import('../components/three/EvidenceNetwork3D'));
import {
  AlertCircle,
  ChevronDown,
  ChevronUp,
  Compass,
  Dna,
  ExternalLink,
  Filter,
  GitBranch,
  Radio,
  Search,
  ShieldAlert,
} from 'lucide-react';
import { fetchEvidenceExplorer } from '../services/api';
import { AnimatedExpandPanel, SkeletonCardGrid } from '../components/motion/MotionPrimitives';

const STREAM_TABS = [
  { id: 'all', label: 'All Evidence Streams', color: '#60a5fa' },
  { id: 'published_news', label: 'Published News Evidence', color: '#10b981' },
  { id: 'community_leads', label: 'Community Leads (Unverified)', color: '#f59e0b' },
  { id: 'provenance', label: 'Information DNA Provenance', color: '#8b5cf6' },
  { id: 'reference_archive', label: 'Primary Reference Archive', color: '#06b6d4' },
];

const CLASS_COLORS = {
  supporting: '#34d399',
  contradicting: '#fb7185',
  mixed: '#fbbf24',
  contextual: '#93c5fd',
};

function EvidenceRelationshipMiniGraph({ record }) {
  const reduced = useReducedMotion();
  const isPublished = record.stream === 'published_news';
  const clsColor = CLASS_COLORS[record.classification] || '#93c5fd';
  const indep = record.source_independence?.is_independent_source;

  return (
    <svg viewBox="0 0 640 120" style={{ width: '100%', height: 'auto', display: 'block', background: 'rgba(6, 10, 19, 0.7)', borderRadius: '10px', border: '1px solid var(--border-subtle)' }} role="img" aria-label="Evidence claim-to-source relationship diagram">
      <rect x="16" y="24" width="185" height="72" rx="10" fill="#11192b" stroke="#3b82f6" strokeWidth="1.5" />
      <text x="28" y="45" fill="#93c5fd" fontSize="10" fontWeight="700">ASSOCIATED CLAIM / ITEM</text>
      <text x="28" y="65" fill="#e2e8f0" fontSize="11">{String(record.associated_claim || '').slice(0, 26)}…</text>
      <text x="28" y="83" fill="#94a3b8" fontSize="9.5">{record.associated_article_publisher || 'Investigation'}</text>

      <line
        x1="201"
        y1="60"
        x2="265"
        y2="60"
        stroke={clsColor}
        strokeWidth="2"
        className={!reduced && isPublished ? 'tl-dna-flow-edge' : ''}
      />
      <rect x="265" y="34" width="110" height="52" rx="10" fill="#0d1424" stroke={clsColor} strokeWidth="1.5" />
      <text x="320" y="56" textAnchor="middle" fill={clsColor} fontSize="10.5" fontWeight="700">
        {String(record.classification || 'contextual').toUpperCase()}
      </text>
      <text x="320" y="73" textAnchor="middle" fill="#cbd5e1" fontSize="9">
        {indep ? 'Independent Path' : 'Dependent / Lead'}
      </text>

      <line x1="375" y1="60" x2="438" y2="60" stroke={clsColor} strokeWidth="2" strokeDasharray={isPublished ? undefined : '4 4'} />
      <rect x="438" y="24" width="186" height="72" rx="10" fill="#11192b" stroke={clsColor} strokeWidth="1.5" />
      <text x="450" y="45" fill={clsColor} fontSize="10" fontWeight="700">{String(record.stream_label || '').slice(0, 26)}</text>
      <text x="450" y="65" fill="#e2e8f0" fontSize="11">{String(record.publisher || '').slice(0, 25)}</text>
      <text x="450" y="83" fill="#94a3b8" fontSize="9.5">ID: {record.evidence_id}</text>
    </svg>
  );
}

export default function EvidenceExplorerPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [stream, setStream] = useState(searchParams.get('stream') || 'all');
  const [classification, setClassification] = useState(searchParams.get('classification') || 'all');
  const [language, setLanguage] = useState(searchParams.get('language') || 'all');
  const [publisher, setPublisher] = useState(searchParams.get('publisher') || '');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [q, setQ] = useState(searchParams.get('q') || '');
  const [articleFilter, setArticleFilter] = useState(searchParams.get('article_id') || '');
  const [invFilter, setInvFilter] = useState(searchParams.get('investigation_id') || '');
  const [page, setPage] = useState(1);

  const [data, setData] = useState({ items: [], total: 0, stream_counts: {}, classification_counts: {}, available_publishers: [], integrity_rules: [] });
  const [expandedId, setExpandedId] = useState('');
  const [show3DNetwork, setShow3DNetwork] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const reduced = useReducedMotion();

  const loadEvidence = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await fetchEvidenceExplorer({
        q,
        stream,
        classification,
        language,
        publisher,
        date_from: dateFrom,
        date_to: dateTo,
        article_id: articleFilter,
        investigation_id: invFilter,
        page,
        page_size: 20,
      });
      setData(res);
    } catch (err) {
      setError(err.message || 'Unable to load evidence records.');
    } finally {
      setLoading(false);
    }
  }, [q, stream, classification, language, publisher, dateFrom, dateTo, articleFilter, invFilter, page]);

  useEffect(() => {
    loadEvidence();
  }, [loadEvidence]);

  const clearContextFilters = () => {
    setArticleFilter('');
    setInvFilter('');
    setSearchParams({});
    setPage(1);
  };

  return (
    <div className="tl-stack" style={{ gap: '1.1rem' }}>
      <header className="tl-card">
        <div className="tl-row" style={{ gap: '0.5rem', marginBottom: '0.35rem', flexWrap: 'wrap' }}>
          <Compass size={19} color="var(--accent-primary)" />
          <span className="tl-chip">Transparent Evidence Inspection Workspace</span>
          <span className="tl-chip">Database-Only Integrity Enforced</span>
        </div>
        <h1 className="tl-h1" style={{ margin: 0 }}>Evidence Explorer</h1>
        <p className="tl-muted" style={{ marginTop: '0.35rem', maxWidth: '820px' }}>
          Inspect exact supporting, contradicting, and contextual excerpts stored in TruthLens alongside publisher provenance, publication &amp; retrieval timestamps, syndication status, and linked Information DNA records. Published news evidence is strictly separated from unverified anonymous community leads and provenance metadata.
        </p>

        {/* Stream Separation Tabs + 3D Evidence Network Toggle */}
        <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem', marginTop: '0.85rem' }}>
          <div className="tl-row" role="tablist" aria-label="Evidence stream filter" style={{ gap: '0.45rem', flexWrap: 'wrap' }}>
            {STREAM_TABS.map((t) => {
              const count = t.id === 'all'
                ? Object.values(data.stream_counts || {}).reduce((a, b) => a + b, 0)
                : (data.stream_counts?.[t.id] || 0);
              const active = stream === t.id;
              return (
                <button
                  key={t.id}
                  type="button"
                  role="tab"
                  aria-selected={active}
                  className={`tl-btn ${active ? 'tl-btn-primary' : 'tl-btn-secondary'}`}
                  style={{ fontSize: '0.8rem', minHeight: '34px' }}
                  onClick={() => { setStream(t.id); setPage(1); }}
                >
                  <span>{t.label}</span>
                  <span className="tl-mono" style={{ opacity: 0.85 }}>({count})</span>
                </button>
              );
            })}
          </div>
          <button
            type="button"
            className={`tl-btn ${show3DNetwork ? 'tl-btn-primary' : 'tl-btn-ghost'}`}
            style={{ fontSize: '0.78rem', minHeight: '34px' }}
            onClick={() => setShow3DNetwork((v) => !v)}
          >
            {show3DNetwork ? 'Hide 3D Evidence Network' : 'Explore 3D Evidence Network'}
          </button>
        </div>

        {show3DNetwork && (data.items || []).length > 0 && (
          <div style={{ marginTop: '0.85rem' }}>
            <Suspense fallback={<div className="tl-skeleton" style={{ height: '300px', borderRadius: '10px' }} />}>
              <EvidenceNetwork3D
                items={data.items}
                onSelectEvidence={(ev) => {
                  if (ev?.evidence_id) setExpandedId(ev.evidence_id);
                }}
              />
            </Suspense>
          </div>
        )}
      </header>

      {/* Integrity Banner */}
      <div className="tl-banner tl-banner-warning">
        <ShieldAlert size={16} style={{ flexShrink: 0 }} />
        <span>
          <strong>Evidence Integrity Policy:</strong> Database presence does NOT verify a claim. Syndicated copies are never counted as independent confirmation, anonymous community leads remain unverified observations, and Information DNA provenance does not prove factual truth.
        </span>
      </div>

      {/* Search & Multi-Facet Filters */}
      <section className="tl-card">
        <form
          onSubmit={(e) => { e.preventDefault(); setPage(1); loadEvidence(); }}
          className="tl-stack"
          style={{ gap: '0.65rem' }}
        >
          <div className="tl-row" style={{ gap: '0.55rem', flexWrap: 'wrap' }}>
            <input
              aria-label="Search evidence excerpts, claims, IDs, or publishers"
              className="tl-input"
              style={{ flex: '1 1 240px' }}
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search evidence ID, claim, excerpt, or publisher..."
            />
            <select aria-label="Filter by evidence classification" className="tl-select" style={{ width: '165px' }} value={classification} onChange={(e) => { setClassification(e.target.value); setPage(1); }}>
              <option value="all">All Classifications</option>
              <option value="supporting">Supporting ({data.classification_counts?.supporting || 0})</option>
              <option value="contradicting">Contradicting ({data.classification_counts?.contradicting || 0})</option>
              <option value="mixed">Mixed ({data.classification_counts?.mixed || 0})</option>
              <option value="contextual">Contextual ({data.classification_counts?.contextual || 0})</option>
            </select>
            <select aria-label="Filter by language" className="tl-select" style={{ width: '140px' }} value={language} onChange={(e) => { setLanguage(e.target.value); setPage(1); }}>
              <option value="all">All Languages</option>
              <option value="en">English (EN)</option>
              <option value="kn">ಕನ್ನಡ (KN)</option>
              <option value="mixed">Code-Mixed</option>
            </select>
            <select aria-label="Filter by publisher" className="tl-select" style={{ width: '180px' }} value={publisher} onChange={(e) => { setPublisher(e.target.value); setPage(1); }}>
              <option value="">All Publishers</option>
              {(data.available_publishers || []).map((p) => (
                <option key={p} value={p}>{p}</option>
              ))}
            </select>
            <input aria-label="From date" type="date" className="tl-input" style={{ width: '145px' }} value={dateFrom} onChange={(e) => { setDateFrom(e.target.value); setPage(1); }} />
            <input aria-label="To date" type="date" className="tl-input" style={{ width: '145px' }} value={dateTo} onChange={(e) => { setDateTo(e.target.value); setPage(1); }} />
            <button type="submit" className="tl-btn tl-btn-secondary">
              <Search size={14} /> Filter
            </button>
          </div>

          {(articleFilter || invFilter) && (
            <div className="tl-row" style={{ gap: '0.5rem', flexWrap: 'wrap' }}>
              <span className="tl-chip"><Filter size={12} /> Scoped to {articleFilter ? `Article ${articleFilter}` : `Investigation ${invFilter}`}</span>
              <button type="button" className="tl-btn tl-btn-ghost" style={{ minHeight: '28px', fontSize: '0.76rem' }} onClick={clearContextFilters}>
                Clear Context Filter
              </button>
            </div>
          )}
        </form>
      </section>

      {error && (
        <div className="tl-banner tl-banner-error" role="alert">
          <AlertCircle size={16} /> <span>{error}</span>
        </div>
      )}

      {/* Results List */}
      {loading ? (
        <SkeletonCardGrid count={6} height="110px" columnsClass="tl-grid-2" />
      ) : data.items.length === 0 ? (
        <div className="tl-card" style={{ textAlign: 'center', padding: '2rem' }}>
          <p className="tl-muted" style={{ margin: 0 }}>
            No evidence records matched your current filters. Adjust filters or poll new articles on <Link to="/live-news">Live News</Link>.
          </p>
        </div>
      ) : (
        <div className="tl-stack" style={{ gap: '0.75rem' }}>
          <div className="tl-muted" style={{ fontSize: '0.82rem' }}>
            Showing <strong>{data.items.length}</strong> of <strong>{data.total}</strong> real stored evidence records (Page {page})
          </div>

          {data.items.map((rec, idx) => {
            const isOpen = expandedId === rec.evidence_id;
            const clsCol = CLASS_COLORS[rec.classification] || '#93c5fd';
            const isComm = rec.stream === 'community_leads';
            const isProv = rec.stream === 'provenance';

            return (
              <motion.article
                key={rec.evidence_id}
                className="tl-card tl-stack"
                style={{
                  gap: '0.55rem',
                  borderColor: isComm ? 'rgba(245, 158, 11, 0.35)' : (isProv ? 'rgba(139, 92, 246, 0.35)' : undefined),
                }}
                initial={reduced ? false : { opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: reduced ? 0 : 0.18, delay: reduced ? 0 : Math.min(idx * 0.025, 0.2) }}
              >
                <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.45rem' }}>
                  <div className="tl-row" style={{ gap: '0.4rem', flexWrap: 'wrap' }}>
                    <span className="tl-mono tl-chip" style={{ fontSize: '0.72rem' }}>{rec.evidence_id}</span>
                    <span className="tl-chip" style={{ borderColor: clsCol, color: clsCol, fontSize: '0.72rem' }}>
                      {String(rec.classification || 'contextual').toUpperCase()}
                    </span>
                    <span className="tl-chip" style={{ fontSize: '0.72rem' }}>
                      {isComm && <Radio size={11} />} {isProv && <Dna size={11} />} {rec.stream_label}
                    </span>
                    <span className="tl-chip" style={{ fontSize: '0.72rem' }}>{String(rec.language || 'en').toUpperCase()}</span>
                    {rec.source_independence && (
                      <span
                        className="tl-chip"
                        style={{
                          fontSize: '0.72rem',
                          borderColor: rec.source_independence.is_independent_source ? '#34d399' : '#fbbf24',
                          color: rec.source_independence.is_independent_source ? '#34d399' : '#fbbf24',
                        }}
                      >
                        <GitBranch size={11} />{' '}
                        {rec.source_independence.is_independent_source
                          ? 'Independent Source'
                          : `Non-Independent (${String(rec.source_independence.dna_dependency_type || '').replace(/_/g, ' ')})`}
                      </span>
                    )}
                  </div>
                  <button
                    type="button"
                    className="tl-btn tl-btn-ghost"
                    style={{ minHeight: '30px', fontSize: '0.78rem' }}
                    aria-expanded={isOpen}
                    onClick={() => setExpandedId(isOpen ? '' : rec.evidence_id)}
                  >
                    {isOpen ? <><ChevronUp size={14} /> Hide Details</> : <><ChevronDown size={14} /> Inspect Evidence</>}
                  </button>
                </div>

                <div>
                  <div className="tl-muted" style={{ fontSize: '0.78rem' }}>
                    Associated Claim / Item: <strong style={{ color: 'var(--text-primary)' }}>{rec.associated_claim}</strong>
                  </div>
                  <div style={{ fontSize: '0.92rem', fontWeight: 600, marginTop: '0.2rem' }}>
                    {rec.publisher} — {rec.original_article_title}
                  </div>
                </div>

                <blockquote style={{ margin: '0.15rem 0', paddingLeft: '0.7rem', borderLeft: `2px solid ${clsCol}`, color: 'var(--text-secondary)', fontSize: '0.84rem' }}>
                  &ldquo;{rec.relevant_excerpt}&rdquo;
                </blockquote>

                <div className="tl-mono tl-muted" style={{ fontSize: '0.74rem' }}>
                  Published: {rec.published_at || 'Unknown'} · Retrieved: {rec.retrieved_at || 'Unknown'} · Parent Org: {rec.parent_organization}
                </div>

                <AnimatedExpandPanel open={isOpen}>
                  <div className="tl-stack" style={{ gap: '0.65rem', paddingTop: '0.65rem', borderTop: '1px solid var(--border-subtle)', marginTop: '0.25rem' }}>
                    <EvidenceRelationshipMiniGraph record={rec} />

                    <div className="tl-grid-2" style={{ gap: '0.65rem' }}>
                      <div className="tl-card-subtle" style={{ fontSize: '0.82rem' }}>
                        <strong>Why This Record Was Matched</strong>
                        <p className="tl-muted" style={{ margin: '0.3rem 0 0' }}>{rec.matching_explanation}</p>
                        {rec.discrepancy_classification && (
                          <div style={{ marginTop: '0.35rem' }}>
                            <span className="tl-chip" style={{ fontSize: '0.7rem' }}>
                              Relationship: {String(rec.discrepancy_classification).replace(/_/g, ' ')}
                            </span>
                          </div>
                        )}
                      </div>

                      <div className="tl-card-subtle" style={{ fontSize: '0.82rem' }}>
                        <strong>Source Independence &amp; Syndication Audit</strong>
                        <p className="tl-muted" style={{ margin: '0.3rem 0 0' }}>
                          {rec.source_independence?.explanation || 'No syndication conflict detected.'}
                        </p>
                        {rec.source_independence?.excluded_from_independent_reason && (
                          <div className="tl-muted" style={{ marginTop: '0.3rem', color: '#fbbf24', fontSize: '0.76rem' }}>
                            {rec.source_independence.excluded_from_independent_reason}
                          </div>
                        )}
                      </div>
                    </div>

                    <div className="tl-muted" style={{ fontSize: '0.78rem' }}>{rec.integrity_note}</div>

                    <div className="tl-row" style={{ gap: '0.5rem', flexWrap: 'wrap' }}>
                      {rec.source_url && (
                        <a href={rec.source_url} target="_blank" rel="noopener noreferrer" className="tl-btn tl-btn-secondary" style={{ fontSize: '0.78rem' }}>
                          <ExternalLink size={13} /> Open Original Article
                        </a>
                      )}
                      {rec.associated_investigation_id && (
                        <Link to={`/investigation/${encodeURIComponent(rec.associated_investigation_id)}`} className="tl-btn tl-btn-ghost" style={{ fontSize: '0.78rem' }}>
                          Open Investigation ({rec.associated_investigation_id})
                        </Link>
                      )}
                      {(rec.related_dna_traces || []).slice(0, 2).map((dnaId) => (
                        <Link key={dnaId} to={`/information-dna?id=${encodeURIComponent(dnaId)}`} className="tl-btn tl-btn-ghost" style={{ fontSize: '0.78rem' }}>
                          <Dna size={13} /> Information DNA ({dnaId})
                        </Link>
                      ))}
                    </div>
                  </div>
                </AnimatedExpandPanel>
              </motion.article>
            );
          })}

          {data.total > 20 && (
            <div className="tl-row" style={{ justifyContent: 'center', gap: '0.6rem', marginTop: '0.4rem' }}>
              <button type="button" className="tl-btn tl-btn-secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</button>
              <span className="tl-muted">Page {page} of {Math.ceil(data.total / 20)}</span>
              <button type="button" className="tl-btn tl-btn-secondary" disabled={page * 20 >= data.total} onClick={() => setPage((p) => p + 1)}>Next</button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
