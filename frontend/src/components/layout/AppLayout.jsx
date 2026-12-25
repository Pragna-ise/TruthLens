import React, { useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { motion, useReducedMotion } from 'framer-motion';
import {
  ChevronLeft,
  ChevronRight,
  Compass,
  Dna,
  HeartPulse,
  History,
  Layers,
  LayoutDashboard,
  Menu,
  Newspaper,
  Radio,
  Settings,
  ShieldCheck,
  Smile,
  X,
} from 'lucide-react';

// Primary navigation strictly limited to the exact 10 TruthLens 2.8 sections
const PRIMARY_NAV_ITEMS = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/live-news', label: 'Live News', icon: Newspaper },
  { to: '/multimodal-verify', label: 'Multimodal Verification', icon: Layers },
  { to: '/emotion', label: 'Emotion Intelligence', icon: Smile },
  { to: '/evidence-explorer', label: 'Evidence Explorer', icon: Compass },
  { to: '/information-dna', label: 'Information DNA', icon: Dna },
  { to: '/community-evidence', label: 'Community Signals', icon: Radio },
  { to: '/history', label: 'Investigation History', icon: History },
  { to: '/system-health', label: 'System Health', icon: HeartPulse },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export default function AppLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();
  const prefersReduced = useReducedMotion();

  return (
    <div className="tl-app">
      {mobileOpen && (
        <div
          className="tl-sidebar-backdrop"
          onClick={() => setMobileOpen(false)}
          aria-hidden="true"
        />
      )}

      <aside
        className={`tl-sidebar ${collapsed ? 'collapsed' : ''} ${mobileOpen ? 'mobile-open' : ''}`}
        aria-label="Main navigation sidebar"
      >
        <div className="tl-sidebar-header">
          <NavLink to="/" className="tl-brand" onClick={() => setMobileOpen(false)}>
            <span className="tl-brand-mark" aria-hidden="true">
              <ShieldCheck size={19} />
            </span>
            {!collapsed && (
              <span style={{ overflow: 'hidden' }}>
                <span className="tl-brand-name">TruthLens</span>
                <span className="tl-brand-sub">Evidence Intelligence</span>
              </span>
            )}
          </NavLink>

          <button
            type="button"
            className="tl-collapse-btn"
            onClick={() => setCollapsed((c) => !c)}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? <ChevronRight size={15} /> : <ChevronLeft size={15} />}
          </button>
        </div>

        <nav className="tl-sidebar-nav" aria-label="Primary sections">
          {!collapsed && <div className="tl-nav-group-label">Intelligence Workspace</div>}
          {PRIMARY_NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              title={collapsed ? label : undefined}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) => `tl-nav-item ${isActive ? 'active' : ''}`}
            >
              {({ isActive }) => (
                <>
                  {isActive && !prefersReduced && (
                    <motion.span
                      layoutId="tl-active-nav-indicator"
                      className="tl-nav-active-pill"
                      transition={{ type: 'spring', stiffness: 420, damping: 32 }}
                      aria-hidden="true"
                    />
                  )}
                  <Icon size={17} aria-hidden="true" style={{ flexShrink: 0, position: 'relative', zIndex: 1 }} />
                  {!collapsed && <span style={{ position: 'relative', zIndex: 1 }}>{label}</span>}
                </>
              )}
            </NavLink>
          ))}
        </nav>

        {!collapsed && (
          <div className="tl-sidebar-footer">
            <div className="tl-row" style={{ gap: '0.45rem', marginBottom: '0.25rem' }}>
              <span className="tl-pulse-dot" aria-hidden="true" />
              <span style={{ color: 'var(--text-secondary)', fontWeight: 600 }}>EN &amp; ಕನ್ನಡ Engine</span>
            </div>
            <div>Evidence-first · Honest abstention</div>
          </div>
        )}
      </aside>

      <div className="tl-workspace">
        <header className="tl-topbar">
          <div className="tl-row">
            <button
              type="button"
              className="tl-mobile-btn"
              onClick={() => setMobileOpen((o) => !o)}
              aria-label="Toggle navigation drawer"
            >
              {mobileOpen ? <X size={18} /> : <Menu size={18} />}
            </button>
            <span className="tl-muted" style={{ fontWeight: 600 }}>
              TruthLens · Multilingual Evidence Intelligence Platform
            </span>
          </div>

          <div className="tl-row" style={{ gap: '0.5rem' }}>
            <NavLink to="/multimodal-verify" className="tl-btn tl-btn-primary" style={{ padding: '0.42rem 0.85rem', minHeight: '34px', fontSize: '0.82rem' }}>
              <Layers size={14} /> Multimodal Verify
            </NavLink>
          </div>
        </header>

        <main className="tl-main">
          <motion.div
            key={location.pathname}
            initial={prefersReduced ? false : { opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: prefersReduced ? 0 : 0.18, ease: 'easeOut' }}
          >
            <Outlet />
          </motion.div>
        </main>
      </div>
    </div>
  );
}
