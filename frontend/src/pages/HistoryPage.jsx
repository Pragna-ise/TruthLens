import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { motion, useReducedMotion } from 'framer-motion';
import { AlertCircle, Loader2, Search, Trash2 } from 'lucide-react';
import VerdictBadge from '../components/VerdictBadge';
import { AnimatedCard } from '../components/motion/MotionPrimitives';
import { deleteInvestigation, fetchHistory } from '../services/api';

const VERDICT_OPTIONS = [
  'all',
  'SUPPORTED BY DATABASE REPORTS',
  'CONTRADICTED BY DATABASE REPORTS',
  'MIXED DATABASE EVIDENCE',
  'INSUFFICIENT DATABASE EVIDENCE',
  'OPINION / NOT OBJECTIVELY VERIFIABLE',
  'OUTDATED OR MISSING CONTEXT',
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

export default function HistoryPage() {
  const [search, setSearch] = useState('');
  const [verdict, setVerdict] = useState('all');
  const [language, setLanguage] = useState('all');
  const [page, setPage] = useState(1);
  const [data, setData] = useState({ items: [], total: 0, total_pages: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const reduced = useReducedMotion();

  const load = async (targetPage = page) => {
    setLoading(true);
    setError('');
    try {
      const res = await fetchHistory({ page: targetPage, page_size: 12, search, verdict, language });
      setData(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(page);
  }, [page, verdict, language]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    setPage(1);
    load(1);
  };

  const handleDelete = async (id) => {
    try {
      await deleteInvestigation(id);
      load(page);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <motion.div
      className="tl-stack"
      initial={reduced ? false : { opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: reduced ? 0 : 0.22 }}
    >
      <div>
        <h1 className="tl-h1">Investigation History</h1>
        <p className="tl-lead">
          Every saved investigation is stored in the relational database with full source citations, timestamps, and provenance.
        </p>
      </div>

      <AnimatedCard delay={0.04}>
        <form onSubmit={handleSearchSubmit} className="tl-row" style={{ gap: '0.75rem' }}>
          <div style={{ flex: '1 1 240px' }}>
            <label htmlFor="hist-search" className="tl-label">Search claims or summaries</label>
            <input
              id="hist-search"
              className="tl-input"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search keywords..."
            />
          </div>
          <div style={{ minWidth: '180px' }}>
            <label htmlFor="hist-verdict" className="tl-label">Verdict</label>
            <select
              id="hist-verdict"
              className="tl-select"
              value={verdict}
              onChange={(e) => { setVerdict(e.target.value); setPage(1); }}
            >
              {VERDICT_OPTIONS.map((v) => (
                <option key={v} value={v}>
                  {v === 'all' ? 'All verdicts' : v.replace(/_/g, ' ')}
                </option>
              ))}
            </select>
          </div>
          <div style={{ minWidth: '140px' }}>
            <label htmlFor="hist-lang" className="tl-label">Language</label>
            <select
              id="hist-lang"
              className="tl-select"
              value={language}
              onChange={(e) => { setLanguage(e.target.value); setPage(1); }}
            >
              <option value="all">All</option>
              <option value="en">English</option>
              <option value="kn">Kannada</option>
              <option value="mixed">Mixed</option>
            </select>
          </div>
          <div style={{ alignSelf: 'flex-end' }}>
            <button type="submit" className="tl-btn tl-btn-primary">
              <Search size={15} /> Filter
            </button>
          </div>
        </form>
      </AnimatedCard>

      {error && (
        <div className="tl-banner tl-banner-error" role="alert">
          <AlertCircle size={18} style={{ flexShrink: 0, marginTop: '2px' }} />
          <span>{error}</span>
        </div>
      )}

      <section className="tl-card">
        <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '1rem' }}>
          <strong>{data.total} investigation(s) stored</strong>
          {data.total_pages > 1 && (
            <span className="tl-muted">Page {data.page} of {data.total_pages}</span>
          )}
        </div>

        {loading ? (
          <div className="tl-row tl-muted">
            <Loader2 size={16} className="tl-spin" /> Loading persisted investigations...
          </div>
        ) : data.items.length === 0 ? (
          <div className="tl-card-subtle tl-muted">
            No matching investigations found. <Link to="/multimodal-verify">Start Multimodal Verification</Link> or explore <Link to="/live-news">Live News</Link>.
          </div>
        ) : (
          <div className="tl-table-wrap">
            <table className="tl-table">
              <thead>
                <tr>
                  <th>Claim / Title</th>
                  <th>Verdict</th>
                  <th>Type / Lang</th>
                  <th>Evidence</th>
                  <th>Date</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <Link to={`/investigation/${item.id}`} style={{ fontWeight: 600 }}>
                        {item.title}
                      </Link>
                      <div className="tl-muted" style={{ fontSize: '0.8rem', marginTop: '0.2rem' }}>
                        {item.reasoning_summary?.slice(0, 120)}
                        {item.reasoning_summary?.length > 120 ? '…' : ''}
                      </div>
                    </td>
                    <td><VerdictBadge verdict={item.overall_verdict} /></td>
                    <td>
                      <span className="tl-chip">{item.input_type}</span>{' '}
                      <span className="tl-chip">{item.detected_language.toUpperCase()}</span>
                    </td>
                    <td className="tl-mono">{item.evidence_count}</td>
                    <td className="tl-mono tl-muted">{new Date(item.created_at).toLocaleDateString()}</td>
                    <td>
                      <button
                        type="button"
                        className="tl-btn tl-btn-danger"
                        style={{ padding: '0.35rem 0.6rem', minHeight: '32px' }}
                        onClick={() => handleDelete(item.id)}
                        aria-label={`Delete investigation ${item.id}`}
                      >
                        <Trash2 size={14} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {data.total_pages > 1 && (
          <div className="tl-row" style={{ justifyContent: 'flex-end', marginTop: '1rem' }}>
            <button
              type="button"
              className="tl-btn tl-btn-secondary"
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
            >
              Previous
            </button>
            <button
              type="button"
              className="tl-btn tl-btn-secondary"
              disabled={page >= data.total_pages}
              onClick={() => setPage((p) => p + 1)}
            >
              Next
            </button>
          </div>
        )}
      </section>
    </motion.div>
  );
}
