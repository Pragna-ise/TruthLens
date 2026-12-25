import React, { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { motion, useReducedMotion } from 'framer-motion';
import {
  AlertCircle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Compass,
  Database,
  Dna,
  ExternalLink,
  FileSearch,
  Loader2,
  Newspaper,
  Radio,
  RefreshCw,
  Save,
  ShieldAlert,
  Smile,
  WifiOff,
  X,
} from 'lucide-react';
import {
  AnimatedDrawer,
  AnimatedExpandPanel,
  EMOTION_22_LIST,
  SkeletonCardGrid,
  getEmotionColor,
} from '../components/motion/MotionPrimitives';
import { useLiveNewsStream } from '../hooks/useLiveNewsStream';
import {
  fetchArticleDbVerification,
  fetchLiveNews,
  pollSourcesNow,
  rerunArticleDbVerification,
  saveArticleDbVerification,
  traceDnaFromNews,
  triggerArticleEmotionAnalysis,
} from '../services/api';

const CATEGORIES = ['all', 'Politics', 'Regional', 'Fact-Check', 'Technology', 'Business', 'International'];

function NewsThumbnail({ src, publisher, category }) {
  const [broken, setBroken] = useState(false);
  if (!src || broken) {
    return (
      <div className="tl-news-thumb-fallback" role="img" aria-label={`${publisher} news card`}>
        <Newspaper size={24} color="#60a5fa" />
        <span style={{ fontWeight: 600, color: '#cbd5e1' }}>{publisher}</span>
        <span>{category}</span>
      </div>
    );
  }
  return <img src={src} alt={publisher} loading="lazy" className="tl-news-thumb" onError={() => setBroken(true)} />;
}

function DbVerdictChip({ verdict }) {
  if (!verdict) return <span className="tl-chip">Pending DB Check</span>;
  const v = String(verdict);
  let color = '#94a3b8';
  if (v.includes('SUPPORTED') && !v.includes('MIXED')) color = '#34d399';
  else if (v.includes('CONTRADICTED')) color = '#fb7185';
  else if (v.includes('MIXED') || v.includes('OUTDATED')) color = '#fbbf24';
  else if (v.includes('INSUFFICIENT')) color = '#60a5fa';
  return (
    <span className="tl-chip" style={{ borderColor: color, color }}>
      {v}
    </span>
  );
}

export default function LiveNewsPage() {
  const navigate = useNavigate();
  const reduced = useReducedMotion();
  const [language, setLanguage] = useState('all');
  const [category, setCategory] = useState('all');
  const [emotionFilter, setEmotionFilter] = useState('all');
  const [timeWindow, setTimeWindow] = useState('all');
  const [expandedEmotionIds, setExpandedEmotionIds] = useState({});
  const [retryingEmotionId, setRetryingEmotionId] = useState('');
  const [search, setSearch] = useState('');
  const [sortBy, setSortBy] = useState('published_at');
  const [page, setPage] = useState(1);
  const [data, setData] = useState({ items: [], total: 0, processing_counts: {}, provider_status: {} });
  const [loading, setLoading] = useState(true);
  const [polling, setPolling] = useState(false);
  const [error, setError] = useState('');
  const [liveNotice, setLiveNotice] = useState(null);

  // Article DB-Only Verification Drawer
  const [selectedArticle, setSelectedArticle] = useState(null);
  const [dbVerif, setDbVerif] = useState(null);
  const [verifLoading, setVerifLoading] = useState(false);
  const [tracingDnaId, setTracingDnaId] = useState('');

  const loadNews = useCallback(
    async ({ silent = false } = {}) => {
      if (!silent) setLoading(true);
      setError('');
      try {
        const res = await fetchLiveNews({
          language,
          category,
          emotion: emotionFilter,
          search,
          time_window: timeWindow,
          sort_by: sortBy,
          page,
          page_size: 18,
        });
        // Prevent duplicate cards by ID during live updates
        const seen = new Set();
        const deduped = (res.items || []).filter((it) => {
          if (seen.has(it.id)) return false;
          seen.add(it.id);
          return true;
        });
        setData({ ...res, items: deduped });
      } catch (err) {
        setError(err.message || 'Unable to load live news.');
      } finally {
        if (!silent) setLoading(false);
      }
    },
    [language, category, emotionFilter, timeWindow, search, sortBy, page]
  );

  useEffect(() => {
    loadNews();
  }, [loadNews]);

  // Real-time SSE stream + bounded fallback polling (updates UI automatically WITHOUT browser refresh!)
  const { connectionState, lastUpdateAt, newEventsCount, resetNewCount } = useLiveNewsStream({
    enabled: true,
    onEvent: (ev) => {
      if (
        [
          'article_ingested',
          'article_updated',
          'article_verified',
          'article_emotion_started',
          'article_emotion_completed',
          'article_emotion_failed',
          'source_health_changed',
        ].includes(ev.event_type)
      ) {
        setLiveNotice({
          type: ev.event_type,
          title: ev.payload?.title || ev.payload?.dominant_emotion || ev.payload?.name || ev.payload?.article_id || 'Update received',
          at: ev.created_at || new Date().toISOString(),
        });
        loadNews({ silent: true });
      }
    },
  });

  const toggleEmotionExpand = (articleId) => {
    setExpandedEmotionIds((prev) => ({ ...prev, [articleId]: !prev[articleId] }));
  };

  const handleRetryEmotion = async (articleId, force = false) => {
    setRetryingEmotionId(articleId);
    try {
      await triggerArticleEmotionAnalysis(articleId, force);
      await loadNews({ silent: true });
    } catch (err) {
      setError(err.message || 'Unable to run article emotion analysis.');
    } finally {
      setRetryingEmotionId('');
    }
  };

  const handlePollNow = async () => {
    setPolling(true);
    setError('');
    try {
      await pollSourcesNow(false);
      resetNewCount();
      await loadNews({ silent: true });
    } catch (err) {
      setError(err.message || 'Poll failed.');
    } finally {
      setPolling(false);
    }
  };

  const [savingHist, setSavingHist] = useState(false);
  const [savedHistId, setSavedHistId] = useState('');

  const handleOpenArticleVerification = async (item) => {
    setSelectedArticle(item);
    setDbVerif(null);
    setSavedHistId('');
    setVerifLoading(true);
    try {
      const res = await fetchArticleDbVerification(item.id);
      setDbVerif(res);
    } catch (err) {
      setError(err.message || 'Database verification failed.');
    } finally {
      setVerifLoading(false);
    }
  };

  const handleSaveDbToHistory = async () => {
    if (!selectedArticle) return;
    setSavingHist(true);
    setError('');
    try {
      const res = await saveArticleDbVerification(selectedArticle.id);
      setSavedHistId(res.investigation_id || 'saved');
    } catch (err) {
      setError(err.message || 'Unable to save investigation.');
    } finally {
      setSavingHist(false);
    }
  };

  const handleRerunDbVerify = async () => {
    if (!selectedArticle) return;
    setVerifLoading(true);
    try {
      const res = await rerunArticleDbVerification(selectedArticle.id);
      setDbVerif(res.db_verification || null);
      loadNews({ silent: true });
    } catch (err) {
      setError(err.message || 'Re-verification failed.');
    } finally {
      setVerifLoading(false);
    }
  };

  const handleTraceDna = async (item) => {
    setTracingDnaId(item.id);
    setError('');
    try {
      const dna = await traceDnaFromNews(item.id);
      navigate(`/information-dna?id=${encodeURIComponent(dna.id)}`);
    } catch (err) {
      setError(err.message || 'Information DNA trace failed.');
    } finally {
      setTracingDnaId('');
    }
  };

  const proc = data.processing_counts || {};
  const healthSummary = data.provider_status?.source_health_summary || {};
  const connColor = connectionState === 'live' ? '#34d399' : connectionState === 'reconnecting' ? '#fbbf24' : '#fb7185';
  const connLabel = connectionState === 'live' ? 'Live (SSE Active)' : connectionState === 'reconnecting' ? 'Reconnecting (Fallback Poll)' : 'Offline';

  return (
    <div className="tl-stack" style={{ gap: '1.1rem' }}>
      <header className="tl-card">
        <div className="tl-row" style={{ justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '0.75rem' }}>
          <div>
            <div className="tl-row" style={{ gap: '0.5rem', marginBottom: '0.4rem', flexWrap: 'wrap' }}>
              <span className="tl-chip" style={{ borderColor: connColor, color: connColor }} role="status" aria-live="polite">
                {connectionState === 'offline' ? <WifiOff size={13} /> : <Radio size={13} />}
                {connLabel}
              </span>
              <span className="tl-chip">RSS Article Ingestion Feed · Not a Live TV Broadcast Stream</span>
              {newEventsCount > 0 && (
                <span className="tl-chip" style={{ borderColor: '#60a5fa', color: '#93c5fd' }}>
                  +{newEventsCount} live update(s)
                </span>
              )}
            </div>
            <h1 className="tl-h1" style={{ margin: 0 }}>Live News Intelligence</h1>
            <p className="tl-muted" style={{ marginTop: '0.35rem', maxWidth: '780px' }}>
              Continuously polls managed English &amp; Kannada RSS feeds, runs strict database-only claim comparison
              against other stored articles (zero external search or self-verification), and streams updates automatically
              without requiring manual browser refresh.
            </p>
          </div>
          <button type="button" className="tl-btn tl-btn-primary" onClick={handlePollNow} disabled={polling}>
            <RefreshCw size={15} className={polling ? 'tl-spin' : ''} />
            {polling ? 'Polling Active Feeds...' : 'Poll Sources Now'}
          </button>
        </div>

        {/* Live Telemetry Bar */}
        <div className="tl-grid-4" style={{ marginTop: '0.9rem' }}>
          <div className="tl-card-subtle">
            <div className="tl-muted" style={{ fontSize: '0.76rem' }}>Stored Articles / Completed</div>
            <div style={{ fontSize: '1.2rem', fontWeight: 700 }}>{proc.total_articles ?? data.total} / {proc.completed ?? 0}</div>
          </div>
          <div className="tl-card-subtle">
            <div className="tl-muted" style={{ fontSize: '0.76rem' }}>Processing / Failed</div>
            <div style={{ fontSize: '1.2rem', fontWeight: 700 }}>{(proc.pending ?? 0) + (proc.processing ?? 0)} / {proc.failed ?? 0}</div>
          </div>
          <div className="tl-card-subtle">
            <div className="tl-muted" style={{ fontSize: '0.76rem' }}>Source Health</div>
            <div style={{ fontSize: '0.85rem', marginTop: '0.2rem' }}>
              {Object.keys(healthSummary).length
                ? Object.entries(healthSummary).map(([k, v]) => `${k}: ${v}`).join(' · ')
                : 'Loading sources...'}
            </div>
          </div>
          <div className="tl-card-subtle">
            <div className="tl-muted" style={{ fontSize: '0.76rem' }}>Last Live Update</div>
            <div className="tl-mono" style={{ fontSize: '0.8rem', marginTop: '0.25rem' }}>
              {lastUpdateAt ? new Date(lastUpdateAt).toLocaleTimeString() : 'Waiting for next event'}
            </div>
          </div>
        </div>

        {liveNotice && (
          <div className="tl-banner tl-banner-info" style={{ marginTop: '0.75rem' }}>
            <CheckCircle2 size={15} />
            <span>
              <strong>Live update ({liveNotice.type.replace(/_/g, ' ')}):</strong> {liveNotice.title} at{' '}
              <span className="tl-mono">{new Date(liveNotice.at).toLocaleTimeString()}</span>
            </span>
          </div>
        )}
      </header>

      {/* Filters */}
      <section className="tl-card">
        <form
          onSubmit={(e) => { e.preventDefault(); setPage(1); loadNews(); }}
          className="tl-row"
          style={{ gap: '0.65rem', flexWrap: 'wrap' }}
        >
          <input
            aria-label="Search live news"
            className="tl-input"
            style={{ flex: '1 1 220px' }}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search headlines, entities, or publishers..."
          />
          <select aria-label="Filter by language" className="tl-select" style={{ width: '140px' }} value={language} onChange={(e) => { setLanguage(e.target.value); setPage(1); }}>
            <option value="all">All (EN &amp; KN)</option>
            <option value="en">English</option>
            <option value="kn">ಕನ್ನಡ (Kannada)</option>
          </select>
          <select aria-label="Filter by category" className="tl-select" style={{ width: '150px' }} value={category} onChange={(e) => { setCategory(e.target.value); setPage(1); }}>
            {CATEGORIES.map((c) => <option key={c} value={c}>{c === 'all' ? 'All Categories' : c}</option>)}
          </select>
          <select aria-label="Filter by emotion" className="tl-select" style={{ width: '165px' }} value={emotionFilter} onChange={(e) => { setEmotionFilter(e.target.value); setPage(1); }}>
            <option value="all">All Emotions (22)</option>
            {EMOTION_22_LIST.map((em) => <option key={em} value={em}>{em}</option>)}
          </select>
          <select aria-label="Filter by time window" className="tl-select" style={{ width: '130px' }} value={timeWindow} onChange={(e) => { setTimeWindow(e.target.value); setPage(1); }}>
            <option value="all">Any Time</option>
            <option value="1h">Last 1 Hour</option>
            <option value="24h">Last 24 Hours</option>
            <option value="7d">Last 7 Days</option>
          </select>
          <select aria-label="Sort order" className="tl-select" style={{ width: '155px' }} value={sortBy} onChange={(e) => setSortBy(e.target.value)}>
            <option value="published_at">Newest Published</option>
            <option value="retrieved_at">Recently Ingested</option>
          </select>
          <button type="submit" className="tl-btn tl-btn-secondary">Apply</button>
        </form>
      </section>

      {error && (
        <div className="tl-banner tl-banner-error" role="alert">
          <AlertCircle size={16} /> <span>{error}</span>
        </div>
      )}

      {/* Articles Grid */}
      {loading ? (
        <SkeletonCardGrid count={6} height="135px" columnsClass="tl-grid-3" />
      ) : data.items.length === 0 ? (
        <div className="tl-card" style={{ textAlign: 'center', padding: '2rem' }}>
          <p className="tl-muted" style={{ margin: 0 }}>No articles matched your current filters. Click &quot;Poll Sources Now&quot; or adjust filters.</p>
        </div>
      ) : (
        <div className="tl-grid-3" style={{ gap: '0.9rem' }}>
          {data.items.map((item, idx) => {
            const vsum = item.db_verification_summary;
            return (
              <motion.article
                key={item.id}
                className="tl-card tl-stack"
                style={{ gap: '0.65rem', justifyContent: 'space-between' }}
                initial={reduced ? false : { opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: reduced ? 0 : 0.2, delay: reduced ? 0 : Math.min(idx * 0.025, 0.25) }}
              >
                <div className="tl-stack" style={{ gap: '0.5rem' }}>
                  <NewsThumbnail src={item.thumbnail_url} publisher={item.publisher} category={item.category} />
                  <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.3rem' }}>
                    <span className="tl-chip">{item.publisher}</span>
                    <span className="tl-chip">{String(item.language || 'en').toUpperCase()}</span>
                    <span className="tl-chip">{item.freshness_status === 'recent_retrieved' ? 'Recent' : 'Cached Historical'}</span>
                  </div>
                  <h3 className="tl-h3" style={{ margin: 0, fontSize: '0.98rem', lineHeight: 1.35 }}>{item.title}</h3>
                  <p className="tl-muted" style={{ margin: 0, fontSize: '0.84rem' }}>{item.summary?.slice(0, 180)}</p>
                  <div className="tl-mono tl-muted" style={{ fontSize: '0.73rem' }}>
                    Pub: {item.published_at ? new Date(item.published_at).toLocaleString() : 'Unknown'} · Proc: {item.processing_status}
                  </div>
                  <div className="tl-row" style={{ flexWrap: 'wrap', gap: '0.35rem' }}>
                    {item.processing_status === 'completed' ? (
                      <DbVerdictChip verdict={vsum?.overall_verdict || item.db_verification_verdict} />
                    ) : (
                      <span className="tl-chip" style={{ borderColor: '#fbbf24', color: '#fbbf24' }}>
                        {item.processing_status === 'failed' ? 'PROCESSING FAILED' : 'PROCESSING / PENDING'}
                      </span>
                    )}
                    {item.processing_status === 'completed' && vsum && (
                      <span className="tl-muted" style={{ fontSize: '0.75rem' }}>
                        +{vsum.supporting_count} / -{vsum.contradicting_count} DB reports
                      </span>
                    )}
                  </div>

                  {/* Per-Article Emotion Intelligence Compact Section + Expandable Detail */}
                  {(() => {
                    const ae = item.article_emotion || { analysis_status: 'pending' };
                    const statusVal = ae.analysis_status || 'pending';
                    const isExpanded = Boolean(expandedEmotionIds[item.id]);
                    const domColor = getEmotionColor(ae.dominant_emotion);
                    const detail = ae.textual_detail || {};
                    const hbc = ae.headline_body_comparison || detail.headline_body_comparison;
                    const activeScores = Object.entries(detail.distribution || {})
                      .filter(([, val]) => val > 0)
                      .sort((a, b) => b[1] - a[1])
                      .slice(0, 6);

                    return (
                      <div
                        className="tl-card-subtle tl-stack"
                        style={{
                          gap: '0.4rem',
                          padding: '0.6rem 0.7rem',
                          borderLeft: `3px solid ${statusVal === 'completed' ? domColor : '#475569'}`,
                        }}
                      >
                        <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.3rem' }}>
                          <div className="tl-row" style={{ gap: '0.35rem' }}>
                            <Smile size={13} color={statusVal === 'completed' ? domColor : '#94a3b8'} aria-hidden="true" />
                            <strong style={{ fontSize: '0.76rem' }}>Emotion Intelligence</strong>
                          </div>
                          <span className="tl-chip" style={{ fontSize: '0.67rem' }}>
                            {statusVal === 'processing' && <Loader2 size={10} className="tl-spin" />}
                            {statusVal.replace(/_/g, ' ')}
                          </span>
                        </div>

                        {statusVal === 'completed' ? (
                          <>
                            <div className="tl-row" style={{ flexWrap: 'wrap', gap: '0.3rem', fontSize: '0.73rem' }}>
                              <span className="tl-chip" style={{ borderColor: domColor, color: domColor, fontSize: '0.71rem' }}>
                                Tone: <strong>{ae.dominant_emotion}</strong>
                              </span>
                              {(ae.secondary_emotions || []).slice(0, 2).map((sec) => (
                                <span key={sec} className="tl-chip" style={{ borderColor: getEmotionColor(sec), color: getEmotionColor(sec), fontSize: '0.68rem' }}>
                                  +{sec}
                                </span>
                              ))}
                              {ae.intensity_band && (
                                <span className="tl-chip" style={{ fontSize: '0.68rem' }}>Intensity: {ae.intensity_band}</span>
                              )}
                            </div>
                            <div className="tl-muted" style={{ fontSize: '0.72rem' }}>
                              Headline: <strong>{ae.headline_tone || '—'}</strong> · Body: <strong>{ae.body_tone || '—'}</strong>
                              {hbc?.tone_differs ? ' (Differs)' : ''} · Model: <span className="tl-mono">{ae.model_name}</span>
                            </div>
                          </>
                        ) : statusVal === 'failed' ? (
                          <div className="tl-muted" style={{ fontSize: '0.73rem', color: '#fca5a5' }}>
                            Analysis failed: {ae.error_message || 'Model error'}.
                          </div>
                        ) : statusVal === 'insufficient_text' || statusVal === 'unsupported_language' ? (
                          <div className="tl-muted" style={{ fontSize: '0.73rem' }}>
                            {ae.error_message || `Status: ${statusVal.replace(/_/g, ' ')} (no Neutral fallback fabricated).`}
                          </div>
                        ) : (
                          <div className="tl-muted" style={{ fontSize: '0.73rem' }}>
                            Awaiting background emotion analysis (never defaults to Neutral).
                          </div>
                        )}

                        <div className="tl-row" style={{ justifyContent: 'space-between', gap: '0.35rem', flexWrap: 'wrap' }}>
                          <button
                            type="button"
                            className="tl-btn tl-btn-ghost"
                            style={{ minHeight: '26px', padding: '0.15rem 0.45rem', fontSize: '0.73rem' }}
                            onClick={() => toggleEmotionExpand(item.id)}
                            aria-expanded={isExpanded}
                          >
                            {isExpanded ? <><ChevronUp size={12} /> Hide Emotion Analysis</> : <><ChevronDown size={12} /> View Emotion Analysis</>}
                          </button>
                          {(statusVal === 'pending' || statusVal === 'failed') && (
                            <button
                              type="button"
                              className="tl-btn tl-btn-ghost"
                              style={{ minHeight: '26px', padding: '0.15rem 0.45rem', fontSize: '0.72rem' }}
                              disabled={retryingEmotionId === item.id}
                              onClick={() => handleRetryEmotion(item.id, true)}
                            >
                              <RefreshCw size={11} className={retryingEmotionId === item.id ? 'tl-spin' : ''} /> Analyze Now
                            </button>
                          )}
                        </div>

                        <AnimatedExpandPanel open={isExpanded}>
                          <div className="tl-stack" style={{ gap: '0.45rem', paddingTop: '0.45rem', borderTop: '1px solid var(--border-subtle)', fontSize: '0.75rem' }}>
                            {/* 4 Separate Dimensions */}
                            {statusVal === 'completed' && (
                              <div className="tl-row" style={{ flexWrap: 'wrap', gap: '0.3rem' }}>
                                <span className="tl-chip" style={{ fontSize: '0.68rem' }}>Sentiment: {ae.sentiment || 'neutral'}</span>
                                <span className="tl-chip" style={{ fontSize: '0.68rem' }}>Intensity: {ae.intensity_band || 'Low'}</span>
                                <span className="tl-chip" style={{ fontSize: '0.68rem' }}>Subjectivity: {(ae.subjectivity_label || 'factual_oriented').replace(/_/g, ' ')}</span>
                              </div>
                            )}

                            {/* Active 22-Class Score Bars */}
                            {activeScores.length > 0 && (
                              <div className="tl-stack" style={{ gap: '0.25rem' }}>
                                {activeScores.map(([emName, val]) => (
                                  <div key={emName} className="tl-row" style={{ gap: '0.4rem' }}>
                                    <span style={{ width: '82px', color: getEmotionColor(emName), fontWeight: 600 }}>{emName}</span>
                                    <div style={{ flex: 1, height: '7px', background: 'rgba(148,163,184,0.14)', borderRadius: '4px', overflow: 'hidden' }}>
                                      <div style={{ width: `${Math.min(100, Math.round(val * 100))}%`, height: '100%', background: getEmotionColor(emName) }} />
                                    </div>
                                    <span className="tl-mono tl-muted" style={{ width: '34px', textAlign: 'right' }}>{Math.round(val * 100)}%</span>
                                  </div>
                                ))}
                              </div>
                            )}

                            {/* Headline vs Body Comparison */}
                            {hbc && (
                              <div style={{ padding: '0.4rem 0.5rem', background: 'rgba(7,11,22,0.65)', borderRadius: '6px' }}>
                                <strong>Headline vs. Body:</strong> {hbc.summary}
                                {(hbc.intensified_wording_cues || []).length > 0 && (
                                  <div className="tl-muted" style={{ marginTop: '0.2rem' }}>
                                    Intensified wording cues: {hbc.intensified_wording_cues.join(', ')}
                                  </div>
                                )}
                                <div className="tl-muted" style={{ fontSize: '0.69rem', marginTop: '0.15rem' }}>{hbc.disclaimer}</div>
                              </div>
                            )}

                            {/* Supporting Excerpts / Sentence Sequence */}
                            {(detail.supporting_excerpts || []).length > 0 && (
                              <div>
                                <strong>Supporting Excerpts (Article Order):</strong>
                                {(detail.supporting_excerpts || []).slice(0, 2).map((ex, ei) => (
                                  <div key={ei} className="tl-muted" style={{ marginTop: '0.2rem' }}>
                                    S{ex.sentence_index}: “{ex.excerpt}” [{(ex.emotions || []).join(', ')}]
                                  </div>
                                ))}
                              </div>
                            )}

                            {/* Strictly Separate Vocal & Facial Modality States */}
                            <div className="tl-row" style={{ flexWrap: 'wrap', gap: '0.35rem', fontSize: '0.7rem' }}>
                              <span className="tl-chip">Vocal Emotion: {ae.has_vocal_analysis ? 'Completed' : 'Unavailable (no audio)'}</span>
                              <span className="tl-chip">Facial Cues: {ae.has_facial_analysis ? 'Completed' : 'Unavailable (no video)'}</span>
                            </div>

                            <div className="tl-mono tl-muted" style={{ fontSize: '0.68rem' }}>
                              Model: {ae.model_name} ({ae.model_version}) · Analyzed: {ae.analyzed_at ? new Date(ae.analyzed_at).toLocaleString() : 'Pending'}
                            </div>
                          </div>
                        </AnimatedExpandPanel>
                      </div>
                    );
                  })()}
                </div>

                <div className="tl-row" style={{ gap: '0.4rem', flexWrap: 'wrap', paddingTop: '0.5rem', borderTop: '1px solid var(--border-subtle)' }}>
                  <button type="button" className="tl-btn tl-btn-secondary" style={{ fontSize: '0.78rem' }} onClick={() => handleOpenArticleVerification(item)}>
                    <Database size={13} /> DB Verification
                  </button>
                  <Link to={`/evidence-explorer?article_id=${encodeURIComponent(item.id)}`} className="tl-btn tl-btn-ghost" style={{ fontSize: '0.78rem' }}>
                    <Compass size={13} /> Evidence
                  </Link>
                  <button type="button" className="tl-btn tl-btn-ghost" style={{ fontSize: '0.78rem' }} onClick={() => handleTraceDna(item)} disabled={tracingDnaId === item.id}>
                    <Dna size={13} /> {tracingDnaId === item.id ? 'Tracing...' : 'Info DNA'}
                  </button>
                  <a href={item.source_url} target="_blank" rel="noopener noreferrer" className="tl-btn tl-btn-ghost" style={{ fontSize: '0.78rem' }}>
                    <ExternalLink size={13} /> Source
                  </a>
                </div>
              </motion.article>
            );
          })}
        </div>
      )}

      {/* Pagination */}
      {data.total > 18 && (
        <div className="tl-row" style={{ justifyContent: 'center', gap: '0.6rem' }}>
          <button type="button" className="tl-btn tl-btn-secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</button>
          <span className="tl-muted">Page {page} of {Math.ceil(data.total / 18)}</span>
          <button type="button" className="tl-btn tl-btn-secondary" disabled={page * 18 >= data.total} onClick={() => setPage((p) => p + 1)}>Next</button>
        </div>
      )}

      {/* Article Verification Drawer (Strict Database-Only Verification View) */}
      <AnimatedDrawer open={Boolean(selectedArticle)} ariaLabel="Strict Database-Only Article Verification">
        {selectedArticle && (
          <>
          <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '0.75rem' }}>
            <div className="tl-row" style={{ gap: '0.5rem' }}>
              <FileSearch size={18} color="var(--accent-blue)" />
              <h2 className="tl-h2" style={{ margin: 0 }}>Strict Database-Only Verification</h2>
            </div>
            <div className="tl-row" style={{ gap: '0.45rem' }}>
              <button type="button" className="tl-btn tl-btn-primary" onClick={handleSaveDbToHistory} disabled={savingHist || verifLoading}>
                <Save size={13} /> {savingHist ? 'Saving...' : savedHistId ? 'Saved to History' : 'Save Investigation'}
              </button>
              <button type="button" className="tl-btn tl-btn-secondary" onClick={handleRerunDbVerify} disabled={verifLoading}>
                <RefreshCw size={13} className={verifLoading ? 'tl-spin' : ''} /> Re-Check Against DB
              </button>
              <button type="button" className="tl-btn tl-btn-ghost" onClick={() => setSelectedArticle(null)} aria-label="Close drawer">
                <X size={16} />
              </button>
            </div>
          </div>

          {savedHistId && (
            <div className="tl-banner tl-banner-info" style={{ marginBottom: '0.65rem' }}>
              <CheckCircle2 size={15} />
              <span>
                Saved to Investigation History (<span className="tl-mono">{savedHistId}</span>).{' '}
                <button type="button" className="tl-btn tl-btn-ghost" style={{ padding: '0 0.35rem', minHeight: 'auto' }} onClick={() => navigate('/history')}>
                  Open History
                </button>
              </span>
            </div>
          )}

          <h3 className="tl-h3" style={{ margin: '0 0 0.3rem' }}>{selectedArticle.title}</h3>
          <p className="tl-muted" style={{ marginTop: 0, fontSize: '0.86rem' }}>{selectedArticle.summary}</p>

          {verifLoading ? (
            <div style={{ padding: '1rem' }}><Loader2 size={18} className="tl-spin" /> Comparing against eligible stored database articles...</div>
          ) : dbVerif && (
            <div className="tl-stack" style={{ gap: '0.8rem' }}>
              <div className="tl-card-subtle">
                <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', marginBottom: '0.35rem' }}>
                  <DbVerdictChip verdict={dbVerif.overall_verdict} />
                  <span className="tl-mono tl-muted" style={{ fontSize: '0.76rem' }}>
                    Scanned {dbVerif.eligible_database_articles_scanned} DB articles · Matched {dbVerif.compared_database_articles_count} · Independent Paths: {dbVerif.independent_reporting_paths_count ?? dbVerif.independent_corroborating_or_refuting_sources ?? 0}
                  </span>
                </div>
                <p style={{ margin: '0.3rem 0' }}>{dbVerif.explanation}</p>
                {dbVerif.discrepancy_summary && Object.keys(dbVerif.discrepancy_summary).length > 0 && (
                  <div className="tl-row" style={{ gap: '0.35rem', flexWrap: 'wrap', marginTop: '0.35rem' }}>
                    {Object.entries(dbVerif.discrepancy_summary).map(([k, v]) => (
                      <span key={k} className="tl-chip" style={{ fontSize: '0.72rem' }}>
                        {k.replace(/_/g, ' ')}: {v}
                      </span>
                    ))}
                  </div>
                )}
                <div className="tl-banner tl-banner-warning" style={{ marginTop: '0.5rem' }}>
                  <ShieldAlert size={15} />
                  <span>{dbVerif.database_coverage_disclaimer}</span>
                </div>
              </div>

              <div className="tl-grid-2">
                <div className="tl-card-subtle">
                  <strong>Supporting Database Reports ({dbVerif.supporting_database_reports?.length || 0})</strong>
                  {(dbVerif.supporting_database_reports || []).length === 0 ? (
                    <p className="tl-muted" style={{ fontSize: '0.84rem' }}>None found in current database.</p>
                  ) : (
                    dbVerif.supporting_database_reports.map((r) => (
                      <div key={r.article_id} style={{ marginTop: '0.5rem', fontSize: '0.82rem', paddingBottom: '0.45rem', borderBottom: '1px solid var(--border-subtle)' }}>
                        <div>
                          <strong>{r.publisher}</strong> ·{' '}
                          <span className="tl-chip" style={{ fontSize: '0.7rem' }}>
                            {r.is_independent_source ? 'Independent Path' : `Dependent: ${r.dna_dependency_type}`}
                          </span>
                        </div>
                        <div style={{ marginTop: '0.2rem' }}>{r.title}</div>
                        {r.relevant_excerpt && (
                          <blockquote className="tl-muted" style={{ margin: '0.25rem 0', paddingLeft: '0.55rem', borderLeft: '2px solid var(--accent-blue)', fontSize: '0.78rem' }}>
                            &ldquo;{r.relevant_excerpt}&rdquo;
                          </blockquote>
                        )}
                        <div className="tl-muted" style={{ fontSize: '0.76rem' }}>
                          {r.rationale}{' '}
                          {r.source_url && (
                            <a href={r.source_url} target="_blank" rel="noopener noreferrer">Open Source</a>
                          )}
                        </div>
                      </div>
                    ))
                  )}
                </div>
                <div className="tl-card-subtle">
                  <strong>Contradicting Database Reports ({dbVerif.contradicting_database_reports?.length || 0})</strong>
                  {(dbVerif.contradicting_database_reports || []).length === 0 ? (
                    <p className="tl-muted" style={{ fontSize: '0.84rem' }}>None found in current database.</p>
                  ) : (
                    dbVerif.contradicting_database_reports.map((r) => (
                      <div key={r.article_id} style={{ marginTop: '0.5rem', fontSize: '0.82rem', paddingBottom: '0.45rem', borderBottom: '1px solid var(--border-subtle)' }}>
                        <div>
                          <strong>{r.publisher}</strong> ·{' '}
                          <span className="tl-chip" style={{ fontSize: '0.7rem' }}>
                            {(r.discrepancy_classification || 'contradicts').replace(/_/g, ' ')}
                          </span>
                        </div>
                        <div style={{ marginTop: '0.2rem' }}>{r.title}</div>
                        {r.relevant_excerpt && (
                          <blockquote className="tl-muted" style={{ margin: '0.25rem 0', paddingLeft: '0.55rem', borderLeft: '2px solid #fb7185', fontSize: '0.78rem' }}>
                            &ldquo;{r.relevant_excerpt}&rdquo;
                          </blockquote>
                        )}
                        <div className="tl-muted" style={{ fontSize: '0.76rem' }}>
                          {r.rationale}{' '}
                          {r.source_url && (
                            <a href={r.source_url} target="_blank" rel="noopener noreferrer">Open Source</a>
                          )}
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </div>
          )}
          </>
        )}
      </AnimatedDrawer>
    </div>
  );
}
