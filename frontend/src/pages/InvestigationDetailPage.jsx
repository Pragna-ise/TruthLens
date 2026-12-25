import React, { useEffect, useState } from 'react';
import { Link, useLocation, useParams } from 'react-router-dom';
import { AlertCircle, ArrowLeft, Loader2 } from 'lucide-react';
import InvestigationResultView from '../components/InvestigationResultView';
import { fetchInvestigation } from '../services/api';

export default function InvestigationDetailPage() {
  const { investigationId } = useParams();
  const location = useLocation();
  const [investigation, setInvestigation] = useState(location.state?.investigation || null);
  const [loading, setLoading] = useState(!location.state?.investigation);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    setLoading(true);
    fetchInvestigation(investigationId)
      .then((res) => {
        if (active) setInvestigation(res);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [investigationId]);

  return (
    <div className="tl-stack">
      <div>
        <Link to="/history" className="tl-btn tl-btn-ghost" style={{ paddingLeft: 0 }}>
          <ArrowLeft size={16} /> Back to Investigation History
        </Link>
      </div>

      {loading ? (
        <div className="tl-row tl-muted">
          <Loader2 size={18} className="tl-spin" /> Loading investigation {investigationId}...
        </div>
      ) : error ? (
        <div className="tl-banner tl-banner-error">
          <AlertCircle size={18} /> <span>{error}</span>
        </div>
      ) : (
        <InvestigationResultView
          investigation={investigation}
          onReviewAdded={(rev) =>
            setInvestigation((prev) => ({
              ...prev,
              human_reviews: [rev, ...(prev.human_reviews || [])],
            }))
          }
        />
      )}
    </div>
  );
}
