import React, { useEffect, useState } from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import { AlertCircle, CheckCircle2, Loader2, LogOut, ShieldAlert, Trash2, User } from 'lucide-react';
import { AnimatedCard } from '../components/motion/MotionPrimitives';
import {
  eraseMyData,
  fetchCurrentUser,
  fetchOperationalMetrics,
  fetchPrivacyPolicy,
  fetchSystemStatus,
  getAuthToken,
  loginAccount,
  registerAccount,
  runRetentionCleanup,
  setAuthToken,
} from '../services/api';

export default function SettingsPage() {
  const [status, setStatus] = useState(null);
  const [privacy, setPrivacy] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [privacyMsg, setPrivacyMsg] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Optional Account Auth State
  const [user, setUser] = useState(null);
  const [authMode, setAuthMode] = useState('login');
  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [authMsg, setAuthMsg] = useState('');
  const [authErr, setAuthErr] = useState('');
  const reduced = useReducedMotion();

  useEffect(() => {
    let active = true;
    fetchSystemStatus()
      .then((res) => { if (active) setStatus(res); })
      .catch((err) => { if (active) setError(err.message); })
      .finally(() => { if (active) setLoading(false); });
    fetchPrivacyPolicy().then((p) => { if (active) setPrivacy(p); }).catch(() => {});
    fetchOperationalMetrics().then((m) => { if (active) setMetrics(m); }).catch(() => {});

    if (getAuthToken()) {
      fetchCurrentUser()
        .then((u) => { if (active) setUser(u); })
        .catch(() => setAuthToken(''));
    }
    return () => { active = false; };
  }, []);

  const handleAuthSubmit = async (e) => {
    e.preventDefault();
    setAuthErr('');
    setAuthMsg('');
    try {
      const res =
        authMode === 'login'
          ? await loginAccount({ email, password })
          : await registerAccount({ email, full_name: fullName, password });
      setAuthToken(res.access_token);
      setUser(res.user);
      setPassword('');
      setAuthMsg(authMode === 'login' ? 'Signed in successfully.' : 'Account created and signed in.');
    } catch (err) {
      setAuthErr(err.message);
    }
  };

  const handleLogout = () => {
    setAuthToken('');
    setUser(null);
    setAuthMsg('Signed out.');
  };

  return (
    <motion.div
      className="tl-stack"
      initial={reduced ? false : { opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: reduced ? 0 : 0.22 }}
    >
      <div>
        <h1 className="tl-h1">Settings &amp; System Status</h1>
        <p className="tl-lead">
          Inspect live backend health, ML/multimodal dependency availability, external provider configuration, and optional account authentication.
        </p>
      </div>

      {/* System Health */}
      <AnimatedCard delay={0.04}>
        <h2 className="tl-h2">Live Backend &amp; Dependency Health</h2>
        {loading ? (
          <div className="tl-row tl-muted"><Loader2 size={16} className="tl-spin" /> Checking backend status...</div>
        ) : error ? (
          <div className="tl-banner tl-banner-error"><AlertCircle size={18} /> <span>{error}</span></div>
        ) : status ? (
          <div className="tl-stack">
            <div className="tl-grid-3">
              <div className="tl-card-subtle">
                <div className="tl-muted">Database</div>
                <strong>{status.database?.status} ({status.database?.engine})</strong>
                <div className="tl-mono tl-muted">{status.database?.tables_count} tables · {status.database?.investigations_stored} saved</div>
              </div>
              <div className="tl-card-subtle">
                <div className="tl-muted">Local Verified Corpus</div>
                <strong>{status.evidence_corpus?.total_passages} passages</strong>
                <div className="tl-mono tl-muted">{status.evidence_corpus?.unique_publishers} publishers</div>
              </div>
              <div className="tl-card-subtle">
                <div className="tl-muted">Neural ML Runtime</div>
                <strong>{status.ml_models?.initialized ? 'Loaded' : 'Graceful Unavailable'}</strong>
                <div className="tl-mono tl-muted">Lexical BM25 + TF-IDF active</div>
              </div>
            </div>

            <div>
              <h3 className="tl-h3">Optional External Evidence API Providers</h3>
              <p className="tl-muted" style={{ marginTop: 0 }}>
                Configure keys in <code className="tl-mono">backend/.env</code> (never in frontend code). Unconfigured providers stay in a graceful-unavailable state without simulating results.
              </p>
              <div className="tl-grid-3">
                {Object.entries(status.external_providers || {}).map(([name, info]) => (
                  <div key={name} className="tl-card-subtle">
                    <div style={{ fontWeight: 600 }}>{name}</div>
                    <div className="tl-mono tl-muted">{info.env_var}</div>
                    <div style={{ marginTop: '0.3rem', fontSize: '0.82rem', fontWeight: 600, color: info.configured ? '#065f46' : '#64748b' }}>
                      {info.configured ? 'Configured (Live)' : 'Not configured (Local corpus mode)'}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div>
              <h3 className="tl-h3">Local ML &amp; Multimodal Engine Status</h3>
              <div className="tl-table-wrap">
                <table className="tl-table">
                  <thead>
                    <tr>
                      <th>Component</th>
                      <th>Status</th>
                      <th>Details</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(status.ml_models?.models || {}).map(([k, m]) => (
                      <tr key={k}>
                        <td className="tl-mono">{k}</td>
                        <td><span className="tl-chip">{m.status}</span></td>
                        <td className="tl-muted">{m.error || m.backbone || 'Ready'}</td>
                      </tr>
                    ))}
                    <tr>
                      <td className="tl-mono">ffmpeg_video_audio</td>
                      <td>
                        <span className="tl-chip">
                          {status.multimodal_capabilities?.video?.ffmpeg_audio_extraction?.available ? 'available' : 'unavailable'}
                        </span>
                      </td>
                      <td className="tl-muted">
                        {status.multimodal_capabilities?.video?.ffmpeg_audio_extraction?.reason || 'Installed on PATH'}
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        ) : null}
      </AnimatedCard>

      {/* Privacy, Retention & Operational Monitoring (Part H) */}
      <section className="tl-card tl-stack" style={{ gap: '0.85rem' }}>
        <h2 className="tl-h2" style={{ margin: 0 }}>Privacy, Data Retention &amp; Operational Metrics</h2>
        <p className="tl-muted" style={{ margin: 0 }}>
          Temporary media uploads are deleted immediately after synchronous processing. Use these controls to enforce retention expiry or erase your signed-in account data.
        </p>
        {privacy && (
          <div className="tl-grid-3">
            <div className="tl-card-subtle">
              <div className="tl-muted">Retention Window</div>
              <strong>{privacy.retention_days} days</strong>
              <div className="tl-mono tl-muted">Owner-enforced deletion: active</div>
            </div>
            <div className="tl-card-subtle">
              <div className="tl-muted">Temp Upload Storage</div>
              <strong>{privacy.storage_footprint?.tmp_dir?.files ?? 0} file(s)</strong>
              <div className="tl-mono tl-muted">{((privacy.storage_footprint?.tmp_dir?.bytes ?? 0) / 1024).toFixed(1)} KB</div>
            </div>
            <div className="tl-card-subtle">
              <div className="tl-muted">Database Footprint</div>
              <strong>{metrics?.database_backend || 'sqlite'}</strong>
              <div className="tl-mono tl-muted">
                {metrics?.database_file_bytes ? `${(metrics.database_file_bytes / 1024).toFixed(1)} KB` : 'External DB'} · {metrics?.table_row_counts?.audit_logs ?? 0} audit logs
              </div>
            </div>
          </div>
        )}
        <div className="tl-row" style={{ gap: '0.6rem', flexWrap: 'wrap' }}>
          <button
            type="button"
            className="tl-btn tl-btn-secondary"
            onClick={async () => {
              try {
                const r = await runRetentionCleanup(privacy?.retention_days || 30);
                setPrivacyMsg(`Retention cleanup finished (removed ${r.tmp_files_removed} stale temp files).`);
                fetchPrivacyPolicy().then(setPrivacy).catch(() => {});
              } catch (err) {
                setPrivacyMsg(err.message);
              }
            }}
          >
            <ShieldAlert size={15} /> Run Retention Cleanup
          </button>
          {user && (
            <button
              type="button"
              className="tl-btn tl-btn-danger"
              onClick={async () => {
                try {
                  const r = await eraseMyData();
                  setPrivacyMsg(`Erased your persisted records: ${JSON.stringify(r.deleted_rows)}`);
                } catch (err) {
                  setPrivacyMsg(err.message);
                }
              }}
            >
              <Trash2 size={15} /> Erase All My Saved Data
            </button>
          )}
        </div>
        {privacyMsg && <div className="tl-banner tl-banner-info">{privacyMsg}</div>}
      </section>

      {/* Optional Account Authentication */}
      <section className="tl-card">
        <h2 className="tl-h2">Account Authentication (Optional)</h2>
        <p className="tl-muted" style={{ marginTop: 0 }}>
          Sign in to associate saved investigations and human reviewer notes with your account.
        </p>

        {user ? (
          <div className="tl-card-subtle tl-row" style={{ justifyContent: 'space-between' }}>
            <div className="tl-row">
              <User size={18} color="var(--accent-primary)" />
              <div>
                <strong>{user.full_name}</strong>
                <div className="tl-muted">{user.email} · Role: {user.role}</div>
              </div>
            </div>
            <button type="button" className="tl-btn tl-btn-secondary" onClick={handleLogout}>
              <LogOut size={15} /> Sign Out
            </button>
          </div>
        ) : (
          <div className="tl-stack">
            <div className="tl-tabs" style={{ alignSelf: 'flex-start' }}>
              <button type="button" className={`tl-tab ${authMode === 'login' ? 'active' : ''}`} onClick={() => setAuthMode('login')}>
                Sign In
              </button>
              <button type="button" className={`tl-tab ${authMode === 'register' ? 'active' : ''}`} onClick={() => setAuthMode('register')}>
                Create Account
              </button>
            </div>

            <form onSubmit={handleAuthSubmit} className="tl-stack" style={{ maxWidth: '460px' }}>
              {authMode === 'register' && (
                <div>
                  <label htmlFor="auth-name" className="tl-label">Full Name</label>
                  <input id="auth-name" className="tl-input" value={fullName} onChange={(e) => setFullName(e.target.value)} required />
                </div>
              )}
              <div>
                <label htmlFor="auth-email" className="tl-label">Email</label>
                <input id="auth-email" type="email" className="tl-input" value={email} onChange={(e) => setEmail(e.target.value)} required />
              </div>
              <div>
                <label htmlFor="auth-pass" className="tl-label">Password (min 8 characters)</label>
                <input id="auth-pass" type="password" className="tl-input" minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} required />
              </div>
              {authErr && <div className="tl-banner tl-banner-error">{authErr}</div>}
              {authMsg && (
                <div className="tl-banner tl-banner-info">
                  <CheckCircle2 size={16} /> <span>{authMsg}</span>
                </div>
              )}
              <div>
                <button type="submit" className="tl-btn tl-btn-primary">
                  {authMode === 'login' ? 'Sign In' : 'Create Account'}
                </button>
              </div>
            </form>
          </div>
        )}
      </section>
    </motion.div>
  );
}
