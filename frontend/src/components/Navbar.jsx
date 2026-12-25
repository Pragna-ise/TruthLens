import React from 'react';
import { NavLink, useLocation } from 'react-router-dom';

export default function Navbar() {
  const location = useLocation();

  return (
    <header className="site-header">
      <div className="navbar-container">
        <div className="navbar-brand">
          <NavLink to="/" className="brand-logo">
            <span className="brand-title">NarrativeFlux</span>
            <span className="brand-sub">Explainable Media Reliability Observatory</span>
          </NavLink>
        </div>

        <nav className="navbar-links">
          <NavLink 
            to="/" 
            className={({ isActive }) => `nav-link ${isActive && location.pathname === '/' ? 'active' : ''}`}
            end
          >
            Observatory
          </NavLink>
          <NavLink 
            to="/leaderboard" 
            className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
          >
            Leaderboard
          </NavLink>
          <NavLink 
            to="/clusters" 
            className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
          >
            Clusters
          </NavLink>
          <NavLink 
            to="/contagion" 
            className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
          >
            Contagion
          </NavLink>
          <NavLink 
            to="/unresolved-stories" 
            className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
          >
            Unresolved
          </NavLink>
          <NavLink 
            to="/methodology" 
            className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
          >
            Methodology
          </NavLink>
        </nav>

        <div className="coverage-badge-pill">
          <span className="coverage-dot"></span>
          <NavLink to="/methodology" className="coverage-text">
            78.3% Verified (PIB &bull; data.gov &bull; ClaimReview &bull; Wires)
          </NavLink>
        </div>
      </div>
    </header>
  );
}
