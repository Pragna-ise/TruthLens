import React, { useEffect, useState } from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import {
  AlertTriangle,
  CheckCircle2,
  Eye,
  Lock,
  Radio,
  Search,
  Shield,
  ShieldAlert,
  Trash2,
  Upload,
} from 'lucide-react';
import {
  deleteCommunityReportByReceipt,
  fetchCommunityInfo,
  fetchCommunityReceiptStatus,
  fetchPublicCommunitySummaries,
  fetchReviewerCommunityDetail,
  fetchReviewerCommunityReports,
  reviewCommunityMatch,
  reviewCommunityReport,
  submitCommunityReport,
} from '../services/api';

const DEFAULT_CATEGORIES = [
  'Public Safety',
  'Infrastructure & Civic',
  'Weather & Disaster',
  'Health & Environment',
  'Transport & Mobility',
  'Governance & Policy',
  'Regional Event',
  'Other',
];

export default function CommunityEvidencePage() {
  const [tab, setTab] = useState('submit');
  const [info, setInfo] = useState(null);

  // Anonymous Submission Form State
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState('Regional Event');
  const [approximateLocation, setApproximateLocation] = useState('');
  const [eventOccurredAt, setEventOccurredAt] = useState('');
  const [language, setLanguage] = useState('auto');
  const [protectedExactLocation, setProtectedExactLocation] = useState('');
  const [locationConsent, setLocationConsent] = useState(false);
  const [optionalContact, setOptionalContact] = useState('');
  const [additionalObservations, setAdditionalObservations] = useState('');
  const [file, setFile] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [receipt, setReceipt] = useState(null);
  const [error, setError] = useState('');

  // Status Lookup & Self-Delete
  const [lookupId, setLookupId] = useState('');
  const [lookupToken, setLookupToken] = useState('');
  const [lookupRes, setLookupRes] = useState(null);

  // Public Redacted Summaries
  const [publicList, setPublicList] = useState([]);

  // Authorized Reviewer Console
  const [revReports, setRevReports] = useState([]);
  const [revStatusFilter, setRevStatusFilter] = useState('all');
  const [revUnmatchedOnly, setRevUnmatchedOnly] = useState(false);
  const [revDetail, setRevDetail] = useState(null);
  const [revError, setRevError] = useState('');
  const [reviewNotes, setReviewNotes] = useState('');
  const [reviewStatus, setReviewStatus] = useState('UNDER_REVIEW');
  const [approveSummary, setApproveSummary] = useState(false);

  useEffect(() => {
    fetchCommunityInfo().then(setInfo).catch(() => {});
    fetchPublicCommunitySummaries().then((r) => setPublicList(r.items || [])).catch(() => {});
  }, []);

  const loadReviewerQueue = async () => {
    setRevError('');
    try {
      const res = await fetchReviewerCommunityReports({
        status: revStatusFilter,
        unmatched_only: revUnmatchedOnly,
      });
      setRevReports(res.items || []);
    } catch (err) {
      setRevError(err.message || 'Sign in on Settings to access the Authorized Reviewer Console.');
    }
  };

  useEffect(() => {
    if (tab === 'reviewer') {
      loadReviewerQueue();
    }
  }, [tab, revStatusFilter, revUnmatchedOnly]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setReceipt(null);
    setSubmitting(true);
    try {
      const form = new FormData();
      form.append('title', title.trim());
      form.append('description', description.trim());
      form.append('category', category);
      form.append('approximate_location', approximateLocation.trim());
      form.append('language', language);
      if (eventOccurredAt.trim()) form.append('event_occurred_at', eventOccurredAt.trim());
      if (protectedExactLocation.trim() && locationConsent) {
        form.append('protected_exact_location', protectedExactLocation.trim());
        form.append('location_consent', 'true');
      }
      if (optionalContact.trim()) form.append('optional_contact', optionalContact.trim());
      if (additionalObservations.trim()) form.append('additional_observations', additionalObservations.trim());
      if (file) form.append('attachment', file);

      const res = await submitCommunityReport(form);
      setReceipt(res);
      setTitle('');
      setDescription('');
      setApproximateLocation('');
      setProtectedExactLocation('');
      setOptionalContact('');
      setAdditionalObservations('');
      setFile(null);
    } catch (err) {
      setError(err.message || 'Submission failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleLookup = async (e) => {
    e.preventDefault();
    setError('');
    setLookupRes(null);
    try {
      const res = await fetchCommunityReceiptStatus(lookupId.trim());
      setLookupRes(res);
    } catch (err) {
      setError(err.message || 'Report not found.');
    }
  };

  const handleSelfDelete = async () => {
    if (!lookupId.trim() || !lookupToken.trim()) {
      setError('Enter both Public Report ID and your secret Receipt Token to erase a report.');
      return;
    }
    setError('');
    try {
      await deleteCommunityReportByReceipt(lookupId.trim(), lookupToken.trim());
      setLookupRes({ deleted: true, public_report_id: lookupId.trim() });
    } catch (err) {
      setError(err.message || 'Unable to delete report.');
    }
  };

  const handleOpenReviewerDetail = async (id) => {
    setRevError('');
    try {
      const d = await fetchReviewerCommunityDetail(id);
      setRevDetail(d);
      setReviewStatus(d.status);
      setApproveSummary(Boolean(d.is_public_summary_approved));
    } catch (err) {
      setRevError(err.message);
    }
  };

  const handleSaveReview = async (e) => {
    e.preventDefault();
    if (!revDetail) return;
    setRevError('');
    try {
      const updated = await reviewCommunityReport(revDetail.public_report_id, {
        new_status: reviewStatus,
        notes: reviewNotes.trim() || 'Reviewed by authorized investigator.',
        approve_public_summary: approveSummary,
      });
      setRevDetail(updated);
      setReviewNotes('');
      loadReviewerQueue();
      fetchPublicCommunitySummaries().then((r) => setPublicList(r.items || [])).catch(() => {});
    } catch (err) {
      setRevError(err.message);
    }
  };

  const handleReviewMatch = async (matchId, decision) => {
    setRevError('');
    try {
      await reviewCommunityMatch(matchId, {
        review_status: decision,
        review_notes: `Reviewer marked match as ${decision}.`,
      });
      if (revDetail) handleOpenReviewerDetail(revDetail.public_report_id);
      loadReviewerQueue();
    } catch (err) {
      setRevError(err.message);
    }
  };

  return (
    <div className="tl-stack" style={{ gap: '1.15rem' }}>
      <header className="tl-card">
        <div className="tl-row" style={{ gap: '0.5rem', marginBottom: '0.35rem', flexWrap: 'wrap' }}>
          <Radio size={19} color="var(--accent-violet)" />
          <span className="tl-chip">TruthLens Community Signal</span>
          <span className="tl-chip">English &amp; ಕನ್ನಡ · Anonymous Intake</span>
        </div>
        <h1 className="tl-h1" style={{ margin: 0 }}>Community Evidence — Early Observations &amp; Future News Matching</h1>
        <p className="tl-muted" style={{ marginTop: '0.35rem', maxWidth: '790px' }}>
          Submit timestamped community observations before or alongside news coverage. Every submission starts as{' '}
          <strong>UNVERIFIED COMMUNITY REPORT</strong>, is stored separately from published news, strips EXIF/GPS
          metadata from photo previews, and is automatically compared against newly ingested Live News articles.
        </p>

        <div className="tl-row" style={{ gap: '0.5rem', marginTop: '0.85rem', flexWrap: 'wrap' }}>
          {[
            ['submit', '1. Anonymous Submission'],
            ['status', '2. Check Receipt Status'],
            ['public', `3. Redacted Public Summaries (${publicList.length})`],
            ['reviewer', '4. Community Intelligence Console (Reviewers)'],
          ].map(([k, label]) => (
            <button key={k} type="button" className={`tl-btn ${tab === k ? 'tl-btn-primary' : 'tl-btn-secondary'}`} onClick={() => setTab(k)}>
              {label}
            </button>
          ))}
        </div>
      </header>

      {/* Honest Anonymity Limitations Banner */}
      <div className="tl-banner tl-banner-warning">
        <Shield size={16} style={{ flexShrink: 0, marginTop: '2px' }} />
        <span>
          <strong>Privacy &amp; Anonymity Limitations:</strong>{' '}
          {info?.anonymity_limitations_notice ||
            'No name, account, or email is required and EXIF/GPS metadata is stripped from photo copies, but absolute anonymity cannot be guaranteed if network logs or uploaded media reveal identity.'}
        </span>
      </div>

      {/* Amber-Toned Unverified Community Signal Lifecycle Indicator (Never Looks Confirmed!) */}
      <div className="tl-card-subtle" style={{ borderLeft: '3px solid #f59e0b', padding: '0.75rem 0.9rem' }}>
        <div className="tl-grid-4" style={{ gap: '0.5rem', fontSize: '0.76rem' }}>
          {[
            { step: '1. Anonymous Intake', desc: 'Random CS-* ID · Receipt token', active: tab === 'submit' && !receipt },
            { step: '2. Quarantine Scan', desc: 'ClamAV / strict quarantine-first', active: submitting },
            { step: '3. Unverified Lead', desc: 'Amber warning · Never news proof', active: Boolean(receipt) || tab === 'status' },
            { step: '4. Delayed News Match', desc: 'Matched only when published news arrives', active: tab === 'reviewer' || tab === 'public' },
          ].map((st) => (
            <div
              key={st.step}
              style={{
                padding: '0.45rem 0.6rem',
                borderRadius: '8px',
                background: st.active ? 'rgba(245, 158, 11, 0.14)' : 'rgba(9, 14, 28, 0.55)',
                border: `1px solid ${st.active ? '#f59e0b' : 'rgba(148,163,184,0.16)'}`,
              }}
            >
              <strong style={{ color: st.active ? '#fcd34d' : '#cbd5e1', display: 'block' }}>{st.step}</strong>
              <span className="tl-muted" style={{ fontSize: '0.7rem' }}>{st.desc}</span>
            </div>
          ))}
        </div>
      </div>

      {error && (
        <div className="tl-banner tl-banner-error" role="alert">
          <AlertTriangle size={16} /> <span>{error}</span>
        </div>
      )}

      {/* TAB 1: PUBLIC SUBMISSION FORM */}
      {tab === 'submit' && (
        <form onSubmit={handleSubmit} className="tl-card tl-stack" style={{ gap: '0.9rem' }}>
          <h2 className="tl-h2" style={{ margin: 0 }}>Submit an Anonymous Community Observation</h2>
          <div className="tl-grid-2">
            <div>
              <label className="tl-label" htmlFor="cs-title">Event Title (English or Kannada) *</label>
              <input id="cs-title" className="tl-input" required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Brief, factual description of what was observed" />
            </div>
            <div>
              <label className="tl-label" htmlFor="cs-cat">Event Category</label>
              <select id="cs-cat" className="tl-select" value={category} onChange={(e) => setCategory(e.target.value)}>
                {(info?.categories || DEFAULT_CATEGORIES).map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
          </div>

          <div>
            <label className="tl-label" htmlFor="cs-desc">What did you witness or observe? *</label>
            <textarea id="cs-desc" className="tl-textarea" required style={{ minHeight: '95px' }} value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Describe concrete details (place, time, scale). Avoid naming private individuals or posting personal phone numbers." />
          </div>

          <div className="tl-grid-3">
            <div>
              <label className="tl-label" htmlFor="cs-loc">Approximate Location (Area / City) *</label>
              <input id="cs-loc" className="tl-input" required value={approximateLocation} onChange={(e) => setApproximateLocation(e.target.value)} placeholder="e.g., South Bengaluru / Mysuru" />
            </div>
            <div>
              <label className="tl-label" htmlFor="cs-time">Event Date &amp; Time (Optional ISO)</label>
              <input id="cs-time" className="tl-input" value={eventOccurredAt} onChange={(e) => setEventOccurredAt(e.target.value)} placeholder="e.g., 2026-12-25T08:30:00Z" />
            </div>
            <div>
              <label className="tl-label" htmlFor="cs-lang">Language</label>
              <select id="cs-lang" className="tl-select" value={language} onChange={(e) => setLanguage(e.target.value)}>
                <option value="auto">Auto-detect</option>
                <option value="en">English</option>
                <option value="kn">ಕನ್ನಡ (Kannada)</option>
              </select>
            </div>
          </div>

          <div>
            <label className="tl-label" htmlFor="cs-file"><Upload size={14} /> Optional Photo, Video, or PDF (Max 15 MB · Quarantine-first ClamAV scan &amp; EXIF/GPS stripping)</label>
            <input id="cs-file" type="file" accept=".jpg,.jpeg,.png,.webp,.pdf,.mp4,.webm" onChange={(e) => setFile(e.target.files?.[0] || null)} />
            {info?.malware_scanner && (
              <div className="tl-muted" style={{ fontSize: '0.76rem', marginTop: '0.25rem' }}>
                Malware scanner status: <strong>{info.malware_scanner.available ? `Active (${info.malware_scanner.active_engine})` : 'ClamAV unavailable locally — uploads remain safely quarantined & blocked from public preview'}</strong>
              </div>
            )}
          </div>

          <div className="tl-card-subtle tl-stack" style={{ gap: '0.6rem' }}>
            <div className="tl-row" style={{ gap: '0.4rem' }}>
              <Lock size={15} color="var(--accent-blue)" />
              <strong style={{ fontSize: '0.88rem' }}>Optional Reviewer-Only Private Fields (Never Shown Publicly)</strong>
            </div>
            <div className="tl-grid-2">
              <input className="tl-input" placeholder="Optional follow-up contact (reviewer-only)" value={optionalContact} onChange={(e) => setOptionalContact(e.target.value)} />
              <input className="tl-input" placeholder="Optional exact location/coordinates (requires consent below)" value={protectedExactLocation} onChange={(e) => setProtectedExactLocation(e.target.value)} />
            </div>
            <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.83rem' }}>
              <input type="checkbox" checked={locationConsent} onChange={(e) => setLocationConsent(e.target.checked)} />
              <span>I consent to store the exact location privately for authorized reviewer verification only.</span>
            </label>
            <input className="tl-input" placeholder="Optional additional observations" value={additionalObservations} onChange={(e) => setAdditionalObservations(e.target.value)} />
          </div>

          <div>
            <button type="submit" className="tl-btn tl-btn-primary" disabled={submitting}>
              {submitting ? 'Submitting Securely...' : 'Submit Anonymous Community Report'}
            </button>
          </div>

          {receipt && (
            <motion.div
              className="tl-card-subtle"
              style={{ borderColor: '#f59e0b' }}
              role="status"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.2 }}
            >
              <div className="tl-row" style={{ gap: '0.45rem', marginBottom: '0.35rem', flexWrap: 'wrap' }}>
                <ShieldAlert size={18} color="#fbbf24" />
                <strong>Unverified Community Lead Recorded — Save Your Receipt</strong>
                <span className="tl-chip" style={{ borderColor: '#fbbf24', color: '#fbbf24', fontSize: '0.72rem' }}>
                  {receipt.status}
                </span>
              </div>
              <div className="tl-mono" style={{ fontSize: '0.86rem' }}>
                Public Report ID: <strong>{receipt.public_report_id}</strong><br />
                Secret Receipt Token (shown once — needed for self-deletion): <strong>{receipt.receipt_token}</strong><br />
                Potential News Matches Found: <strong>{receipt.initial_potential_news_matches}</strong> (not corroborated until reviewer verification)
              </div>
              <p className="tl-muted" style={{ margin: '0.4rem 0 0', fontSize: '0.82rem' }}>{receipt.status_note}</p>
            </motion.div>
          )}
        </form>
      )}

      {/* TAB 2: RECEIPT STATUS & SELF-DELETION */}
      {tab === 'status' && (
        <div className="tl-card tl-stack" style={{ gap: '0.85rem' }}>
          <h2 className="tl-h2" style={{ margin: 0 }}>Check Report Status or Erase Your Submission</h2>
          <form onSubmit={handleLookup} className="tl-row" style={{ gap: '0.6rem', flexWrap: 'wrap' }}>
            <input className="tl-input" style={{ flex: '1 1 220px' }} placeholder="Public Report ID (e.g., CS-A1B2C3D4E5F6)" value={lookupId} onChange={(e) => setLookupId(e.target.value)} required />
            <input className="tl-input" style={{ flex: '1 1 220px' }} placeholder="Secret Receipt Token (required only to delete)" value={lookupToken} onChange={(e) => setLookupToken(e.target.value)} />
            <button type="submit" className="tl-btn tl-btn-primary"><Search size={14} /> Check Status</button>
            <button type="button" className="tl-btn tl-btn-secondary" onClick={handleSelfDelete}><Trash2 size={14} /> Delete My Report</button>
          </form>
          {lookupRes && (
            <div className="tl-card-subtle">
              {lookupRes.deleted ? (
                <strong>Report {lookupRes.public_report_id} and any attached files have been permanently deleted.</strong>
              ) : (
                <div className="tl-stack" style={{ gap: '0.3rem', fontSize: '0.88rem' }}>
                  <div><strong>Report ID:</strong> {lookupRes.public_report_id} · <span className="tl-chip">{lookupRes.status}</span></div>
                  <div><strong>Category:</strong> {lookupRes.category} · <strong>Area:</strong> {lookupRes.approximate_location}</div>
                  <div><strong>Submitted:</strong> {lookupRes.submitted_at} · <strong>Potential News Matches:</strong> {lookupRes.potential_news_matches_count}</div>
                  <div className="tl-muted">{lookupRes.privacy_note}</div>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* TAB 3: REDACTED PUBLIC SUMMARIES */}
      {tab === 'public' && (
        <div className="tl-card tl-stack" style={{ gap: '0.75rem' }}>
          <h2 className="tl-h2" style={{ margin: 0 }}>Reviewer-Approved Redacted Public Summaries</h2>
          <p className="tl-muted" style={{ marginTop: 0, fontSize: '0.85rem' }}>
            Raw anonymous submissions are never exposed here. Only redacted summaries approved by an authorized reviewer appear below.
          </p>
          {publicList.length === 0 ? (
            <p className="tl-muted">No reviewer-approved public community summaries yet.</p>
          ) : (
            publicList.map((item) => (
              <div key={item.public_report_id} className="tl-card-subtle">
                <div className="tl-row" style={{ justifyContent: 'space-between' }}>
                  <strong>{item.title}</strong>
                  <span className="tl-chip">{item.status}</span>
                </div>
                <p style={{ margin: '0.35rem 0' }}>{item.public_summary_redacted}</p>
                <div className="tl-muted" style={{ fontSize: '0.78rem' }}>
                  Area: {item.approximate_location} · Submitted: {item.submitted_at} · ID: {item.public_report_id}
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {/* TAB 4: AUTHORIZED REVIEWER COMMUNITY INTELLIGENCE CONSOLE */}
      {tab === 'reviewer' && (
        <div className="tl-stack" style={{ gap: '0.9rem' }}>
          <div className="tl-card tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.6rem' }}>
            <div className="tl-row" style={{ gap: '0.5rem' }}>
              <ShieldAlert size={18} color="var(--accent-blue)" />
              <h2 className="tl-h2" style={{ margin: 0 }}>Community Intelligence Console (Authorized Reviewers)</h2>
            </div>
            <div className="tl-row" style={{ gap: '0.5rem' }}>
              <select className="tl-select" value={revStatusFilter} onChange={(e) => setRevStatusFilter(e.target.value)}>
                <option value="all">All Statuses</option>
                <option value="UNVERIFIED_COMMUNITY_REPORT">Unverified</option>
                <option value="POTENTIAL_NEWS_MATCH">Potential News Match</option>
                <option value="UNDER_REVIEW">Under Review</option>
                <option value="INDEPENDENTLY_CORROBORATED">Independently Corroborated</option>
                <option value="REJECTED">Rejected</option>
              </select>
              <label style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', fontSize: '0.84rem' }}>
                <input type="checkbox" checked={revUnmatchedOnly} onChange={(e) => setRevUnmatchedOnly(e.target.checked)} />
                Unmatched Only
              </label>
            </div>
          </div>

          {revError && (
            <div className="tl-banner tl-banner-warning" role="alert">
              <Lock size={15} /> <span>{revError}</span>
            </div>
          )}

          <div className="tl-grid-2" style={{ alignItems: 'start' }}>
            <div className="tl-card tl-stack" style={{ gap: '0.55rem' }}>
              <h3 className="tl-h3" style={{ margin: 0 }}>Reports Queue ({revReports.length})</h3>
              {revReports.length === 0 ? (
                <p className="tl-muted">No reports in this view.</p>
              ) : (
                revReports.map((r) => (
                  <button
                    key={r.public_report_id}
                    type="button"
                    className="tl-card-subtle"
                    style={{ textAlign: 'left', cursor: 'pointer', borderColor: revDetail?.public_report_id === r.public_report_id ? 'var(--accent-blue)' : undefined }}
                    onClick={() => handleOpenReviewerDetail(r.public_report_id)}
                  >
                    <div className="tl-row" style={{ justifyContent: 'space-between' }}>
                      <strong>{r.title}</strong>
                      <span className="tl-chip">{r.status}</span>
                    </div>
                    <div className="tl-muted" style={{ fontSize: '0.78rem', marginTop: '0.2rem' }}>
                      {r.public_report_id} · {r.approximate_location} · Matches: {r.matches_count} · Attachments: {r.attachments_count}
                    </div>
                  </button>
                ))
              )}
            </div>

            <div className="tl-card tl-stack" style={{ gap: '0.75rem' }}>
              {!revDetail ? (
                <p className="tl-muted"><Eye size={15} /> Select a community report to inspect early-signal timeline, matches, and moderation actions.</p>
              ) : (
                <>
                  <div className="tl-row" style={{ justifyContent: 'space-between' }}>
                    <h3 className="tl-h3" style={{ margin: 0 }}>{revDetail.title}</h3>
                    <span className="tl-chip">{revDetail.status}</span>
                  </div>
                  <p style={{ margin: 0 }}>{revDetail.description}</p>
                  <div className="tl-card-subtle" style={{ fontSize: '0.84rem' }}>
                    <strong>Early-Signal Assessment:</strong> {revDetail.early_signal_assessment?.explanation}
                  </div>
                  {revDetail.abuse_flags?.length > 0 && (
                    <div className="tl-banner tl-banner-warning">
                      <AlertTriangle size={15} /> <span>Automated Safety Flags: {revDetail.abuse_flags.join(', ')}</span>
                    </div>
                  )}
                  {(revDetail.spam_flags?.length > 0 || revDetail.duplicate_of_report_id) && (
                    <div className="tl-banner tl-banner-info">
                      <AlertTriangle size={15} />
                      <span>
                        Duplicate / Spam Screening: {revDetail.spam_flags?.join(', ') || 'flagged'}
                        {revDetail.duplicate_of_report_id ? ` · Linked to ${revDetail.duplicate_of_report_id}` : ''}
                      </span>
                    </div>
                  )}

                  {revDetail.attachments?.length > 0 && (
                    <div className="tl-card-subtle tl-stack" style={{ gap: '0.35rem', fontSize: '0.82rem' }}>
                      <strong>Attachments &amp; Quarantine Status ({revDetail.attachments.length})</strong>
                      {revDetail.attachments.map((att) => (
                        <div key={att.id} style={{ paddingTop: '0.25rem', borderTop: '1px solid var(--border-subtle)' }}>
                          <div>
                            <strong>{att.original_filename_safe}</strong> ({att.media_type}) ·{' '}
                            <span className="tl-chip" style={{ fontSize: '0.7rem', borderColor: att.is_quarantined ? '#fbbf24' : '#34d399', color: att.is_quarantined ? '#fbbf24' : '#34d399' }}>
                              {att.scan_status}
                            </span>
                          </div>
                          <div className="tl-muted" style={{ fontSize: '0.75rem' }}>
                            Engine: {att.scanner_engine || 'none'} · Quarantined: {att.is_quarantined ? 'YES (public preview blocked)' : 'NO'} · EXIF stripped: {att.exif_stripped ? 'YES' : 'Pending scan'}
                            {att.scanner_error ? ` · Note: ${att.scanner_error}` : ''}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}

                  <div>
                    <strong>News Matches ({revDetail.news_matches?.length || 0})</strong>
                    {(revDetail.news_matches || []).map((m) => (
                      <div key={m.id} className="tl-card-subtle" style={{ marginTop: '0.45rem', fontSize: '0.83rem' }}>
                        <strong>{m.article_publisher}: {m.article_title}</strong>
                        <div className="tl-muted">{m.temporal_summary}</div>
                        <div className="tl-row" style={{ gap: '0.4rem', marginTop: '0.4rem' }}>
                          <button type="button" className="tl-btn tl-btn-secondary" onClick={() => handleReviewMatch(m.id, 'confirmed_match')}>Confirm Corroboration</button>
                          <button type="button" className="tl-btn tl-btn-ghost" onClick={() => handleReviewMatch(m.id, 'rejected_false_match')}>Reject False Match</button>
                        </div>
                      </div>
                    ))}
                  </div>

                  <form onSubmit={handleSaveReview} className="tl-card-subtle tl-stack" style={{ gap: '0.5rem' }}>
                    <strong>Update Moderation Status</strong>
                    <select className="tl-select" value={reviewStatus} onChange={(e) => setReviewStatus(e.target.value)}>
                      {(info?.statuses || ['UNDER_REVIEW', 'NEEDS_MORE_INFORMATION', 'PARTIALLY_CORROBORATED', 'INDEPENDENTLY_CORROBORATED', 'UNRESOLVED', 'REJECTED']).map((s) => (
                        <option key={s} value={s}>{s}</option>
                      ))}
                    </select>
                    <textarea className="tl-textarea" style={{ minHeight: '60px' }} placeholder="Reviewer audit notes..." value={reviewNotes} onChange={(e) => setReviewNotes(e.target.value)} required />
                    <label style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', fontSize: '0.82rem' }}>
                      <input type="checkbox" checked={approveSummary} onChange={(e) => setApproveSummary(e.target.checked)} />
                      Approve redacted public summary visibility
                    </label>
                    <button type="submit" className="tl-btn tl-btn-primary">Save Review</button>
                  </form>
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
