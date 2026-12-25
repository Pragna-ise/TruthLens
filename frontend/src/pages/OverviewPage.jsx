import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { motion, useReducedMotion } from 'framer-motion';
import {
  AlertCircle,
  ArrowRight,
  Compass,
  Dna,
  HeartPulse,
  History,
  Layers,
  Newspaper,
  Radio,
  Smile,
  Sparkles,
  Wifi,
  WifiOff,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { fetchDashboardOverview, fetchLiveNewsEmotionOverview } from '../services/api';
import { useLiveNewsStream } from '../hooks/useLiveNewsStream';
import {
  AmbientDataField,
  AnimatedCard,
  Tilt3DCard,
  WalkthroughVideoPlayer,
  getEmotionColor,
} from '../components/motion/MotionPrimitives';

export default function OverviewPage() {
  const [overview, setOverview] = useState(null);
  const [emotionOverview, setEmotionOverview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const reduced = useReducedMotion();
  const { connectionState } = useLiveNewsStream();

  useEffect(() => {
    let active = true;
    Promise.allSettled([fetchDashboardOverview(), fetchLiveNewsEmotionOverview()])
      .then(([ovRes, emoRes]) => {
        if (!active) return;
        if (ovRes.status === 'fulfilled') setOverview(ovRes.value);
        else setError(ovRes.reason?.message || 'Unable to load dashboard overview.');
        if (emoRes.status === 'fulfilled') setEmotionOverview(emoRes.value);
      })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  const counters = overview?.counters || {};
  const charts = overview?.charts || {};

  // Clean 4-card real telemetry (removed Deepfake & Emotion Scans KPI stays permanently removed)
  const KPI_CARDS = [
    { label: 'Live News Indexed', value: counters.total_news_ingested ?? 0, icon: Newspaper, accent: '#3b82f6', to: '/live-news', sub: 'Verified EN & KN RSS publishers' },
    { label: 'DB-Verified Articles', value: counters.completed_db_verifications ?? 0, icon: Compass, accent: '#10b981', to: '/evidence-explorer', sub: 'Strict database-only evidence links' },
    { label: 'Information DNA Traces', value: counters.total_dna_traces ?? 0, icon: Dna, accent: '#8b5cf6', to: '/information-dna', sub: 'Story origin & syndication graphs' },
    { label: 'Community Signals', value: counters.total_community_reports ?? 0, icon: Radio, accent: '#f59e0b', to: '/community-evidence', sub: 'Unverified anonymous leads' },
  ];

  const WORKFLOW_MODULES = [
    {
      title: 'Multimodal Verification',
      to: '/multimodal-verify',
      icon: Layers,
      accent: '#3b82f6',
      tag: 'Text · Image · Video · URL',
      desc: 'One unified verification workspace checking text, screenshots, video clips, and article URLs strictly against stored TruthLens news.',
    },
    {
      title: 'Emotion Intelligence',
      to: '/emotion',
      icon: Smile,
      accent: '#ec4899',
      tag: '22-Class Multi-Label',
      desc: 'Analyze textual emotional cues, vocal prosody, and visible facial landmarks independently — never generates truth verdicts.',
    },
    {
      title: 'Live News Intelligence',
      to: '/live-news',
      icon: Newspaper,
      accent: '#60a5fa',
      tag: 'Stream 1 · Published News',
      desc: 'Continuously polls verified English & Kannada RSS publishers with live SSE updates, DB-only verification, and per-article emotion.',
    },
    {
      title: 'Evidence Explorer',
      to: '/evidence-explorer',
      icon: Compass,
      accent: '#10b981',
      tag: '3D Evidence Network',
      desc: 'Inspect verbatim supporting, contradicting, and contextual excerpts across stored news, separated from community leads and provenance.',
    },
    {
      title: 'Information DNA',
      to: '/information-dna',
      icon: Dna,
      accent: '#8b5cf6',
      tag: '3D Provenance Explorer',
      desc: 'Trace earliest discoverable reports, wire-agency syndication, and independent reporting paths without fabricating missing timestamps.',
    },
    {
      title: 'Community Signals',
      to: '/community-evidence',
      icon: Radio,
      accent: '#f59e0b',
      tag: 'Stream 2 · Anonymous Leads',
      desc: 'Privacy-segregated anonymous event reporting with quarantine-first malware scanning and delayed future news matching.',
    },
    {
      title: 'Investigation History',
      to: '/history',
      icon: History,
      accent: '#06b6d4',
      tag: `${counters.total_investigations ?? 0} Saved Records`,
      desc: 'Reopen saved investigations, review claim-level reasoning, record human reviews, and export shareable evidence reports.',
    },
    {
      title: 'System Health & Source Diversity',
      to: '/system-health',
      icon: HeartPulse,
      accent: '#34d399',
      tag: 'Operations & Diagnostics',
      desc: 'Monitor RSS feed uptime, true parent-organization diversity (HHI), dead-letter recovery, ClamAV quarantine, and benchmark status.',
    },
  ];

  const isLiveConnected = connectionState === 'live';

  return (
    <div className="tl-stack" style={{ gap: '1.5rem' }}>
      {/* Intelligence Command Centre Hero with subtle AmbientDataField & 3D Entrance */}
      <motion.section
        className="tl-hero"
        style={{ position: 'relative', overflow: 'hidden', perspective: '1000px' }}
        initial={reduced ? false : { opacity: 0, y: 12, rotateX: 3 }}
        animate={{ opacity: 1, y: 0, rotateX: 0 }}
        transition={{ duration: reduced ? 0 : 0.32, ease: 'easeOut' }}
      >
        <div className="tl-hero-grid" />
        <AmbientDataField particleCount={28} />
        <div style={{ position: 'relative', zIndex: 1 }}>
          <div className="tl-row" style={{ flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.8rem' }}>
            <span className="tl-chip" style={{ background: 'rgba(59, 130, 246, 0.16)', color: '#93c5fd', borderColor: 'rgba(59, 130, 246, 0.35)' }}>
              <Sparkles size={13} aria-hidden="true" /> TruthLens 2.8 · Intelligence Command Centre
            </span>
            <span
              className="tl-chip"
              aria-live="polite"
              style={{
                background: isLiveConnected ? 'rgba(16, 185, 129, 0.14)' : 'rgba(245, 158, 11, 0.14)',
                color: isLiveConnected ? '#6ee7b7' : '#fcd34d',
                borderColor: isLiveConnected ? 'rgba(16, 185, 129, 0.35)' : 'rgba(245, 158, 11, 0.35)',
              }}
            >
              {isLiveConnected ? <Wifi size={12} aria-hidden="true" /> : <WifiOff size={12} aria-hidden="true" />}
              {isLiveConnected ? 'Live SSE Connected' : connectionState === 'reconnecting' ? 'Reconnecting Stream…' : 'Polling Fallback'}
            </span>
          </div>
          <h1 className="tl-h1" style={{ fontSize: 'clamp(1.9rem, 3.6vw, 2.7rem)', marginBottom: '0.65rem' }}>
            See Beyond the Headlines.
          </h1>
          <p className="tl-lead" style={{ marginBottom: '1.2rem', color: '#cbd5e1', maxWidth: '800px' }}>
            Verify English and Kannada text, images, videos, and URLs strictly against stored published news — while keeping anonymous Community Signals, Information DNA provenance, and 22-class Emotion Intelligence cleanly separated.
          </p>
          <div className="tl-row" style={{ flexWrap: 'wrap', gap: '0.6rem' }}>
            <Link to="/multimodal-verify" className="tl-btn tl-btn-primary">
              <Layers size={16} /> Start Multimodal Verification <ArrowRight size={15} />
            </Link>
            <Link to="/live-news" className="tl-btn tl-btn-secondary">
              <Newspaper size={16} /> Open Live News
            </Link>
            <Link to="/emotion" className="tl-btn tl-btn-ghost">
              <Smile size={16} /> Emotion Intelligence
            </Link>
          </div>
        </div>
      </motion.section>

      {error && (
        <div className="tl-banner tl-banner-error" role="alert">
          <AlertCircle size={18} style={{ flexShrink: 0, marginTop: '2px' }} />
          <span>{error}</span>
        </div>
      )}

      {/* Real-Data Telemetry Cards */}
      <section aria-label="Platform telemetry">
        <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '0.75rem', flexWrap: 'wrap', gap: '0.5rem' }}>
          <h2 className="tl-h2" style={{ margin: 0 }}>Live Intelligence Telemetry</h2>
          {overview?.updated_at && (
            <span className="tl-mono tl-muted" style={{ fontSize: '0.78rem' }}>
              Updated: {new Date(overview.updated_at).toLocaleString()}
            </span>
          )}
        </div>

        <div className="tl-grid-4">
          {KPI_CARDS.map((card, idx) => {
            const Icon = card.icon;
            return (
              <Tilt3DCard key={card.label} delay={idx * 0.05} className="tl-card tl-card-interactive" maxTilt={3.5} style={{ padding: 0 }}>
                <Link to={card.to} style={{ display: 'block', padding: '1rem 1.15rem', textDecoration: 'none', color: 'inherit' }}>
                  <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '0.45rem' }}>
                    <span className="tl-muted" style={{ fontWeight: 600, fontSize: '0.84rem' }}>{card.label}</span>
                    <Icon size={18} color={card.accent} aria-hidden="true" />
                  </div>
                  <div style={{ fontSize: '1.85rem', fontWeight: 800, letterSpacing: '-0.03em' }}>
                    {loading ? '—' : card.value}
                  </div>
                  <div className="tl-muted" style={{ fontSize: '0.74rem', marginTop: '0.2rem' }}>{card.sub}</div>
                </Link>
              </Tilt3DCard>
            );
          })}
        </div>
      </section>

      {/* Dashboard Two-Video Experience: "How TruthLens Works" (Equal 50% / 50% Desktop, Stacked Mobile) */}
      <section aria-label="How TruthLens Works" className="tl-stack" style={{ gap: '0.85rem' }}>
        <div>
          <h2 className="tl-h2" style={{ margin: '0 0 0.25rem', fontSize: '1.4rem' }}>How TruthLens Works</h2>
          <p className="tl-muted" style={{ margin: 0, fontSize: '0.9rem' }}>
            Explore the full evidence-first platform architecture and how Information DNA traces story origin and source propagation.
          </p>
        </div>

        <div className="tl-grid-2" style={{ gap: '1.15rem', alignItems: 'stretch' }}>
          {/* LEFT VIDEO — Platform Overview (50% desktop) */}
          <Tilt3DCard delay={0.06} maxTilt={3} style={{ height: '100%', borderColor: 'rgba(59, 130, 246, 0.32)' }}>
            <WalkthroughVideoPlayer
              src="/media/truthlens-platform-overview.mp4"
              poster="/media/truthlens-platform-overview-poster.png"
              captionsSrc="/media/truthlens-platform-overview-captions.vtt"
              title="How TruthLens Works — Platform Overview"
              badgeLabel="Video 1 · Platform Architecture"
              captionText="16s animated overview covering Live News, Community Signals, Information DNA, Multimodal Verification, Evidence Explorer, Emotion Intelligence, History & System Health."
            />
          </Tilt3DCard>

          {/* RIGHT VIDEO — Understanding Information DNA (50% desktop) */}
          <Tilt3DCard delay={0.12} maxTilt={3} style={{ height: '100%', borderColor: 'rgba(139, 92, 246, 0.35)' }}>
            <WalkthroughVideoPlayer
              src="/media/understanding-information-dna.mp4"
              poster="/media/understanding-information-dna-poster.png"
              captionsSrc="/media/understanding-information-dna-captions.vtt"
              title="Understanding Information DNA — From Story Origin to Source Propagation"
              badgeLabel="Video 2 · Demonstration Data"
              captionText="24s 8-scene visual walkthrough explaining story origin, syndication, cross-lingual links, independence clustering, and why provenance is not proof of truth."
            />
          </Tilt3DCard>
        </div>
      </section>

      {/* Real Database-Backed Live News Emotion Overview + News Category Coverage */}
      <section className="tl-grid-2" style={{ alignItems: 'start', gap: '1.15rem' }}>
        <AnimatedCard delay={0.1}>
          <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.4rem' }}>
            <h3 className="tl-h2" style={{ margin: 0 }}>Live News Emotion Overview</h3>
            <Link to="/live-news" className="tl-btn tl-btn-ghost" style={{ minHeight: '28px', fontSize: '0.78rem' }}>
              Filter by Emotion <ArrowRight size={13} />
            </Link>
          </div>
          <p className="tl-muted" style={{ marginTop: 0, marginBottom: '0.75rem', fontSize: '0.82rem' }}>
            Computed strictly from persisted <code>article_emotion_analyses</code> records across 22 emotion categories (never indicates bias or falsehood).
          </p>
          {emotionOverview ? (
            <div className="tl-stack" style={{ gap: '0.65rem' }}>
              <div className="tl-grid-3" style={{ gap: '0.55rem' }}>
                <div className="tl-card-subtle">
                  <div className="tl-muted" style={{ fontSize: '0.72rem' }}>Analyzed / Awaiting</div>
                  <strong style={{ fontSize: '1.05rem', color: '#34d399' }}>
                    {emotionOverview.analyzed_completed} / {emotionOverview.awaiting_analysis}
                  </strong>
                  <div className="tl-mono tl-muted" style={{ fontSize: '0.7rem' }}>Failed: {emotionOverview.failed_analyses}</div>
                </div>
                <div className="tl-card-subtle">
                  <div className="tl-muted" style={{ fontSize: '0.72rem' }}>EN / KN / Mixed</div>
                  <strong style={{ fontSize: '1.05rem' }}>
                    {emotionOverview.language_coverage?.en ?? 0} / {emotionOverview.language_coverage?.kn ?? 0} / {emotionOverview.language_coverage?.mixed ?? 0}
                  </strong>
                  <div className="tl-mono tl-muted" style={{ fontSize: '0.7rem' }}>Persisted coverage</div>
                </div>
                <div className="tl-card-subtle">
                  <div className="tl-muted" style={{ fontSize: '0.72rem' }}>Text-Only / Media</div>
                  <strong style={{ fontSize: '1.05rem' }}>
                    {emotionOverview.modality_coverage?.text_only_articles ?? 0} / {emotionOverview.modality_coverage?.multimodal_articles ?? 0}
                  </strong>
                  <div className="tl-mono tl-muted" style={{ fontSize: '0.7rem' }}>Real DB modalities</div>
                </div>
              </div>
              <div className="tl-row" style={{ flexWrap: 'wrap', gap: '0.35rem' }}>
                {(emotionOverview.emotion_distribution || []).slice(0, 10).map((row) => (
                  <span
                    key={row.emotion}
                    className="tl-chip"
                    style={{
                      borderColor: getEmotionColor(row.emotion),
                      color: getEmotionColor(row.emotion),
                      fontSize: '0.74rem',
                    }}
                  >
                    {row.emotion}: <strong>{row.multilabel_count}</strong>
                  </span>
                ))}
              </div>
            </div>
          ) : (
            <div className="tl-skeleton" style={{ height: '140px', borderRadius: '10px' }} />
          )}
        </AnimatedCard>

        <AnimatedCard delay={0.14}>
          <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.4rem' }}>
            <h3 className="tl-h2" style={{ margin: 0 }}>Ingested Live News by Category</h3>
            <Link to="/system-health" className="tl-btn tl-btn-ghost" style={{ minHeight: '28px', fontSize: '0.78rem' }}>
              Publisher Diversity &amp; HHI <ArrowRight size={13} />
            </Link>
          </div>
          <p className="tl-muted" style={{ marginTop: 0, marginBottom: '0.8rem', fontSize: '0.82rem' }}>
            Real category distribution of stored English and Kannada RSS articles in the local SQLite database.
          </p>
          {loading ? (
            <div className="tl-skeleton" style={{ height: '205px', borderRadius: '10px' }} />
          ) : (charts.news_by_category || []).length === 0 ? (
            <div className="tl-card-subtle tl-muted">
              No live news items ingested yet. Open <Link to="/live-news">Live News</Link> and click <strong>Poll Sources Now</strong>.
            </div>
          ) : (
            <div style={{ width: '100%', height: 205 }}>
              <ResponsiveContainer>
                <BarChart data={charts.news_by_category} margin={{ top: 8, right: 12, left: -16, bottom: 8 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                  <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                  <YAxis allowDecimals={false} tick={{ fill: '#94a3b8', fontSize: 11 }} />
                  <Tooltip contentStyle={{ background: '#0d1424', border: '1px solid rgba(148,163,184,0.25)', borderRadius: 8 }} />
                  <Bar dataKey="value" fill="#3b82f6" radius={[6, 6, 0, 0]} isAnimationActive={!reduced} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </AnimatedCard>
      </section>

      {/* Retained Workspace Modules Grid */}
      <section aria-label="Core workspace sections">
        <h2 className="tl-h2" style={{ marginBottom: '0.75rem' }}>Unified Investigation Workspace</h2>
        <div className="tl-grid-4">
          {WORKFLOW_MODULES.map((m, idx) => {
            const Icon = m.icon;
            return (
              <Tilt3DCard key={m.title} delay={idx * 0.03} className="tl-card tl-card-interactive" maxTilt={3} style={{ padding: 0, height: '100%' }}>
                <Link to={m.to} className="tl-stack" style={{ padding: '1rem', textDecoration: 'none', color: 'inherit', gap: '0.45rem', height: '100%' }}>
                  <div className="tl-row" style={{ justifyContent: 'space-between' }}>
                    <Icon size={20} color={m.accent} aria-hidden="true" />
                    <span className="tl-chip" style={{ fontSize: '0.68rem' }}>{m.tag}</span>
                  </div>
                  <h3 className="tl-h3" style={{ margin: '0.15rem 0 0', fontSize: '0.98rem' }}>{m.title}</h3>
                  <p className="tl-muted" style={{ margin: 0, fontSize: '0.81rem' }}>{m.desc}</p>
                </Link>
              </Tilt3DCard>
            );
          })}
        </div>
      </section>
    </div>
  );
}
