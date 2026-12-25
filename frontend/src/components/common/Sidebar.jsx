import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Video,
  AlertTriangle,
  ScanEye,
  GitFork,
  Radio,
  BookOpen,
  CheckCircle2,
  Archive,
  Settings,
  Eye,
  TrendingUp,
  Volume2,
  Activity
} from 'lucide-react';

export default function Sidebar() {
  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', color: '#38bdf8', fontSize: '0.85rem', fontWeight: 700, letterSpacing: '0.05em' }}>
          <div style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#10b981', boxShadow: '0 0 8px #10b981' }} />
          <span>TRUTHSENSE INTELLIGENCE</span>
        </div>
      </div>

      <div className="sidebar-label">Operations Hub</div>
      <nav className="sidebar-nav">
        <NavLink to="/" end className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
          <LayoutDashboard size={18} />
          <span>Overview &amp; Telemetry</span>
        </NavLink>

        <NavLink to="/live-audit" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
          <Video size={18} />
          <span>Live Multimodal Audit</span>
        </NavLink>

        <NavLink to="/triage-center" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
          <AlertTriangle size={18} />
          <span>Public Safety Triage</span>
        </NavLink>
      </nav>

      <div className="sidebar-label">Interactive Analysis Tools</div>
      <nav className="sidebar-nav">
        <NavLink to="/viewer-impact" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
          <Eye size={18} />
          <span>Mute TV vs Audio Impact</span>
        </NavLink>

        <NavLink to="/panic-simulator" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
          <TrendingUp size={18} />
          <span>Rumour Spread Calculator</span>
        </NavLink>

        <NavLink to="/voice-advisory" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
          <Volume2 size={18} />
          <span>Official Voice Clarification</span>
        </NavLink>
      </nav>

      <div className="sidebar-label">Forensics &amp; Contagion</div>
      <nav className="sidebar-nav">
        <NavLink to="/forensics" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
          <ScanEye size={18} />
          <span>Forensics &amp; Speech Lab</span>
        </NavLink>

        <NavLink to="/contagion-graph" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
          <GitFork size={18} />
          <span>First-Mover Contagion</span>
        </NavLink>

        <NavLink to="/channel-directory" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
          <Radio size={18} />
          <span>Channel Matrix</span>
        </NavLink>
      </nav>

      <div className="sidebar-label">Repository &amp; System</div>
      <nav className="sidebar-nav">
        <NavLink to="/history" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
          <Archive size={18} />
          <span>Audited History</span>
        </NavLink>

        <NavLink to="/methodology" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
          <BookOpen size={18} />
          <span>Methodology &amp; Defense</span>
        </NavLink>

        <NavLink to="/settings" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
          <Settings size={18} />
          <span>Settings &amp; Thresholds</span>
        </NavLink>
      </nav>

      <div className="sidebar-footer">
        <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '0.5rem', letterSpacing: '0.05em' }}>
          SYSTEM STATUS
        </div>
        <div className="model-chip">
          <span>PIB &amp; Police Records</span>
          <span style={{ color: 'var(--status-green)', display: 'flex', alignItems: 'center', gap: '3px' }}>
            <CheckCircle2 size={12} /> Connected
          </span>
        </div>
        <div className="model-chip">
          <span>Voice Emotion Analysis</span>
          <span style={{ color: '#a855f7', display: 'flex', alignItems: 'center', gap: '3px' }}>
            <Activity size={12} /> Active
          </span>
        </div>
        <div className="model-chip">
          <span>English &amp; Kannada Voice</span>
          <span style={{ color: 'var(--status-green)', display: 'flex', alignItems: 'center', gap: '3px' }}>
            <CheckCircle2 size={12} /> Ready
          </span>
        </div>
      </div>
    </aside>
  );
}
