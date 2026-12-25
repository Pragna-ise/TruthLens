import React, { useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';

const CHANNELS_LIST = [
  { id: "ndtv", name: "NDTV 24x7", lang: "EN" },
  { id: "indiatoday", name: "India Today", lang: "EN" },
  { id: "times_now", name: "Times Now", lang: "EN" },
  { id: "public_tv", name: "Public TV", lang: "KN" },
  { id: "tv9_kannada", name: "TV9 Kannada", lang: "KN" },
  { id: "suvarna_news", name: "Suvarna News", lang: "KN" }
];

export default function Sidebar() {
  const [channelsExpanded, setChannelsExpanded] = useState(true);
  const location = useLocation();

  return (
    <aside className="observatory-sidebar">
      {/* 1. Project Wordmark / Logo */}
      <div className="sidebar-brand-box">
        <NavLink to="/" className="brand-wordmark-link">
          <h1 className="brand-wordmark">NarrativeFlux</h1>
          <span className="brand-tagline">Media Reliability Observatory</span>
        </NavLink>
      </div>

      {/* 2. Main Navigation Links with Icons */}
      <nav className="sidebar-nav-menu">
        <NavLink
          to="/"
          className={({ isActive }) => `sidebar-nav-item ${isActive && location.pathname === '/' ? 'active' : ''}`}
          end
        >
          <svg className="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path>
            <polyline points="9 22 9 12 15 12 15 22"></polyline>
          </svg>
          <span>Home</span>
        </NavLink>

        <NavLink
          to="/leaderboard"
          className={({ isActive }) => `sidebar-nav-item ${isActive ? 'active' : ''}`}
        >
          <svg className="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <line x1="18" y1="20" x2="18" y2="10"></line>
            <line x1="12" y1="20" x2="12" y2="4"></line>
            <line x1="6" y1="20" x2="6" y2="14"></line>
          </svg>
          <span>Leaderboard</span>
        </NavLink>

        <NavLink
          to="/clusters"
          className={({ isActive }) => `sidebar-nav-item ${isActive ? 'active' : ''}`}
        >
          <svg className="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="18" cy="5" r="3"></circle>
            <circle cx="6" cy="12" r="3"></circle>
            <circle cx="18" cy="19" r="3"></circle>
            <line x1="8.59" y1="13.51" x2="15.42" y2="17.49"></line>
            <line x1="15.41" y1="6.51" x2="8.59" y2="10.49"></line>
          </svg>
          <span>Clusters</span>
        </NavLink>

        <NavLink
          to="/contagion"
          className={({ isActive }) => `sidebar-nav-item ${isActive ? 'active' : ''}`}
        >
          <svg className="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"></polygon>
          </svg>
          <span>Contagion</span>
        </NavLink>

        <NavLink
          to="/unresolved-stories"
          className={({ isActive }) => `sidebar-nav-item ${isActive ? 'active' : ''}`}
        >
          <svg className="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10"></circle>
            <line x1="12" y1="8" x2="12" y2="12"></line>
            <line x1="12" y1="16" x2="12.01" y2="16"></line>
          </svg>
          <span>Unresolved</span>
        </NavLink>

        <NavLink
          to="/methodology"
          className={({ isActive }) => `sidebar-nav-item ${isActive ? 'active' : ''}`}
        >
          <svg className="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
            <polyline points="14 2 14 8 20 8"></polyline>
            <line x1="16" y1="13" x2="8" y2="13"></line>
            <line x1="16" y1="17" x2="8" y2="17"></line>
            <polyline points="10 9 9 9 8 9"></polyline>
          </svg>
          <span>Methodology</span>
        </NavLink>
      </nav>

      {/* 3. Collapsible / Expandable Channels Section */}
      <div className="sidebar-channels-section">
        <button
          className="channels-header-toggle"
          onClick={() => setChannelsExpanded(!channelsExpanded)}
          aria-expanded={channelsExpanded}
        >
          <span className="channels-section-title">CHANNELS ({CHANNELS_LIST.length})</span>
          <span className="toggle-chevron">{channelsExpanded ? '▲' : '▼'}</span>
        </button>

        {channelsExpanded && (
          <div className="channels-sublist">
            {CHANNELS_LIST.map(ch => (
              <NavLink
                key={ch.id}
                to={`/channel/${ch.id}`}
                className={({ isActive }) => `channel-sublink ${isActive ? 'active' : ''}`}
              >
                <span className="ch-lang-pill">{ch.lang}</span>
                <span className="ch-subname">{ch.name}</span>
              </NavLink>
            ))}
          </div>
        )}
      </div>

      {/* 4. Bottom Footer */}
      <div className="sidebar-footer-meta">
        <p className="sidebar-about-line">Empirical Multilingual Observatory</p>
        <span className="sidebar-version-tag">v2.4 &bull; Structural Demo</span>
      </div>
    </aside>
  );
}
