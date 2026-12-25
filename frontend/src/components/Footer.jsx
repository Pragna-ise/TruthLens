import React from 'react';
import { Link } from 'react-router-dom';

export default function Footer() {
  return (
    <footer className="site-footer">
      <div className="footer-content">
        <div className="footer-left">
          <p className="footer-disclaimer">
            <strong>TruthLens Evaluation System</strong> &mdash; Empirical Broadcast Neutrality &amp; Multimodal Bias Auditor.
          </p>
          <p className="footer-subtext">
            Benchmarked against PIB Fact Check (pib.gov.in), Open Government Data (data.gov.in), Google Fact Check Tools (ClaimReview), and PTI/ANI Wires.
          </p>
        </div>
        <div className="footer-right">
          <Link to="/methodology" className="footer-link">Methodology &amp; Bias Index Formula</Link>
          <span className="footer-sep">&bull;</span>
          <Link to="/leaderboard" className="footer-link">Channel Leaderboard</Link>
          <span className="footer-sep">&bull;</span>
          <Link to="/clusters" className="footer-link">Editorial Clusters</Link>
        </div>
      </div>
    </footer>
  );
}
