import React, { Suspense, lazy, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import {
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  Clock,
  Database,
  Dna,
  Download,
  FileText,
  Film,
  Globe,
  HelpCircle,
  Info,
  Link2,
  Loader2,
  Search,
  ShieldAlert,
  Sparkles,
} from 'lucide-react';
import {
  AnimatedCard,
  AnimatedExpandPanel,
  WalkthroughVideoPlayer,
} from '../components/motion/MotionPrimitives';
import {
  exportDnaReport,
  fetchLiveNews,
  getDnaInvestigation,
  listDnaInvestigations,
  previewDnaMatches,
  traceDnaFromNews,
  traceDnaGuided,
} from '../services/api';

const Provenance3DGraph = lazy(() => import('../components/three/Provenance3DGraph'));

const INPUT_MODES = [
  { id: 'url', label: '1. Article URL', icon: Globe, desc: 'Paste an accessible news article URL (SSRF & robots.txt checked)' },
  { id: 'text', label: '2. Article Text', icon: FileText, desc: 'Paste a complete article, headline, or excerpt (EN / ಕನ್ನಡ / Mixed)' },
  { id: 'description', label: '3. Story Description', icon: Search, desc: 'Describe a specific real-world event or claim' },
];

const ORIGIN_LABELS = {
  confirmed_original_source: { text: 'CONFIRMED ORIGINAL SOURCE', color: '#10b981' },
  earliest_discovered_report: { text: 'EARLIEST DISCOVERED REPORT', color: '#3b82f6' },
  ORIGIN_NOT_ESTABLISHED: { text: 'ORIGIN NOT ESTABLISHED', color: '#f59e0b' },
};

const EXAMPLE_INPUTS = {
  url: 'https://www.thehindu.com/news/national/',
  text: 'Bengaluru Metro Rail Corporation (BMRCL) announced updated trial schedules for the Yellow Line linking RV Road and Bommasandra in Karnataka. Officials noted that independent safety inspections are underway before commercial operations.',
  description: 'A bridge collapse was reported in Karnataka. Find related reports, identify the earliest discovered publication, compare publishers and trace possible syndication.',
};

// Clearly isolated Demonstration Trace (NEVER mixed with genuine database results!)
const DEMO_TRACE_RESULT = {
  id: 'DEMO-DNA-ILLUSTRATIVE',
  title: 'Demonstration Trace: Coastal Flood Alert Propagation (Illustrative Data)',
  status: 'completed',
  is_demonstration_data: true,
  origin_discovery: {
    origin_status: 'earliest_discovered_report',
    origin_publisher: 'Demo Regional Wire A',
    origin_timestamp: '2026-12-20T08:15:00Z',
    explanation:
      'Demo Regional Wire A carries the earliest stored timestamp (08:15 UTC) in this illustrative set, but is classified as EARLIEST DISCOVERED REPORT rather than CONFIRMED ORIGINAL SOURCE because an earlier unindexed bulletin may exist.',
    caveat: 'ILLUSTRATIVE DEMONSTRATION DATA ONLY — NOT sourced from live publisher records in TruthLens.',
  },
  independence_analysis: {
    articles_retrieved: 4,
    distinct_publishers: 4,
    identifiable_original_sources: 1,
    independent_primary_references: 2,
    suspected_syndicated_reports: 2,
    unresolved_relationships: 0,
    amplification_warning: '2 of 4 demonstration articles share syndicated wire phrasing and collapse into ONE reporting path.',
  },
  articles: [
    { id: 'demo-1', publisher: 'Demo Regional Wire A', title: 'Coastal Karnataka flood alert issued across 3 districts', language: 'en', published_at: '2026-12-20T08:15:00Z', source_type: 'wire_service' },
    { id: 'demo-2', publisher: 'Demo Daily B', title: 'Coastal Karnataka flood alert issued across 3 districts (Wire Copy)', language: 'en', published_at: '2026-12-20T08:42:00Z', source_type: 'news_article' },
    { id: 'demo-3', publisher: 'Demo Independent C', title: 'Field report: Coastal villages prepare shelters ahead of heavy rain', language: 'en', published_at: '2026-12-20T09:30:00Z', source_type: 'news_article' },
    { id: 'demo-4', publisher: 'Demo Kannada Desk D', title: 'ಕರಾವಳಿ ಕರ್ನಾಟಕದಲ್ಲಿ ಭಾರೀ ಮಳೆ ಎಚ್ಚರಿಕೆ: ಮೂರು ಜಿಲ್ಲೆಗಳಲ್ಲಿ ಮುನ್ನೆಚ್ಚರಿಕೆ', language: 'kn', published_at: '2026-12-20T10:05:00Z', source_type: 'news_article' },
  ],
  timeline: [
    { id: 'dt-1', event_type: 'earliest_discovered_report', timestamp_value: '2026-12-20T08:15:00Z', timestamp_type: 'published_at', summary: 'Demo Regional Wire A published the earliest timestamped report in this demonstration set.' },
    { id: 'dt-2', event_type: 'likely_syndication', timestamp_value: '2026-12-20T08:42:00Z', timestamp_type: 'published_at', summary: 'Demo Daily B published a closely matching wire reprint 27 minutes later.' },
    { id: 'dt-3', event_type: 'independent_reporting', timestamp_value: '2026-12-20T09:30:00Z', timestamp_type: 'published_at', summary: 'Demo Independent C published distinct on-ground shelter reporting.' },
    { id: 'dt-4', event_type: 'cross_lingual_coverage', timestamp_value: '2026-12-20T10:05:00Z', timestamp_type: 'published_at', summary: 'Demo Kannada Desk D reported the same coastal alert in Kannada without assumed verbatim translation.' },
  ],
  source_dependencies: [
    { id: 'dd-1', source_publisher: 'Demo Regional Wire A', target_publisher: 'Demo Daily B', relationship_type: 'likely_syndication', direction_basis: 'published_timestamp', explanation: 'High shingle overlap and wire attribution indicate syndication.' },
    { id: 'dd-2', source_publisher: 'Demo Regional Wire A', target_publisher: 'Demo Independent C', relationship_type: 'independent_reporting', direction_basis: 'distinct_reporting', explanation: 'Distinct interviews and wording indicate independent reporting.' },
  ],
  cross_lingual_propagation: [
    { publisher_a: 'Demo Regional Wire A', language_a: 'en', publisher_b: 'Demo Kannada Desk D', language_b: 'kn', propagation_status: 'possible_cross_lingual_related_reporting', explanation: 'Shared geographic and event entities across English and Kannada without assuming direct translation.' },
  ],
  primary_sources: [
    { document_label: 'Demo State Disaster Bulletin #14', source_type: 'official_government_bulletin', citing_article_count: 2 },
  ],
  unresolved_relationships: [],
  provenance_graph: {
    nodes: [
      { id: 'demo-1', label: 'Demo Regional Wire A', title: 'Coastal Karnataka flood alert issued across 3 districts', language: 'en', published_at: '2026-12-20T08:15:00Z', is_earliest: true, role: 'earliest_discovered_report' },
      { id: 'demo-2', label: 'Demo Daily B', title: 'Wire reprint of coastal alert', language: 'en', published_at: '2026-12-20T08:42:00Z', is_syndicated: true, relationship_type: 'likely_syndication' },
      { id: 'demo-3', label: 'Demo Independent C', title: 'Independent shelter field report', language: 'en', published_at: '2026-12-20T09:30:00Z', relationship_type: 'independent_reporting' },
      { id: 'demo-4', label: 'Demo Kannada Desk D', title: 'ಕರಾವಳಿ ಕರ್ನಾಟಕದಲ್ಲಿ ಭಾರೀ ಮಳೆ ಎಚ್ಚರಿಕೆ', language: 'kn', published_at: '2026-12-20T10:05:00Z', relationship_type: 'cross_lingual' },
    ],
    edges: [
      { source: 'demo-1', target: 'demo-2', relationship_type: 'likely_syndication' },
      { source: 'demo-1', target: 'demo-3', relationship_type: 'independent_reporting' },
      { source: 'demo-1', target: 'demo-4', relationship_type: 'cross_lingual_related' },
    ],
  },
  limitations: [
    'THIS IS DEMONSTRATION DATA ONLY — never mixed with live TruthLens news records.',
    'Provenance tracing shows origin and spread; it NEVER proves factual accuracy.',
  ],
};

export default function InformationDnaPage() {
  const [searchParams] = useSearchParams();
  const reduced = useReducedMotion();

  // Guided 3-Mode Input Workspace State
  const [inputMode, setInputMode] = useState('url'); // 'url' | 'text' | 'description'
  const [articleUrl, setArticleUrl] = useState('');
  const [manualFallbackText, setManualFallbackText] = useState('');
  const [showManualFallback, setShowManualFallback] = useState(false);

  const [articleText, setArticleText] = useState('');
  const [optionalPublisher, setOptionalPublisher] = useState('');
  const [optionalPubDate, setOptionalPubDate] = useState('');

  const [storyDescription, setStoryDescription] = useState('');

  // Pre-Trace Preview, Trace Results & Sidebar State
  const [preview, setPreview] = useState(null);
  const [checkingDb, setCheckingDb] = useState(false);
  const [tracing, setTracing] = useState(false);
  const [activeStage, setActiveStage] = useState('');
  const [error, setError] = useState('');

  const [result, setResult] = useState(null);
  const [selectedNode, setSelectedNode] = useState(null);
  const [graphView, setGraphView] = useState('3d');
  const [showExamples, setShowExamples] = useState(false);
  const [showExplainer, setShowExplainer] = useState(false);
  const [exportOutput, setExportOutput] = useState(null);

  const [savedList, setSavedList] = useState([]);
  const [recentNews, setRecentNews] = useState([]);

  const loadSidebar = async () => {
    try {
      const [dnas, newsRes] = await Promise.all([
        listDnaInvestigations({ page: 1, page_size: 12 }),
        fetchLiveNews({ page: 1, page_size: 8 }),
      ]);
      setSavedList(dnas.items || []);
      setRecentNews(newsRes.items || []);
    } catch {
      // non-blocking
    }
  };

  useEffect(() => {
    loadSidebar();
    const initialId = searchParams.get('id');
    if (initialId) {
      handleOpenSaved(initialId);
    }
  }, [searchParams]);

  const buildGuidedPayload = () => ({
    input_mode: inputMode,
    url: inputMode === 'url' ? articleUrl.trim() : undefined,
    text: inputMode === 'text' ? articleText.trim() : undefined,
    description: inputMode === 'description' ? storyDescription.trim() : undefined,
    publisher: optionalPublisher.trim() || undefined,
    published_at: optionalPubDate.trim() || undefined,
    manual_fallback_text: inputMode === 'url' && manualFallbackText.trim() ? manualFallbackText.trim() : undefined,
  });

  const handleCheckMatches = async () => {
    setError('');
    setCheckingDb(true);
    setActiveStage('Validating input, detecting language & checking TruthLens database matches…');
    try {
      const res = await previewDnaMatches(buildGuidedPayload());
      setPreview(res);
      if (res.url_extraction?.status === 'failed') {
        setShowManualFallback(true);
      }
    } catch (err) {
      setError(err.message || 'Unable to validate input or search database.');
    } finally {
      setCheckingDb(false);
      setActiveStage('');
    }
  };

  const handleStartTrace = async (e) => {
    e.preventDefault();
    setError('');
    setExportOutput(null);
    setSelectedNode(null);
    setTracing(true);
    setActiveStage('Validating story input, matching stored TruthLens articles & building provenance graph…');
    try {
      const res = await traceDnaGuided(buildGuidedPayload());
      if (res.preview) setPreview(res.preview);
      if (res.status === 'url_extraction_failed') {
        setShowManualFallback(true);
        setResult(res);
      } else {
        setResult(res);
        if (res.id) loadSidebar();
      }
    } catch (err) {
      setError(err.message || 'Information DNA trace failed.');
    } finally {
      setTracing(false);
      setActiveStage('');
    }
  };

  const handleOpenSaved = async (id) => {
    setTracing(true);
    setError('');
    setExportOutput(null);
    setSelectedNode(null);
    setActiveStage('Loading persisted Information DNA trace…');
    try {
      const data = await getDnaInvestigation(id);
      setResult(data);
    } catch (err) {
      setError(err.message || 'Unable to load saved Information DNA trace.');
    } finally {
      setTracing(false);
      setActiveStage('');
    }
  };

  const handleQuickTraceLiveNews = async (newsId) => {
    setTracing(true);
    setError('');
    setExportOutput(null);
    setSelectedNode(null);
    setActiveStage('Matching related stored articles & computing provenance graph…');
    try {
      const data = await traceDnaFromNews(newsId);
      setResult(data);
      loadSidebar();
    } catch (err) {
      setError(err.message || 'Unable to trace selected Live News article.');
    } finally {
      setTracing(false);
      setActiveStage('');
    }
  };

  const handleExport = async (fmt) => {
    if (!result?.id || result.is_demonstration_data) return;
    try {
      const rep = await exportDnaReport(result.id, fmt);
      setExportOutput(rep);
    } catch (err) {
      setError(err.message || 'Export failed.');
    }
  };

  const render2dSvgGraph = (graph) => {
    const nodes = graph?.nodes || [];
    const edges = graph?.edges || [];
    if (!nodes.length) {
      return <div className="tl-card-subtle tl-muted">No provenance nodes available for this trace.</div>;
    }
    const width = 760;
    const height = Math.max(240, nodes.length * 56);
    const coords = {};
    nodes.forEach((n, idx) => {
      coords[n.id] = {
        x: 110 + ((idx % 3) * 240),
        y: 54 + Math.floor(idx / 3) * 92,
      };
    });
    return (
      <div style={{ overflowX: 'auto' }}>
        <svg viewBox={`0 0 ${width} ${height}`} style={{ width: '100%', minWidth: '520px', height: `${Math.min(height, 360)}px`, background: '#070c18', borderRadius: '10px', border: '1px solid var(--border-subtle)' }}>
          {edges.map((e, idx) => {
            const p1 = coords[e.source || e.source_id];
            const p2 = coords[e.target || e.target_id];
            if (!p1 || !p2) return null;
            const isSyn = /syndicat|agency|copy|same_parent/i.test(e.relationship_type || '');
            return (
              <line
                key={idx}
                x1={p1.x}
                y1={p1.y}
                x2={p2.x}
                y2={p2.y}
                stroke={isSyn ? '#f59e0b' : '#3b82f6'}
                strokeWidth="2"
                strokeDasharray={isSyn ? '5 4' : undefined}
              />
            );
          })}
          {nodes.map((n) => {
            const c = coords[n.id];
            const col = n.is_earliest ? '#10b981' : (n.is_syndicated ? '#f59e0b' : '#3b82f6');
            return (
              <g key={n.id} style={{ cursor: 'pointer' }} onClick={() => setSelectedNode(n)}>
                <circle cx={c.x} cy={c.y} r="14" fill={col} stroke="#e2e8f0" strokeWidth="1.5" />
                <text x={c.x + 20} y={c.y + 4} fill="#e2e8f0" fontSize="11" fontWeight="600">
                  {(n.label || n.publisher || n.id).slice(0, 26)}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    );
  };

  const originMeta = result
    ? (ORIGIN_LABELS[result.origin_discovery?.origin_status] || ORIGIN_LABELS.ORIGIN_NOT_ESTABLISHED)
    : null;

  return (
    <div className="tl-stack" style={{ gap: '1.25rem' }}>
      {/* Redesigned Workspace Header (Part B) */}
      <AnimatedCard>
        <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.7rem' }}>
          <div style={{ maxWidth: '820px' }}>
            <div className="tl-row" style={{ gap: '0.45rem', marginBottom: '0.4rem', flexWrap: 'wrap' }}>
              <span className="tl-chip" style={{ background: 'rgba(139, 92, 246, 0.14)', color: '#c4b5fd', borderColor: 'rgba(139, 92, 246, 0.35)' }}>
                <Dna size={12} aria-hidden="true" /> Information DNA · Provenance Intelligence
              </span>
              <span className="tl-chip" style={{ fontSize: '0.72rem' }}>Provenance Is NOT Proof of Factual Truth</span>
            </div>
            <h1 className="tl-h1" style={{ margin: '0 0 0.35rem' }}>Trace a Story&apos;s Information DNA</h1>
            <p className="tl-lead" style={{ margin: 0 }}>
              Discover where a story was first reported, how it spread across publishers and whether multiple articles represent independent reporting.
            </p>
          </div>
          <button type="button" className="tl-btn tl-btn-secondary" onClick={() => setShowExplainer((s) => !s)}>
            <Film size={14} /> {showExplainer ? 'Hide Overview Video' : 'Understanding Information DNA'}
          </button>
        </div>

        <AnimatedExpandPanel open={showExplainer}>
          <div style={{ marginTop: '0.9rem' }}>
            <WalkthroughVideoPlayer
              src="/media/understanding-information-dna.mp4"
              poster="/media/understanding-information-dna-poster.png"
              captionsSrc="/media/understanding-information-dna-captions.vtt"
              title="Understanding Information DNA — From Story Origin to Source Propagation"
              badgeLabel="8-Scene Visual Overview · Demonstration Data"
              captionText="Original 24-second 8-scene visual walkthrough explaining story origin, syndication, cross-lingual links, and why provenance is not proof of truth."
            />
          </div>
        </AnimatedExpandPanel>
      </AnimatedCard>

      {/* Main Grid: Guided 3-Mode Input Workspace + Saved Traces / Quick Live News Sidebar */}
      <div className="tl-grid-2" style={{ alignItems: 'start', gridTemplateColumns: 'minmax(0, 1.65fr) minmax(0, 0.9fr)', gap: '1.1rem' }}>
        <AnimatedCard delay={0.04}>
          {/* 3 Easy-to-Switch Input Mode Tabs */}
          <div className="tl-tabs" role="tablist" aria-label="Information DNA input method" style={{ marginBottom: '1rem', flexWrap: 'wrap' }}>
            {INPUT_MODES.map((m) => {
              const Icon = m.icon;
              const active = inputMode === m.id;
              return (
                <button
                  key={m.id}
                  type="button"
                  role="tab"
                  aria-selected={active}
                  className={`tl-tab ${active ? 'active' : ''}`}
                  onClick={() => { setInputMode(m.id); setError(''); setPreview(null); }}
                >
                  <Icon size={14} aria-hidden="true" /> {m.label}
                </button>
              );
            })}
          </div>

          <form onSubmit={handleStartTrace} className="tl-stack" style={{ gap: '0.9rem' }}>
            <AnimatePresence mode="wait">
              <motion.div
                key={inputMode}
                initial={reduced ? false : { opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={reduced ? undefined : { opacity: 0, y: -6 }}
                transition={{ duration: reduced ? 0 : 0.16 }}
                className="tl-stack"
                style={{ gap: '0.8rem' }}
              >
                {inputMode === 'url' && (
                  <>
                    <div>
                      <label htmlFor="dna-input-url" className="tl-label">News Article URL</label>
                      <input
                        id="dna-input-url"
                        type="url"
                        className="tl-input"
                        value={articleUrl}
                        onChange={(e) => setArticleUrl(e.target.value)}
                        placeholder="https://www.thehindu.com/news/..."
                        required
                      />
                      <div className="tl-muted" style={{ fontSize: '0.76rem', marginTop: '0.25rem' }}>
                        Extracts title, publisher, publication timestamp, article text, language, claims &amp; entities where permitted (SSRF, redirect &amp; robots.txt protected).
                      </div>
                    </div>

                    {showManualFallback && (
                      <div className="tl-card-subtle tl-stack" style={{ gap: '0.45rem', borderColor: '#f59e0b' }}>
                        <label htmlFor="dna-url-fallback" className="tl-label" style={{ color: '#fcd34d' }}>
                          Manual Article Text Fallback (URL extraction failed or blocked)
                        </label>
                        <textarea
                          id="dna-url-fallback"
                          className="tl-textarea"
                          rows={4}
                          value={manualFallbackText}
                          onChange={(e) => setManualFallbackText(e.target.value)}
                          placeholder="Paste the article headline and text manually to continue tracing against the TruthLens database..."
                        />
                      </div>
                    )}
                  </>
                )}

                {inputMode === 'text' && (
                  <>
                    <div>
                      <label htmlFor="dna-input-text" className="tl-label">
                        Complete News Article, Headline, or Excerpt (English, ಕನ್ನಡ, or Code-Mixed)
                      </label>
                      <textarea
                        id="dna-input-text"
                        className="tl-textarea"
                        rows={6}
                        value={articleText}
                        onChange={(e) => setArticleText(e.target.value)}
                        placeholder="Paste a complete news article, headline, or excerpt in English, Kannada, or code-mixed text..."
                        required
                        minLength={20}
                      />
                    </div>
                    <div className="tl-grid-2">
                      <div>
                        <label htmlFor="dna-opt-pub" className="tl-label">Publisher (optional)</label>
                        <input
                          id="dna-opt-pub"
                          className="tl-input"
                          value={optionalPublisher}
                          onChange={(e) => setOptionalPublisher(e.target.value)}
                          placeholder="e.g., Deccan Herald, TV9 Kannada"
                        />
                      </div>
                      <div>
                        <label htmlFor="dna-opt-date" className="tl-label">Publication Date / Timestamp (optional)</label>
                        <input
                          id="dna-opt-date"
                          className="tl-input"
                          value={optionalPubDate}
                          onChange={(e) => setOptionalPubDate(e.target.value)}
                          placeholder="e.g., 2026-12-25T08:30:00Z"
                        />
                      </div>
                    </div>
                  </>
                )}

                {inputMode === 'description' && (
                  <div>
                    <label htmlFor="dna-input-desc" className="tl-label">Specific Event or News Story Description</label>
                    <textarea
                      id="dna-input-desc"
                      className="tl-textarea"
                      rows={4}
                      value={storyDescription}
                      onChange={(e) => setStoryDescription(e.target.value)}
                      placeholder="e.g., A bridge collapse was reported in Karnataka. Find related reports, identify the earliest discovered publication, compare publishers and trace possible syndication."
                      required
                      minLength={12}
                    />
                    <div className="tl-muted" style={{ fontSize: '0.76rem', marginTop: '0.25rem' }}>
                      Provide specific people, places, dates, or events. Broad terms such as <strong>&quot;politics&quot;</strong>, <strong>&quot;sports&quot;</strong>, or <strong>&quot;technology&quot;</strong> are insufficient for meaningful provenance tracing.
                    </div>
                  </div>
                )}
              </motion.div>
            </AnimatePresence>

            {/* Real Processing Status (Shown ONLY while genuine work runs!) */}
            {(checkingDb || tracing) && activeStage && (
              <div className="tl-card-subtle tl-row" role="status" aria-live="polite" style={{ gap: '0.55rem', borderColor: 'rgba(139, 92, 246, 0.45)' }}>
                <Loader2 size={15} className="tl-spin" color="#c4b5fd" />
                <span style={{ fontSize: '0.84rem' }}>{activeStage}</span>
              </div>
            )}

            {error && (
              <div className="tl-banner tl-banner-error" role="alert">
                <AlertTriangle size={16} style={{ flexShrink: 0 }} />
                <span>{error}</span>
              </div>
            )}

            {/* Pre-Trace Database Matching & Validation Summary */}
            {preview && (
              <div
                className="tl-card-subtle tl-stack"
                style={{
                  gap: '0.5rem',
                  borderLeft: `3px solid ${preview.valid && preview.sufficient_for_trace ? '#10b981' : '#f59e0b'}`,
                }}
              >
                <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.4rem' }}>
                  <strong style={{ fontSize: '0.86rem' }}>Database Match &amp; Input Validation Check</strong>
                  <div className="tl-row" style={{ gap: '0.35rem', flexWrap: 'wrap' }}>
                    {preview.detected_language?.name && (
                      <span className="tl-chip" style={{ fontSize: '0.7rem' }}>Language: {preview.detected_language.name}</span>
                    )}
                    <span className="tl-chip" style={{ fontSize: '0.7rem', borderColor: '#10b981', color: '#6ee7b7' }}>
                      Exact matches: {preview.exact_match_count ?? 0}
                    </span>
                    <span className="tl-chip" style={{ fontSize: '0.7rem', borderColor: '#3b82f6', color: '#93c5fd' }}>
                      Related stories: {preview.related_match_count ?? 0}
                    </span>
                  </div>
                </div>
                {preview.warning && (
                  <div className="tl-muted" style={{ fontSize: '0.8rem', color: '#fcd34d' }}>
                    {preview.warning}
                  </div>
                )}
                {(preview.exact_matches?.length > 0 || preview.related_matches?.length > 0) && (
                  <div className="tl-stack" style={{ gap: '0.3rem', maxHeight: '160px', overflowY: 'auto' }}>
                    {[...(preview.exact_matches || []), ...(preview.related_matches || [])].slice(0, 5).map((m) => (
                      <div key={m.id} className="tl-row" style={{ justifyContent: 'space-between', gap: '0.4rem', fontSize: '0.76rem' }}>
                        <span style={{ flex: 1 }}>
                          <strong>{m.publisher}</strong>: {m.title}
                        </span>
                        <span className="tl-chip" style={{ fontSize: '0.66rem' }}>
                          {m.match_type === 'exact_match' ? 'Exact Match' : 'Possible Related'}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Action Buttons */}
            <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem' }}>
              <button
                type="button"
                className="tl-btn tl-btn-secondary"
                disabled={checkingDb || tracing}
                onClick={handleCheckMatches}
              >
                <Database size={14} /> {checkingDb ? 'Checking DB…' : 'Check Database Matches'}
              </button>
              <button
                type="submit"
                className="tl-btn tl-btn-primary"
                disabled={tracing || checkingDb}
              >
                {tracing ? <Loader2 size={15} className="tl-spin" /> : <Dna size={15} />}
                {tracing ? 'Tracing Information DNA…' : 'Start Trace'}
              </button>
            </div>
          </form>

          {/* Guidance Note + Expandable Examples Directly Below Input (Part D) */}
          <div style={{ marginTop: '1rem', paddingTop: '0.85rem', borderTop: '1px solid var(--border-subtle)' }}>
            <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.45rem' }}>
              <p className="tl-muted" style={{ margin: 0, fontSize: '0.8rem', flex: '1 1 280px' }}>
                <Info size={13} style={{ verticalAlign: 'middle', marginRight: '0.3rem' }} />
                Best results are obtained when you provide a specific news article or event with identifiable details. Results depend on the relevant articles available in the TruthLens database.
              </p>
              <button
                type="button"
                className="tl-btn tl-btn-ghost"
                style={{ minHeight: '28px', fontSize: '0.76rem' }}
                onClick={() => setShowExamples((v) => !v)}
                aria-expanded={showExamples}
              >
                {showExamples ? <><ChevronUp size={13} /> Hide Examples</> : <><ChevronDown size={13} /> View Example Inputs</>}
              </button>
            </div>

            <AnimatedExpandPanel open={showExamples}>
              <div className="tl-stack" style={{ gap: '0.55rem', marginTop: '0.7rem' }}>
                <div className="tl-card-subtle tl-row" style={{ justifyContent: 'space-between', gap: '0.5rem', flexWrap: 'wrap' }}>
                  <div style={{ flex: '1 1 240px', fontSize: '0.78rem' }}>
                    <strong>Example Article URL:</strong> <span className="tl-mono tl-muted">{EXAMPLE_INPUTS.url}</span>
                  </div>
                  <button
                    type="button"
                    className="tl-btn tl-btn-ghost"
                    style={{ minHeight: '26px', fontSize: '0.73rem' }}
                    onClick={() => { setInputMode('url'); setArticleUrl(EXAMPLE_INPUTS.url); setPreview(null); }}
                  >
                    Use URL Example
                  </button>
                </div>

                <div className="tl-card-subtle tl-row" style={{ justifyContent: 'space-between', gap: '0.5rem', flexWrap: 'wrap' }}>
                  <div style={{ flex: '1 1 240px', fontSize: '0.78rem' }}>
                    <strong>Example Complete Article Text:</strong> <span className="tl-muted">{EXAMPLE_INPUTS.text.slice(0, 120)}…</span>
                  </div>
                  <button
                    type="button"
                    className="tl-btn tl-btn-ghost"
                    style={{ minHeight: '26px', fontSize: '0.73rem' }}
                    onClick={() => { setInputMode('text'); setArticleText(EXAMPLE_INPUTS.text); setOptionalPublisher('Deccan Herald'); setPreview(null); }}
                  >
                    Use Text Example
                  </button>
                </div>

                <div className="tl-card-subtle tl-row" style={{ justifyContent: 'space-between', gap: '0.5rem', flexWrap: 'wrap' }}>
                  <div style={{ flex: '1 1 240px', fontSize: '0.78rem' }}>
                    <strong>Example Specific Story Description:</strong> <span className="tl-muted">{EXAMPLE_INPUTS.description}</span>
                  </div>
                  <button
                    type="button"
                    className="tl-btn tl-btn-ghost"
                    style={{ minHeight: '26px', fontSize: '0.73rem' }}
                    onClick={() => { setInputMode('description'); setStoryDescription(EXAMPLE_INPUTS.description); setPreview(null); }}
                  >
                    Use Description Example
                  </button>
                </div>

                <div className="tl-card-subtle tl-row" style={{ justifyContent: 'space-between', gap: '0.5rem', flexWrap: 'wrap', borderColor: 'rgba(245, 158, 11, 0.35)' }}>
                  <div style={{ flex: '1 1 240px', fontSize: '0.78rem' }}>
                    <strong style={{ color: '#fcd34d' }}>Demonstration Data (Illustrative Only):</strong>{' '}
                    <span className="tl-muted">Preview a clearly labelled illustrative provenance trace without mixing demo records into the TruthLens database.</span>
                  </div>
                  <button
                    type="button"
                    className="tl-btn tl-btn-secondary"
                    style={{ minHeight: '28px', fontSize: '0.74rem' }}
                    onClick={() => { setResult(DEMO_TRACE_RESULT); setPreview(null); setError(''); }}
                  >
                    <Sparkles size={12} /> Load Demo Trace
                  </button>
                </div>
              </div>
            </AnimatedExpandPanel>
          </div>
        </AnimatedCard>

        {/* Right Sidebar: Quick Trace from Stored Live News + Saved Information DNA Traces */}
        <div className="tl-stack" style={{ gap: '1rem' }}>
          <AnimatedCard delay={0.07}>
            <h2 className="tl-h3" style={{ marginTop: 0 }}>Saved Information DNA Traces ({savedList.length})</h2>
            {savedList.length === 0 ? (
              <div className="tl-muted" style={{ fontSize: '0.82rem' }}>No saved traces yet. Start a trace to inspect provenance.</div>
            ) : (
              <div className="tl-stack" style={{ gap: '0.45rem', maxHeight: '260px', overflowY: 'auto' }}>
                {savedList.map((s) => (
                  <button
                    key={s.id}
                    type="button"
                    className="tl-card-subtle"
                    style={{ textAlign: 'left', cursor: 'pointer', padding: '0.55rem 0.7rem' }}
                    onClick={() => handleOpenSaved(s.id)}
                  >
                    <div style={{ fontWeight: 600, fontSize: '0.82rem' }}>{s.title}</div>
                    <div className="tl-mono tl-muted" style={{ fontSize: '0.7rem', marginTop: '0.15rem' }}>
                      {s.summary?.origin_status || s.status} · {new Date(s.created_at).toLocaleDateString()}
                    </div>
                  </button>
                ))}
              </div>
            )}
          </AnimatedCard>

          <AnimatedCard delay={0.1}>
            <h2 className="tl-h3" style={{ marginTop: 0 }}>Quick Trace from Stored Live News</h2>
            <p className="tl-muted" style={{ marginTop: 0, fontSize: '0.78rem' }}>
              Select any stored Live News article to trace related reports directly inside the TruthLens database.
            </p>
            <div className="tl-stack" style={{ gap: '0.4rem', maxHeight: '240px', overflowY: 'auto' }}>
              {recentNews.map((n) => (
                <button
                  key={n.id}
                  type="button"
                  className="tl-card-subtle"
                  style={{ textAlign: 'left', cursor: 'pointer', padding: '0.5rem 0.65rem' }}
                  onClick={() => handleQuickTraceLiveNews(n.id)}
                >
                  <div className="tl-row" style={{ justifyContent: 'space-between', gap: '0.3rem', fontSize: '0.7rem' }}>
                    <span className="tl-chip" style={{ fontSize: '0.66rem' }}>{n.publisher}</span>
                    <span className="tl-mono tl-muted">{String(n.language || 'en').toUpperCase()}</span>
                  </div>
                  <div style={{ fontSize: '0.8rem', marginTop: '0.2rem' }}>{n.title}</div>
                </button>
              ))}
            </div>
          </AnimatedCard>
        </div>
      </div>

      {/* Complete 12-Section Information DNA Results Workspace (Part C) */}
      {result && (
        <motion.div
          className="tl-stack"
          style={{ gap: '1rem' }}
          initial={reduced ? false : { opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: reduced ? 0 : 0.25 }}
        >
          {result.is_demonstration_data && (
            <div className="tl-banner tl-banner-warning" role="status">
              <AlertTriangle size={16} style={{ flexShrink: 0 }} />
              <span>
                <strong>DEMONSTRATION DATA ONLY:</strong> This illustrative example is strictly separated from live TruthLens news records and never represents real publisher attribution.
              </span>
            </div>
          )}

          {/* 1. Story Identification & 2–3. Origin Discovery Status */}
          <AnimatedCard>
            <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.75rem' }}>
              <div>
                <div className="tl-mono tl-muted" style={{ fontSize: '0.74rem' }}>
                  {result.id || 'TRACE-STATUS'} · Status: {result.status}
                </div>
                <h2 className="tl-h2" style={{ margin: '0.15rem 0 0' }}>{result.title || 'Information DNA Result'}</h2>
              </div>
              {result.id && !result.is_demonstration_data && (
                <div className="tl-row" style={{ gap: '0.4rem' }}>
                  <button type="button" className="tl-btn tl-btn-secondary" style={{ minHeight: '30px', fontSize: '0.78rem' }} onClick={() => handleExport('markdown')}>
                    <Download size={13} /> Export Markdown
                  </button>
                  <button type="button" className="tl-btn tl-btn-ghost" style={{ minHeight: '30px', fontSize: '0.78rem' }} onClick={() => handleExport('json')}>
                    <Download size={13} /> Export JSON
                  </button>
                </div>
              )}
            </div>

            {originMeta && (
              <div className="tl-card-subtle" style={{ borderLeft: `4px solid ${originMeta.color}`, marginBottom: '0.9rem' }}>
                <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.4rem', marginBottom: '0.3rem' }}>
                  <strong>Story Origin Assessment</strong>
                  <span className="tl-chip" style={{ borderColor: originMeta.color, color: originMeta.color, fontWeight: 700 }}>
                    {originMeta.text}
                  </span>
                </div>
                <p style={{ margin: '0.2rem 0', fontSize: '0.9rem' }}>{result.origin_discovery?.explanation}</p>
                <p className="tl-muted" style={{ margin: 0, fontSize: '0.8rem' }}>{result.origin_discovery?.caveat}</p>
              </div>
            )}

            {/* 5, 6, 11. Source Independence, Syndication & Duplicate Assessment */}
            {result.independence_analysis && (
              <div className="tl-grid-4">
                <div className="tl-card-subtle">
                  <div className="tl-muted" style={{ fontSize: '0.74rem' }}>Articles / Publishers</div>
                  <strong style={{ fontSize: '1.25rem' }}>
                    {result.independence_analysis.articles_retrieved} / {result.independence_analysis.distinct_publishers}
                  </strong>
                </div>
                <div className="tl-card-subtle">
                  <div className="tl-muted" style={{ fontSize: '0.74rem' }}>Identifiable Original Sources</div>
                  <strong style={{ fontSize: '1.25rem', color: '#34d399' }}>
                    {result.independence_analysis.identifiable_original_sources}
                  </strong>
                </div>
                <div className="tl-card-subtle">
                  <div className="tl-muted" style={{ fontSize: '0.74rem' }}>Independent / Syndicated</div>
                  <strong style={{ fontSize: '1.25rem' }}>
                    {result.independence_analysis.independent_primary_references} / {result.independence_analysis.suspected_syndicated_reports}
                  </strong>
                </div>
                <div className="tl-card-subtle">
                  <div className="tl-muted" style={{ fontSize: '0.74rem' }}>Unresolved Relationships</div>
                  <strong style={{ fontSize: '1.25rem', color: '#fbbf24' }}>
                    {result.independence_analysis.unresolved_relationships}
                  </strong>
                </div>
              </div>
            )}

            {result.independence_analysis?.amplification_warning && (
              <div className="tl-banner tl-banner-warning" style={{ marginTop: '0.8rem' }}>
                <ShieldAlert size={16} style={{ flexShrink: 0 }} />
                <span>{result.independence_analysis.amplification_warning}</span>
              </div>
            )}
          </AnimatedCard>

          {/* 9. Interactive 3D & 2D Provenance Graph (Constructed ONLY after genuine results arrive) */}
          {(result.provenance_graph?.nodes || []).length > 0 && (
            <AnimatedCard delay={0.05}>
              <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.7rem' }}>
                <h3 className="tl-h3" style={{ margin: 0 }}>Interactive Provenance Graph</h3>
                <div className="tl-row" style={{ gap: '0.35rem' }}>
                  <button
                    type="button"
                    className={`tl-btn ${graphView === '3d' ? 'tl-btn-primary' : 'tl-btn-ghost'}`}
                    style={{ minHeight: '28px', fontSize: '0.75rem' }}
                    onClick={() => setGraphView('3d')}
                  >
                    3D Provenance Explorer
                  </button>
                  <button
                    type="button"
                    className={`tl-btn ${graphView === '2d' ? 'tl-btn-primary' : 'tl-btn-ghost'}`}
                    style={{ minHeight: '28px', fontSize: '0.75rem' }}
                    onClick={() => setGraphView('2d')}
                  >
                    2D SVG Graph
                  </button>
                </div>
              </div>
              {graphView === '3d' ? (
                <Suspense fallback={<div className="tl-skeleton" style={{ height: '340px', borderRadius: '10px' }} />}>
                  <Provenance3DGraph
                    dnaRecord={{
                      origin_status: result.origin_discovery?.origin_status,
                      nodes: result.provenance_graph?.nodes || [],
                      edges: result.provenance_graph?.edges || [],
                    }}
                    onSelectNode={(n) => setSelectedNode(n.raw || n)}
                  />
                </Suspense>
              ) : (
                render2dSvgGraph(result.provenance_graph)
              )}
              {selectedNode && (
                <div className="tl-card-subtle" style={{ marginTop: '0.65rem' }}>
                  <strong>Inspected Node: {selectedNode.label || selectedNode.publisher}</strong>
                  {selectedNode.title && <div style={{ fontSize: '0.84rem', marginTop: '0.2rem' }}>{selectedNode.title}</div>}
                  <div className="tl-mono tl-muted" style={{ fontSize: '0.75rem', marginTop: '0.2rem' }}>
                    Published: {selectedNode.published_at || 'Unknown'} · Language: {selectedNode.language || 'en'}
                  </div>
                </div>
              )}
            </AnimatedCard>
          )}

          {/* 4, 7, 8, 10. Timeline + Publisher Relationships & Supporting Evidence + Cross-Lingual Propagation */}
          <div className="tl-grid-2" style={{ alignItems: 'start', gap: '1rem' }}>
            <AnimatedCard delay={0.08}>
              <div className="tl-row" style={{ gap: '0.45rem', marginBottom: '0.65rem' }}>
                <Clock size={16} color="#60a5fa" />
                <h3 className="tl-h3" style={{ margin: 0 }}>Publication Timeline ({(result.timeline || []).length})</h3>
              </div>
              {(result.timeline || []).length === 0 ? (
                <div className="tl-card-subtle tl-muted">No timestamped timeline events available.</div>
              ) : (
                <div className="tl-stack" style={{ gap: '0.5rem' }}>
                  {result.timeline.map((tl, idx) => (
                    <div key={tl.id || idx} className="tl-card-subtle">
                      <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.3rem' }}>
                        <span className="tl-chip" style={{ fontSize: '0.7rem' }}>{(tl.event_type || '').replace(/_/g, ' ')}</span>
                        <span className="tl-mono tl-muted" style={{ fontSize: '0.72rem' }}>{tl.timestamp_value || 'Unknown'}</span>
                      </div>
                      <p style={{ margin: '0.3rem 0 0', fontSize: '0.84rem' }}>{tl.summary}</p>
                    </div>
                  ))}
                </div>
              )}
            </AnimatedCard>

            <AnimatedCard delay={0.1}>
              <h3 className="tl-h3" style={{ marginTop: 0 }}>
                Publisher Relationships &amp; Supporting Evidence ({(result.source_dependencies || []).length})
              </h3>
              {(result.source_dependencies || []).length === 0 ? (
                <div className="tl-card-subtle tl-muted">
                  No pairwise publisher relationships established from current records.
                </div>
              ) : (
                <div className="tl-stack" style={{ gap: '0.5rem' }}>
                  {result.source_dependencies.map((d, idx) => (
                    <div key={d.id || idx} className="tl-card-subtle">
                      <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.3rem' }}>
                        <strong style={{ fontSize: '0.84rem' }}>{d.source_publisher} → {d.target_publisher}</strong>
                        <span className="tl-chip" style={{ fontSize: '0.7rem' }}>{(d.relationship_type || '').replace(/_/g, ' ')}</span>
                      </div>
                      <p className="tl-muted" style={{ margin: '0.25rem 0 0', fontSize: '0.8rem' }}>{d.explanation}</p>
                    </div>
                  ))}
                </div>
              )}

              {/* Cross-Lingual Story Relationships */}
              {(result.cross_lingual_propagation || []).length > 0 && (
                <div style={{ marginTop: '0.85rem' }}>
                  <strong style={{ fontSize: '0.86rem' }}>Cross-Lingual Relationships (EN ↔ ಕನ್ನಡ)</strong>
                  <div className="tl-stack" style={{ gap: '0.4rem', marginTop: '0.4rem' }}>
                    {result.cross_lingual_propagation.map((cl, idx) => (
                      <div key={idx} className="tl-card-subtle" style={{ borderLeft: '3px solid #8b5cf6', fontSize: '0.8rem' }}>
                        <strong>{cl.publisher_a} ({cl.language_a}) ↔ {cl.publisher_b} ({cl.language_b})</strong>
                        <div className="tl-muted" style={{ marginTop: '0.15rem' }}>{cl.explanation}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </AnimatedCard>
          </div>

          {/* 12. Uncertainty & Missing Information */}
          <AnimatedCard delay={0.12}>
            <div className="tl-row" style={{ gap: '0.4rem', marginBottom: '0.4rem' }}>
              <HelpCircle size={15} color="#fbbf24" />
              <strong>Uncertainty &amp; Missing Information</strong>
            </div>
            <ul className="tl-muted" style={{ margin: 0, paddingLeft: '1.2rem', fontSize: '0.82rem' }}>
              {(result.limitations || []).map((lim, i) => <li key={i}>{lim}</li>)}
            </ul>
          </AnimatedCard>

          {exportOutput && (
            <AnimatedCard>
              <strong style={{ display: 'block', marginBottom: '0.45rem' }}>Exported Provenance Report ({exportOutput.format})</strong>
              <pre style={{ margin: 0, padding: '0.75rem', background: '#070b16', borderRadius: '8px', overflowX: 'auto', fontSize: '0.76rem' }}>
                {typeof exportOutput.content === 'string' ? exportOutput.content : JSON.stringify(exportOutput.content, null, 2)}
              </pre>
            </AnimatedCard>
          )}
        </motion.div>
      )}
    </div>
  );
}
