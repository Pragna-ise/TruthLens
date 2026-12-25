import React from 'react';
import { Link } from 'react-router-dom';
import { ShieldCheck, Video } from 'lucide-react';

export default function Navbar() {
  return (
    <header className="navbar">
      <Link to="/" className="navbar-brand">
        <div className="navbar-logo-badge">
          <ShieldCheck size={22} />
        </div>
        <div>
          <div className="navbar-title">TruthLens</div>
          <div className="navbar-tagline">Broadcast Media Auditing &amp; Public Safety Triage</div>
        </div>
      </Link>

      <div className="navbar-actions">
        <Link to="/live-audit" className="btn-primary" style={{ padding: '0.45rem 1rem', fontSize: '0.84rem' }}>
          <Video size={15} />
          <span>Audit Broadcast</span>
        </Link>
      </div>
    </header>
  );
}
