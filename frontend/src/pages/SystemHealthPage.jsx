import React, { useEffect, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  Database,
  HeartPulse,
  Play,
  Plus,
  Power,
  Radio,
  RefreshCw,
  Rss,
  Server,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react';
import {
  addNewsSource,
  fetchSourceDiversity,
  fetchSources,
  fetchSystemOperations,
  fetchSystemStatus,
  pollSourcesNow,
  retryDeadLetterArticles,
  testNewsSource,
  updateNewsSource,
} from '../services/api';
import { SkeletonCardGrid } from '../components/motion/MotionPrimitives';

const HEALTH_COLORS = {
  HEALTHY: '#34d399',
  DEGRADED: '#fbbf24',
  RATE_LIMITED: '#fb923c',
  BLOCKED: '#fb7185',
  NOT_FOUND: '#f43f5e',
  UNREACHABLE: '#94a3b8',
  DISABLED: '#64748b',
};

export default function SystemHealthPage() {
  const [status, setStatus] = useState(null);
  const [ops, setOps] = useState(null);
  const [diversity, setDiversity] = useState(null);
  const [sourcesData, setSourcesData] = useState({ sources: [], health_summary: {}, total: 0 });
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState('');
  const [pollingAll, setPollingAll] = useState(false);
  const [retryingDlq, setRetryingDlq] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  // Add verified RSS source form (integrated cleanly inside System Health)
  const [name, setName] = useState('');
  const [url, setUrl] = useState('');
  const [language, setLanguage] = useState('en');
  const [category, setCategory] = useState('Politics');
  const [pollInterval, setPollInterval] = useState(300);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [sysRes, opsRes, divRes, srcRes] = await Promise.all([
        fetchSystemStatus(),
        fetchSystemOperations().catch(() => null),
        fetchSourceDiversity(500).catch(() => null),
        fetchSources(true).catch(() => ({ sources: [], health_summary: {}, total: 0 })),
      ]);
      setStatus(sysRes);
      if (opsRes) setOps(opsRes);
      if (divRes) setDiversity(divRes);
      if (srcRes) setSourcesData(srcRes);
    } catch (err) {
      setError(err.message || 'Unable to load system health telemetry.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handlePollAll = async () => {
    setPollingAll(true);
    setError('');
    setNotice('');
    try {
      const res = await pollSourcesNow(false);
      setNotice(`Ingestion cycle #${res.cycle || 1} finished: ${res.refresh?.providers_succeeded || 0}/${res.refresh?.providers_attempted || 0} feeds responded.`);
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setPollingAll(false);
    }
  };

  const handleRetryDeadLetter = async () => {
    setRetryingDlq(true);
    setError('');
    setNotice('');
    try {
      const res = await retryDeadLetterArticles();
      setNotice(`Reset ${res.reset_failed_articles} failed article(s); recovered ${res.recovery_result?.recovered_completed || 0} completed.`);
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setRetryingDlq(false);
    }
  };

  const handleToggle = async (src) => {
    setBusyId(src.id);
    setError('');
    setNotice('');
    try {
      await updateNewsSource(src.id, { is_active: !src.is_active });
      setNotice(`Updated '${src.name}' active state.`);
      await load();
    } catch (err) {
      setError(err.message || 'Sign in on Settings to modify managed feeds.');
    } finally {
      setBusyId('');
    }
  };

  const handleIntervalChange = async (src, newSec) => {
    setBusyId(src.id);
    setError('');
    try {
      await updateNewsSource(src.id, { poll_interval_seconds: Number(newSec) });
      setNotice(`Updated polling interval for '${src.name}' to ${newSec}s.`);
      await load();
    } catch (err) {
      setError(err.message || 'Sign in required to change polling intervals.');
    } finally {
      setBusyId('');
    }
  };

  const handleTest = async (src) => {
    setBusyId(src.id);
    setError('');
    try {
      const res = await testNewsSource(src.id);
      setNotice(`Tested '${src.name}': ${res.health_state} (HTTP ${res.http_status || 'N/A'}, new=${res.items_new}, updated=${res.items_updated}).`);
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId('');
    }
  };

  const handleAddSource = async (e) => {
    e.preventDefault();
    setError('');
    setNotice('');
    try {
      await addNewsSource({
        name: name.trim(),
        url: url.trim(),
        language,
        category,
        poll_interval_seconds: Number(pollInterval),
      });
      setName('');
      setUrl('');
      setNotice('Verified RSS source added cleanly.');
      await load();
    } catch (err) {
      setError(err.message || 'Authentication and valid public HTTPS feed URL required.');
    }
  };

  const sched = status?.background_scheduler || {};
  const queue = status?.processing_queue || {};
  const live = status?.live_notifications || {};
  const db = status?.database || {};
  const gap = ops?.gap_closure_readiness || {};

  return (
    <div className="tl-stack" style={{ gap: '1.15rem' }}>
      <header className="tl-card">
        <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.75rem' }}>
          <div>
            <div className="tl-row" style={{ gap: '0.5rem', marginBottom: '0.35rem' }}>
              <HeartPulse size={19} color="var(--status-green)" />
              <span className="tl-chip">Operations, Source Diversity &amp; Diagnostics</span>
            </div>
            <h1 className="tl-h1" style={{ margin: 0 }}>System Health</h1>
            <p className="tl-muted" style={{ marginTop: '0.35rem' }}>
              Unified operational console covering database status, ingestion scheduler, dead-letter recovery, SSE stream, Publisher &amp; Source Diversity, managed RSS feed health, ClamAV quarantine status, and honest model/benchmark readiness.
            </p>
          </div>
          <div className="tl-row" style={{ gap: '0.5rem', flexWrap: 'wrap' }}>
            <button type="button" className="tl-btn tl-btn-primary" onClick={handlePollAll} disabled={pollingAll}>
              <RefreshCw size={14} className={pollingAll ? 'tl-spin' : ''} />
              {pollingAll ? 'Polling...' : 'Run Ingestion Cycle'}
            </button>
            <button type="button" className="tl-btn tl-btn-secondary" onClick={load} disabled={loading}>
              <RefreshCw size={14} className={loading ? 'tl-spin' : ''} /> Refresh
            </button>
          </div>
        </div>
      </header>

      {notice && <div className="tl-banner tl-banner-info"><CheckCircle2 size={16} /> <span>{notice}</span></div>}
      {error && <div className="tl-banner tl-banner-error" role="alert"><AlertTriangle size={16} /> <span>{error}</span></div>}

      {loading && !status ? (
        <SkeletonCardGrid count={4} height="80px" columnsClass="tl-grid-4" />
      ) : status && (
        <>
          {/* Core Operational Telemetry */}
          <div className="tl-grid-4">
            <div className="tl-card-subtle">
              <div className="tl-row" style={{ gap: '0.4rem' }}><Database size={15} /> <span className="tl-muted" style={{ fontSize: '0.78rem' }}>Database</span></div>
              <div style={{ fontSize: '1.15rem', fontWeight: 700, marginTop: '0.25rem' }}>{db.status} ({db.engine})</div>
              <div className="tl-muted" style={{ fontSize: '0.75rem' }}>{db.tables_count} tables · {db.investigations_stored} investigations</div>
            </div>
            <div className="tl-card-subtle">
              <div className="tl-row" style={{ gap: '0.4rem' }}><Server size={15} /> <span className="tl-muted" style={{ fontSize: '0.78rem' }}>Ingestion Scheduler</span></div>
              <div style={{ fontSize: '1.15rem', fontWeight: 700, marginTop: '0.25rem' }}>{sched.running ? 'Running' : 'Idle/Manual'}</div>
              <div className="tl-muted" style={{ fontSize: '0.75rem' }}>Cycles: {sched.cycles_completed || 0} · Mode: {status.worker_queue?.mode || 'local'}</div>
            </div>
            <div className="tl-card-subtle">
              <div className="tl-row" style={{ gap: '0.4rem' }}><Activity size={15} /> <span className="tl-muted" style={{ fontSize: '0.78rem' }}>Verification Queue / DLQ</span></div>
              <div style={{ fontSize: '1.15rem', fontWeight: 700, marginTop: '0.25rem' }}>{queue.completed || 0} done / {queue.failed || 0} failed</div>
              <div className="tl-muted" style={{ fontSize: '0.75rem' }}>Pending: {queue.pending || 0} · Dead-letter: {ops?.dead_letter_queue?.count || 0}</div>
            </div>
            <div className="tl-card-subtle">
              <div className="tl-row" style={{ gap: '0.4rem' }}><Radio size={15} /> <span className="tl-muted" style={{ fontSize: '0.78rem' }}>Live SSE Stream</span></div>
              <div style={{ fontSize: '1.15rem', fontWeight: 700, marginTop: '0.25rem' }}>{live.active_sse_subscribers ?? 0} active client(s)</div>
              <div className="tl-muted" style={{ fontSize: '0.75rem' }}>Latest Seq: #{live.latest_event_seq ?? 0}</div>
            </div>
          </div>

          {/* Honest Model, Security & Benchmark Readiness */}
          <section className="tl-card tl-stack" style={{ gap: '0.75rem' }} aria-label="Models, security and benchmark readiness">
            <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem' }}>
              <div className="tl-row" style={{ gap: '0.45rem' }}>
                <ShieldCheck size={17} color="var(--accent-primary)" />
                <h2 className="tl-h2" style={{ margin: 0 }}>Optional Models, Malware Scanner &amp; Benchmark Readiness</h2>
              </div>
              <button type="button" className="tl-btn tl-btn-secondary" style={{ fontSize: '0.78rem' }} onClick={handleRetryDeadLetter} disabled={retryingDlq}>
                {retryingDlq ? 'Retrying...' : 'Retry Failed / Dead-Letter Queue'}
              </button>
            </div>
            <div className="tl-grid-4">
              <div className="tl-card-subtle" style={{ fontSize: '0.8rem' }}>
                <strong>500-Claim Bilingual Benchmark</strong>
                <div style={{ marginTop: '0.25rem', color: '#fbbf24', fontWeight: 700 }}>
                  {gap.bilingual_500_benchmark?.human_annotated_count ?? 0} / {gap.bilingual_500_benchmark?.target_count ?? 500}
                </div>
                <div className="tl-muted" style={{ fontSize: '0.73rem' }}>
                  {gap.bilingual_500_benchmark?.status || 'PENDING_EXTERNAL_VALIDATION'} · CLI: scripts/bilingual_annotation_cli.py
                </div>
              </div>

              <div className="tl-card-subtle" style={{ fontSize: '0.8rem' }}>
                <strong>ClamAV Malware Scanner</strong>
                <div style={{ marginTop: '0.25rem', color: status.malware_scanner?.available ? '#34d399' : '#fbbf24', fontWeight: 700 }}>
                  {status.malware_scanner?.available ? `Active (${status.malware_scanner.active_engine})` : 'Unavailable — Strict Quarantine Active'}
                </div>
                <div className="tl-muted" style={{ fontSize: '0.73rem' }}>
                  Unscanned files stay quarantined; never marked clean.
                </div>
              </div>

              <div className="tl-card-subtle" style={{ fontSize: '0.8rem' }}>
                <strong>Kannada ASR (IndicWhisper)</strong>
                <div style={{ marginTop: '0.25rem', color: gap.kannada_asr?.indic_whisper_installed ? '#34d399' : '#fbbf24', fontWeight: 700 }}>
                  {gap.kannada_asr?.indic_whisper_installed ? 'Installed' : 'Weights Missing (Whisper-base fallback)'}
                </div>
                <div className="tl-muted" style={{ fontSize: '0.73rem' }}>
                  Strict non-substitution guard prevents silent EN output.
                </div>
              </div>

              <div className="tl-card-subtle" style={{ fontSize: '0.8rem' }}>
                <strong>Deepfake Neural Classifier</strong>
                <div style={{ marginTop: '0.25rem', color: gap.neural_deepfake_classifier?.onnx_checkpoint_present ? '#34d399' : '#fbbf24', fontWeight: 700 }}>
                  {gap.neural_deepfake_classifier?.onnx_checkpoint_present ? 'ONNX Loaded' : 'Checkpoint Pending (Forensic Signals Only)'}
                </div>
                <div className="tl-muted" style={{ fontSize: '0.73rem' }}>
                  PyTorch NLI: {status.ml_models?.initialized ? 'Loaded' : 'Unavailable (Lexical/Rule Fallback)'}
                </div>
              </div>
            </div>
          </section>

          {/* Publisher & Source Diversity Evaluation (Integrated cleanly from retired Source Management) */}
          {diversity && (
            <section className="tl-card tl-stack" style={{ gap: '0.85rem' }} aria-label="Publisher and Source Diversity Evaluation">
              <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem' }}>
                <div className="tl-row" style={{ gap: '0.5rem' }}>
                  <BarChart3 size={18} color="var(--accent-primary)" />
                  <h2 className="tl-h2" style={{ margin: 0 }}>Publisher &amp; Source Diversity Evaluation</h2>
                </div>
                <span className="tl-chip">
                  {diversity.article_diversity_metrics?.stored_articles_analyzed ?? 0} Stored Articles Audited
                </span>
              </div>

              <div className="tl-grid-4">
                <div className="tl-card-subtle">
                  <div className="tl-muted" style={{ fontSize: '0.75rem' }}>Healthy / Configured Feeds</div>
                  <div style={{ fontSize: '1.2rem', fontWeight: 700 }}>
                    {diversity.feed_summary?.healthy_feeds ?? 0} / {diversity.feed_summary?.configured_feeds ?? 0}
                  </div>
                  <div className="tl-muted" style={{ fontSize: '0.74rem' }}>
                    Fleet uptime: {diversity.feed_availability_over_time?.overall_fleet_uptime_pct ?? 'N/A'}%
                  </div>
                </div>

                <div className="tl-card-subtle">
                  <div className="tl-muted" style={{ fontSize: '0.75rem' }}>True Independent Original Publishers</div>
                  <div style={{ fontSize: '1.2rem', fontWeight: 700 }}>
                    {diversity.feed_summary?.unique_healthy_original_publishers_excluding_aggregators ?? 0}
                  </div>
                  <div className="tl-muted" style={{ fontSize: '0.74rem' }}>
                    {diversity.feed_summary?.unique_parent_organizations_configured ?? 0} configured orgs (excl. aggregators)
                  </div>
                </div>

                <div className="tl-card-subtle">
                  <div className="tl-muted" style={{ fontSize: '0.75rem' }}>Publisher Concentration (HHI)</div>
                  <div style={{ fontSize: '1.2rem', fontWeight: 700 }}>
                    {diversity.article_diversity_metrics?.publisher_concentration?.herfindahl_hirschman_index ?? 0}
                  </div>
                  <div className="tl-muted" style={{ fontSize: '0.74rem' }}>
                    Top org: {diversity.article_diversity_metrics?.publisher_concentration?.top_parent_organization || 'N/A'} ({diversity.article_diversity_metrics?.publisher_concentration?.top_parent_org_share_pct ?? 0}%)
                  </div>
                </div>

                <div className="tl-card-subtle">
                  <div className="tl-muted" style={{ fontSize: '0.75rem' }}>Language Split (EN / KN / Mixed)</div>
                  <div style={{ fontSize: '1.05rem', fontWeight: 700 }}>
                    {diversity.article_diversity_metrics?.language_distribution?.en?.pct ?? 0}% / {diversity.article_diversity_metrics?.language_distribution?.kn?.pct ?? 0}% / {diversity.article_diversity_metrics?.language_distribution?.mixed?.pct ?? 0}%
                  </div>
                  <div className="tl-muted" style={{ fontSize: '0.74rem' }}>
                    Syndicated: {diversity.article_diversity_metrics?.syndication_and_duplication?.syndicated_content_pct ?? 0}% · Dup: {diversity.article_diversity_metrics?.syndication_and_duplication?.duplicate_content_pct ?? 0}%
                  </div>
                </div>
              </div>

              <div className="tl-grid-2" style={{ gap: '0.75rem', alignItems: 'start' }}>
                <div className="tl-card-subtle tl-stack" style={{ gap: '0.45rem' }}>
                  <strong style={{ fontSize: '0.86rem' }}>Parent Organization Share (Deduplicated Across Feeds)</strong>
                  {(diversity.article_diversity_metrics?.publisher_breakdown || []).map((p) => (
                    <div key={p.parent_organization} style={{ fontSize: '0.81rem' }}>
                      <div className="tl-row" style={{ justifyContent: 'space-between' }}>
                        <span>
                          <strong>{p.parent_organization}</strong>
                          {p.is_aggregator && !String(p.parent_organization).toLowerCase().includes('aggregator') ? ' (Aggregator)' : ''}
                        </span>
                        <span className="tl-mono">{p.article_count} ({p.share_pct}%)</span>
                      </div>
                      <div style={{ height: '6px', background: 'rgba(148,163,184,0.18)', borderRadius: '4px', marginTop: '3px', overflow: 'hidden' }}>
                        <div style={{ width: `${Math.min(100, p.share_pct)}%`, height: '100%', background: p.is_aggregator ? '#fbbf24' : 'var(--accent-primary)' }} />
                      </div>
                    </div>
                  ))}
                </div>

                <div className="tl-card-subtle tl-stack" style={{ gap: '0.45rem' }}>
                  <div className="tl-row" style={{ gap: '0.4rem' }}>
                    <ShieldAlert size={15} color="#fbbf24" />
                    <strong style={{ fontSize: '0.86rem' }}>Explicit Source Diversity Limitations</strong>
                  </div>
                  {(diversity.diversity_limitations || []).length === 0 ? (
                    <p className="tl-muted" style={{ margin: 0, fontSize: '0.82rem' }}>No major concentration warnings detected.</p>
                  ) : (
                    <ul style={{ margin: 0, paddingLeft: '1.1rem', fontSize: '0.81rem', display: 'grid', gap: '0.35rem' }}>
                      {diversity.diversity_limitations.map((lim, idx) => (
                        <li key={idx} className="tl-muted">{lim}</li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            </section>
          )}

          {/* Managed RSS Feed Health & Controls (Integrated inside System Health) */}
          <section className="tl-card tl-stack" style={{ gap: '0.75rem' }}>
            <div className="tl-row" style={{ gap: '0.45rem' }}>
              <Rss size={17} color="var(--accent-primary)" />
              <h2 className="tl-h2" style={{ margin: 0 }}>Managed RSS Feed Diagnostics ({sourcesData.total})</h2>
            </div>

            <form onSubmit={handleAddSource} className="tl-card-subtle tl-stack" style={{ gap: '0.6rem' }}>
              <strong style={{ fontSize: '0.84rem' }}><Plus size={14} /> Register Verified RSS / Atom Source (Admin Sign-In Required)</strong>
              <div className="tl-grid-4">
                <input className="tl-input" required placeholder="Publisher Name" value={name} onChange={(e) => setName(e.target.value)} />
                <input className="tl-input" required placeholder="Public HTTPS Feed URL" value={url} onChange={(e) => setUrl(e.target.value)} />
                <select className="tl-select" value={language} onChange={(e) => setLanguage(e.target.value)}>
                  <option value="en">English (en)</option>
                  <option value="kn">Kannada (kn)</option>
                  <option value="mixed">Mixed</option>
                </select>
                <div className="tl-row" style={{ gap: '0.4rem' }}>
                  <input className="tl-input" style={{ width: '100px' }} type="number" min={60} max={86400} value={pollInterval} onChange={(e) => setPollInterval(e.target.value)} />
                  <button type="submit" className="tl-btn tl-btn-secondary">Add</button>
                </div>
              </div>
            </form>

            {(sourcesData.sources || []).map((src) => (
              <div key={src.id} className="tl-card-subtle tl-stack" style={{ gap: '0.4rem' }}>
                <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem' }}>
                  <div>
                    <strong>{src.name}</strong>{' '}
                    <span className="tl-chip">{String(src.language || 'en').toUpperCase()}</span>{' '}
                    <span className="tl-chip">{src.category}</span>{' '}
                    <span className="tl-chip" style={{ borderColor: HEALTH_COLORS[src.health_state] || '#94a3b8', color: HEALTH_COLORS[src.health_state] || '#94a3b8' }}>
                      {src.health_state}
                    </span>
                  </div>
                  <div className="tl-row" style={{ gap: '0.4rem' }}>
                    <select
                      aria-label={`Polling interval for ${src.name}`}
                      className="tl-select"
                      style={{ width: '120px' }}
                      value={src.poll_interval_seconds}
                      disabled={busyId === src.id}
                      onChange={(e) => handleIntervalChange(src, e.target.value)}
                    >
                      <option value={60}>Every 1m</option>
                      <option value={300}>Every 5m</option>
                      <option value={900}>Every 15m</option>
                      <option value={1800}>Every 30m</option>
                      <option value={3600}>Every 1h</option>
                    </select>
                    <button type="button" className="tl-btn tl-btn-secondary" onClick={() => handleTest(src)} disabled={busyId === src.id}>
                      <Play size={13} /> Test
                    </button>
                    <button type="button" className="tl-btn tl-btn-ghost" onClick={() => handleToggle(src)} disabled={busyId === src.id}>
                      <Power size={13} /> {src.is_active ? 'Disable' : 'Enable'}
                    </button>
                  </div>
                </div>
                <div className="tl-muted" style={{ fontSize: '0.76rem' }}>
                  Articles: <strong>{src.articles_retrieved_total}</strong> · Last attempt: {src.last_attempted_at || 'Never'} · Last success: {src.last_succeeded_at || 'Never'}
                  {src.last_error ? ` · Error: ${src.last_error}` : ''}
                </div>
              </div>
            ))}
          </section>
        </>
      )}
    </div>
  );
}
