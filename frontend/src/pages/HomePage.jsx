import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  FileSearch,
  Film,
  Globe,
  Image as ImageIcon,
  Loader2,
  Search,
  ShieldCheck,
} from 'lucide-react';
import VerdictBadge from '../components/VerdictBadge';
import { fetchHistory, verifyClaim, verifyUrl } from '../services/api';

export default function HomePage() {
  const navigate = useNavigate();
  const [mode, setMode] = useState('claim'); // 'claim' | 'url'
  const [inputText, setInputText] = useState('');
  const [urlInput, setUrlInput] = useState('');
  const [language, setLanguage] = useState('auto');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const [recent, setRecent] = useState([]);
  const [recentLoading, setRecentLoading] = useState(true);
  const [recentError, setRecentError] = useState('');

  useEffect(() => {
    let active = true;
    fetchHistory({ page: 1, page_size: 5 })
      .then((data) => {
        if (active) setRecent(data.items || []);
      })
      .catch((err) => {
        if (active) setRecentError(err.message);
      })
      .finally(() => {
        if (active) setRecentLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const result =
        mode === 'claim'
          ? await verifyClaim({ text: inputText, language })
          : await verifyUrl({ url: urlInput, language });
      navigate(`/investigation/${result.investigation_id}`, { state: { investigation: result } });
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="tl-stack" style={{ gap: '2rem' }}>
      {/* Hero & Primary Verification Input */}
      <section className="tl-card" style={{ padding: '2rem' }}>
        <div style={{ maxWidth: '760px' }}>
          <div className="tl-chip" style={{ marginBottom: '0.75rem', background: 'var(--accent-soft)', color: 'var(--accent-primary)', borderColor: 'var(--accent-border)' }}>
            <ShieldCheck size={14} aria-hidden="true" /> Evidence-First Multilingual Verification
          </div>
          <h1 className="tl-h1">Verify questionable news, headlines, and posts with real evidence.</h1>
          <p className="tl-lead" style={{ marginBottom: '1.5rem' }}>
            Understand what is being claimed, inspect the primary sources supporting or contradicting it,
            see why the conclusion was reached, and know clearly when there is insufficient evidence.
          </p>
        </div>

        <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '1rem' }}>
          <div className="tl-tabs" role="tablist" aria-label="Verification input mode">
            <button
              type="button"
              role="tab"
              aria-selected={mode === 'claim'}
              className={`tl-tab ${mode === 'claim' ? 'active' : ''}`}
              onClick={() => { setMode('claim'); setError(''); }}
            >
              <FileSearch size={15} /> Text or Headline
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === 'url'}
              className={`tl-tab ${mode === 'url' ? 'active' : ''}`}
              onClick={() => { setMode('url'); setError(''); }}
            >
              <Globe size={15} /> Article URL
            </button>
          </div>

          <div className="tl-row" style={{ gap: '0.5rem' }}>
            <label htmlFor="home-lang" className="tl-muted" style={{ fontWeight: 600 }}>Language:</label>
            <select
              id="home-lang"
              className="tl-select"
              style={{ width: 'auto', padding: '0.45rem 0.75rem' }}
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
            >
              <option value="auto">Auto-detect (EN / ಕನ್ನಡ)</option>
              <option value="en">English</option>
              <option value="kn">ಕನ್ನಡ (Kannada)</option>
            </select>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="tl-stack" style={{ gap: '0.9rem' }}>
          {mode === 'claim' ? (
            <div>
              <label htmlFor="home-claim-input" className="tl-label">
                Paste a news claim, social-media post, or headline (English or Kannada)
              </label>
              <textarea
                id="home-claim-input"
                className="tl-textarea"
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                placeholder="Example: The Central Government introduced an 18% GST on all savings account interest... or ಕೇಂದ್ರ ಬಜೆಟ್‌ನಲ್ಲಿ ಉಳಿತಾಯ ಖಾತೆ ಬಡ್ಡಿ ಮೇಲೆ 18% ಜಿಎಸ್‌ಟಿ ವಿಧಿಸಲಾಗಿದೆ..."
                required
                minLength={3}
              />
            </div>
          ) : (
            <div>
              <label htmlFor="home-url-input" className="tl-label">
                Paste a public news article URL (http:// or https://)
              </label>
              <input
                id="home-url-input"
                type="url"
                className="tl-input"
                value={urlInput}
                onChange={(e) => setUrlInput(e.target.value)}
                placeholder="https://example.com/news-article"
                required
              />
            </div>
          )}

          {error && (
            <div className="tl-banner tl-banner-error" role="alert">
              <AlertCircle size={18} style={{ flexShrink: 0, marginTop: '2px' }} />
              <span>{error}</span>
            </div>
          )}

          <div className="tl-row" style={{ justifyContent: 'space-between' }}>
            <div className="tl-row" style={{ gap: '0.5rem' }}>
              <Link to="/verify-image" className="tl-btn tl-btn-secondary">
                <ImageIcon size={16} /> Verify Image
              </Link>
              <Link to="/verify-media" className="tl-btn tl-btn-secondary">
                <Film size={16} /> Verify Audio / Video
              </Link>
            </div>
            <button
              type="submit"
              className="tl-btn tl-btn-primary"
              disabled={submitting || (mode === 'claim' ? !inputText.trim() : !urlInput.trim())}
            >
              {submitting ? <Loader2 size={16} className="tl-spin" /> : <Search size={16} />}
              {submitting ? 'Retrieving & Evaluating Evidence...' : 'Verify with Evidence'}
            </button>
          </div>
        </form>
      </section>

      {/* How Verification Works */}
      <section>
        <h2 className="tl-h2" style={{ marginBottom: '0.85rem' }}>How TruthLens verifies claims</h2>
        <div className="tl-grid-3">
          <div className="tl-card">
            <h3 className="tl-h3">1. Extract checkable claims</h3>
            <p className="tl-muted" style={{ margin: 0 }}>
              Separates factual assertions from opinions, predictions, questions, and satire across English and Kannada.
            </p>
          </div>
          <div className="tl-card">
            <h3 className="tl-h3">2. Retrieve &amp; compare sources</h3>
            <p className="tl-muted" style={{ margin: 0 }}>
              Retrieves matching passages from primary statistics, statutory advisories, independent fact-checks, and wire reports — deduplicating shared origins.
            </p>
          </div>
          <div className="tl-card">
            <h3 className="tl-h3">3. Transparent verdict or abstention</h3>
            <p className="tl-muted" style={{ margin: 0 }}>
              Shows supporting and contradicting citations side by side. When evidence is missing or weak, TruthLens explicitly abstains.
            </p>
          </div>
        </div>
      </section>

      {/* Recent Genuine Investigations */}
      <section className="tl-card">
        <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '1rem' }}>
          <h2 className="tl-h2" style={{ margin: 0 }}>Recent Investigations</h2>
          <Link to="/history" style={{ fontWeight: 600, fontSize: '0.875rem', display: 'inline-flex', alignItems: 'center', gap: '0.25rem' }}>
            View all history <ArrowRight size={14} />
          </Link>
        </div>

        {recentLoading ? (
          <div className="tl-row tl-muted">
            <Loader2 size={16} className="tl-spin" /> Loading saved investigations...
          </div>
        ) : recentError ? (
          <div className="tl-banner tl-banner-warning">
            <AlertCircle size={16} style={{ flexShrink: 0, marginTop: '2px' }} />
            <span>{recentError}</span>
          </div>
        ) : recent.length === 0 ? (
          <div className="tl-card-subtle tl-muted">
            No investigations have been saved yet. Submit a claim, URL, image, or audio/video file above to create your first verified record.
          </div>
        ) : (
          <div className="tl-stack" style={{ gap: '0.7rem' }}>
            {recent.map((item) => (
              <Link
                key={item.id}
                to={`/investigation/${item.id}`}
                className="tl-card-subtle"
                style={{ display: 'block', color: 'inherit', textDecoration: 'none' }}
              >
                <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '0.3rem' }}>
                  <strong style={{ color: 'var(--text-primary)' }}>{item.title}</strong>
                  <VerdictBadge verdict={item.overall_verdict} />
                </div>
                <div className="tl-row tl-muted" style={{ justifyContent: 'space-between', fontSize: '0.8rem' }}>
                  <span>
                    {item.input_type} · {item.detected_language.toUpperCase()} · {item.evidence_count} evidence passage(s)
                  </span>
                  <span className="tl-mono">{new Date(item.created_at).toLocaleString()}</span>
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
