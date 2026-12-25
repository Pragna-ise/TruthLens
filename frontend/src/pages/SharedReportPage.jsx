import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { AlertCircle, ArrowLeft, Loader2 } from 'lucide-react';
import InvestigationResultView from '../components/InvestigationResultView';
import { fetchSharedReport } from '../services/api';

export default function SharedReportPage() {
  const { shareToken } = useParams();
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    fetchSharedReport(shareToken)
      .then((res) => { if (active) setReport(res); })
      .catch((err) => { if (active) setError(err.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [shareToken]);

  return (
    <div className="tl-stack">
      <div className="tl-row" style={{ justifyContent: 'space-between' }}>
        <Link to="/" className="tl-btn tl-btn-ghost" style={{ paddingLeft: 0 }}>
          <ArrowLeft size={16} /> TruthLens Home
        </Link>
        {report && (
          <span className="tl-chip tl-mono">Shareable Report · {report.report_id}</span>
        )}
      </div>

      {loading ? (
        <div className="tl-row tl-muted">
          <Loader2 size={18} className="tl-spin" /> Loading shared report...
        </div>
      ) : error ? (
        <div className="tl-banner tl-banner-error">
          <AlertCircle size={18} /> <span>{error}</span>
        </div>
      ) : (
        <InvestigationResultView investigation={report?.investigation} />
      )}
    </div>
  );
}
