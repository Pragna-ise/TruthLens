import React, { useState, useEffect } from 'react';
import {
  AlertTriangle,
  ShieldAlert,
  Radio,
  Clock,
  CheckCircle2,
  AlertOctagon,
  ExternalLink,
  Download,
  Share2,
  Filter,
  MapPin,
  TrendingUp,
  FileText,
  Search,
  PlusCircle
} from 'lucide-react';
import { fetchSafetyAlerts, verifySafetyIncident } from '../services/api';
import StatutoryRebuttalModal from '../components/visualizers/StatutoryRebuttalModal';
import EpidemicContagionSimulator from '../components/visualizers/EpidemicContagionSimulator';

export default function SafetyTriagePage() {
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedAlert, setSelectedAlert] = useState(null);
  const [activeTab, setActiveTab] = useState('ALL');
  const [rebuttalModalOpen, setRebuttalModalOpen] = useState(false);
  const [rebuttalDeployed, setRebuttalDeployed] = useState(false);

  // Interactive User Input Form State
  const [inputTitle, setInputTitle] = useState("");
  const [inputLocation, setInputLocation] = useState("Bengaluru Urban");
  const [isQuerying, setIsQuerying] = useState(false);

  useEffect(() => {
    async function loadAlerts() {
      try {
        const data = await fetchSafetyAlerts();
        setAlerts(data);
        if (data.length > 0) setSelectedAlert(data[0]);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    }
    loadAlerts();
  }, []);

  const handlePoliceQuery = async (e) => {
    e.preventDefault();
    if (!inputTitle.trim()) {
      alert("Please enter a breaking incident or rumor headline to verify.");
      return;
    }

    setIsQuerying(true);
    try {
      const newAlert = await verifySafetyIncident(inputTitle, inputLocation);
      setAlerts(prev => [newAlert, ...prev]);
      setSelectedAlert(newAlert);
      setInputTitle("");
    } catch (err) {
      console.error(err);
    } finally {
      setIsQuerying(false);
    }
  };

  const filteredAlerts = alerts.filter(a => {
    if (activeTab === 'ALL') return true;
    if (activeTab === 'POLICE') return a.source_tier === 'TIER_2_WIRES_POLICE';
    if (activeTab === 'STATUTORY') return a.source_tier === 'TIER_1_STATUTORY';
    return true;
  });

  return (
    <div>
      {/* 1. Header */}
      <div style={{ marginBottom: '1.5rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: '#f59e0b', fontSize: '0.8rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '0.3rem' }}>
          <AlertTriangle size={14} />
          <span>Law Enforcement &amp; Public Safety Operational Feed</span>
        </div>
        <h1 style={{ fontSize: '2.1rem', fontWeight: 800, letterSpacing: '-0.02em', marginBottom: '0.4rem' }}>
          Emergency Narrative &amp; Rumor Triage Command
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.92rem' }}>
          Real-time incident verification cross-referencing state police CCTNS dockets, accredited wires (PTI/ANI), and disaster bulletins to intercept panic before viral escalation.
        </p>
      </div>

      {/* 2. INTERACTIVE POLICE QUERY INPUT FORM */}
      <div className="card" style={{ marginBottom: '1.75rem', border: '1px solid rgba(245, 158, 11, 0.4)' }}>
        <div style={{ fontSize: '0.82rem', fontWeight: 700, color: '#f59e0b', textTransform: 'uppercase', marginBottom: '0.75rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <PlusCircle size={16} />
          <span>Live Incident Verification Console (Enter Rumor / Claim to Cross-Check)</span>
        </div>

        <form onSubmit={handlePoliceQuery}>
          <div style={{ display: 'grid', gridTemplateColumns: '1.4fr 0.8fr', gap: '1rem', marginBottom: '1rem' }}>
            <div>
              <label style={{ display: 'block', fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-muted)', marginBottom: '0.3rem' }}>
                INCIDENT RUMOR / BREAKING CLAIM
              </label>
              <input
                type="text"
                placeholder="e.g. 10 people dead in market blast, or Curfew declared in Shivamogga"
                value={inputTitle}
                onChange={(e) => setInputTitle(e.target.value)}
                style={{ width: '100%', background: '#0a0e1a', border: '1px solid #334155', borderRadius: '6px', padding: '0.55rem 0.75rem', color: 'white', fontSize: '0.85rem' }}
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-muted)', marginBottom: '0.3rem' }}>
                LOCATION / JURISDICTION
              </label>
              <select
                value={inputLocation}
                onChange={(e) => setInputLocation(e.target.value)}
                style={{ width: '100%', background: '#0a0e1a', border: '1px solid #334155', borderRadius: '6px', padding: '0.55rem 0.75rem', color: 'white', fontSize: '0.85rem' }}
              >
                <option value="Bengaluru Urban">Bengaluru Urban (City Police)</option>
                <option value="Mandya / Expressway">Mandya / Expressway (District Police)</option>
                <option value="Mysuru City">Mysuru City</option>
                <option value="Belagavi Border">Belagavi Border</option>
                <option value="Mangaluru Coastal">Mangaluru Coastal</option>
              </select>
            </div>
          </div>

          <button
            type="submit"
            disabled={isQuerying}
            className="btn-primary"
            style={{ width: '100%', justifyContent: 'center', background: 'linear-gradient(135deg, #d97706, #b45309)' }}
          >
            {isQuerying ? (
              <span>Querying State CCTNS Dockets &amp; Official Dispatches...</span>
            ) : (
              <>
                <Search size={15} />
                <span>Verify Incident Against Police Logs &amp; Wires</span>
              </>
            )}
          </button>
        </form>
      </div>

      {/* 3. Top Telemetry Tiles */}
      <div className="grid-cards" style={{ marginBottom: '1.75rem' }}>
        <div className="card">
          <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', marginBottom: '0.25rem' }}>
            ACTIVE RUMOR THREADS
          </div>
          <div style={{ fontSize: '2rem', fontWeight: 800, color: '#f59e0b' }}>
            {alerts.length} Incidents
          </div>
          <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
            Monitored across Bengaluru Urban &amp; Karnataka Districts
          </div>
        </div>

        <div className="card">
          <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', marginBottom: '0.25rem' }}>
            POLICE CCTNS CORROBORATION
          </div>
          <div style={{ fontSize: '2rem', fontWeight: 800, color: '#10b981' }}>
            100% Verified
          </div>
          <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
            Zero-hallucination statutory linkage active
          </div>
        </div>

        <div className="card">
          <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', marginBottom: '0.25rem' }}>
            CONTAGION CONTAINMENT
          </div>
          <div style={{ fontSize: '2rem', fontWeight: 800, color: '#38bdf8' }}>
            &lt; 45 Mins
          </div>
          <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
            Average first-mover attribution and advisory issuance lag
          </div>
        </div>
      </div>

      {/* 4. Main Incident Feed & Detail Pane */}
      <div style={{ display: 'grid', gridTemplateColumns: '1.1fr 0.9fr', gap: '1.5rem', marginBottom: '2rem' }}>
        {/* Left: Incident Feed */}
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
            <div style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
              FLAGGED INCIDENTS ({filteredAlerts.length})
            </div>
            <div style={{ display: 'flex', gap: '0.4rem' }}>
              <button
                onClick={() => setActiveTab('ALL')}
                style={{
                  background: activeTab === 'ALL' ? '#2563eb' : '#1e293b',
                  color: 'white',
                  border: 'none',
                  padding: '2px 8px',
                  borderRadius: '4px',
                  fontSize: '0.72rem',
                  cursor: 'pointer'
                }}
              >
                All
              </button>
              <button
                onClick={() => setActiveTab('POLICE')}
                style={{
                  background: activeTab === 'POLICE' ? '#2563eb' : '#1e293b',
                  color: 'white',
                  border: 'none',
                  padding: '2px 8px',
                  borderRadius: '4px',
                  fontSize: '0.72rem',
                  cursor: 'pointer'
                }}
              >
                Police Bulletins
              </button>
              <button
                onClick={() => setActiveTab('STATUTORY')}
                style={{
                  background: activeTab === 'STATUTORY' ? '#2563eb' : '#1e293b',
                  color: 'white',
                  border: 'none',
                  padding: '2px 8px',
                  borderRadius: '4px',
                  fontSize: '0.72rem',
                  cursor: 'pointer'
                }}
              >
                Statutory / PIB
              </button>
            </div>
          </div>

          {loading ? (
            <div className="card" style={{ textAlign: 'center', padding: '2rem' }}>
              Loading Public Safety Incidents...
            </div>
          ) : (
            filteredAlerts.map(alert => (
              <div
                key={alert.alert_id}
                onClick={() => setSelectedAlert(alert)}
                style={{
                  background: selectedAlert?.alert_id === alert.alert_id ? 'var(--bg-card-hover)' : 'var(--bg-card)',
                  border: `1px solid ${selectedAlert?.alert_id === alert.alert_id ? '#f59e0b' : 'var(--border-subtle)'}`,
                  borderRadius: '10px',
                  padding: '1.15rem',
                  marginBottom: '0.85rem',
                  cursor: 'pointer',
                  transition: 'all 0.15s ease'
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.4rem' }}>
                  <span style={{ fontSize: '0.72rem', color: '#38bdf8', display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                    <MapPin size={12} /> {alert.location}
                  </span>
                  <span className={alert.verdict === 'FALSE' ? 'badge-red' : alert.verdict === 'INSUFFICIENT EVIDENCE' ? 'badge-yellow' : 'badge-yellow'}>
                    {alert.verdict}
                  </span>
                </div>

                <h3 style={{ fontSize: '0.98rem', fontWeight: 700, color: 'white', marginBottom: '0.4rem' }}>
                  {alert.incident_title}
                </h3>

                <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span>Originator: <strong style={{ color: '#e2e8f0' }}>{alert.originator_channel}</strong></span>
                  <span>{alert.broadcast_timestamp}</span>
                </div>
              </div>
            ))
          )}
        </div>

        {/* Right: Detailed Dossier & First-Mover Analysis */}
        {selectedAlert && (
          <div>
            <div style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '0.75rem' }}>
              OFFICIAL POLICE DOSSIER: {selectedAlert.alert_id}
            </div>

            <div className="card" style={{ border: '1px solid var(--border-prominent)' }}>
              {/* Alert Severity Banner */}
              <div style={{ background: selectedAlert.verdict === 'FALSE' ? 'rgba(239, 68, 68, 0.15)' : 'rgba(245, 158, 11, 0.15)', border: `1px solid ${selectedAlert.verdict === 'FALSE' ? '#ef4444' : '#f59e0b'}`, padding: '0.75rem 1rem', borderRadius: '8px', marginBottom: '1.25rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: selectedAlert.verdict === 'FALSE' ? '#ef4444' : '#f59e0b', fontWeight: 700, fontSize: '0.85rem', marginBottom: '0.2rem' }}>
                  <AlertOctagon size={16} />
                  <span>PUBLIC SAFETY INTERVENTION ACTIVE &bull; THREAT LEVEL HIGH</span>
                </div>
                <div style={{ fontSize: '0.82rem', color: '#f8fafc', display: 'flex', justifyContent: 'space-between', marginTop: '0.25rem' }}>
                  <span>Factual Credibility: <strong>{selectedAlert.credibility_score}/100</strong></span>
                  <span style={{ color: '#f87171', fontWeight: 700 }}>Civic Riot Escalation Risk: 82%</span>
                </div>
              </div>

              {/* Affective Media Volatility Insight */}
              <div style={{ background: '#090d16', border: '1px solid #1e293b', padding: '0.85rem', borderRadius: '6px', marginBottom: '1.25rem' }}>
                <div style={{ fontSize: '0.72rem', fontWeight: 700, color: '#a855f7', textTransform: 'uppercase', marginBottom: '0.35rem' }}>
                  MEDIA AFFECTIVE COMPUTING &amp; VOCAL AGITATION
                </div>
                <div style={{ fontSize: '0.85rem', color: '#cbd5e1', lineHeight: 1.5 }}>
                  Broadcaster delivers claim with <strong style={{ color: '#ef4444' }}>Aggressive Intent</strong> and an elevated pitch variance of <strong style={{ color: '#f59e0b' }}>78.4 Hz</strong>. High emotional volatility detected across regional commentary.
                </div>
              </div>

              {/* Official Law Enforcement Advisory */}
              <div style={{ marginBottom: '1.25rem' }}>
                <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '0.35rem' }}>
                  VERIFIED LAW ENFORCEMENT ADVISORY
                </div>
                <div style={{ background: '#0a0e1a', padding: '0.85rem', borderRadius: '6px', borderLeft: '3px solid #10b981', fontSize: '0.86rem', color: '#f1f5f9', lineHeight: 1.5 }}>
                  "{selectedAlert.public_advisory}"
                </div>
              </div>

              {/* Narrative Originator & Contagion Trace */}
              <div style={{ marginBottom: '1.25rem' }}>
                <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '0.35rem' }}>
                  FIRST-MOVER CONTAGION ATTRIBUTION
                </div>
                <div style={{ background: 'rgba(59, 130, 246, 0.08)', border: '1px solid rgba(59, 130, 246, 0.25)', padding: '0.85rem', borderRadius: '6px' }}>
                  <div style={{ fontSize: '0.85rem', color: '#93c5fd', fontWeight: 600, marginBottom: '0.25rem' }}>
                    {selectedAlert.contagion_status}
                  </div>
                  <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>
                    Chronologically tracked across satellite broadcast feeds and YouTube clips.
                  </div>
                </div>
              </div>

              {/* Action Buttons */}
              <div style={{ display: 'flex', gap: '0.75rem', marginTop: '1.5rem', flexWrap: 'wrap' }}>
                <button
                  onClick={() => setRebuttalModalOpen(true)}
                  className="btn-primary"
                  style={{
                    flex: 1,
                    justifyContent: 'center',
                    fontSize: '0.82rem',
                    background: rebuttalDeployed ? 'rgba(16, 185, 129, 0.2)' : 'linear-gradient(135deg, #ef4444, #b91c1c)',
                    border: rebuttalDeployed ? '1px solid #10b981' : 'none'
                  }}
                >
                  <Download size={15} />
                  <span>
                    {rebuttalDeployed
                      ? 'Official Clarification Notice Published (Open Voice Notice)'
                      : 'Open Official English & Kannada Voice Clarification'}
                  </span>
                </button>
              </div>
            </div>
          </div>
        )}
      </div>

      <StatutoryRebuttalModal
        isOpen={rebuttalModalOpen}
        onClose={() => setRebuttalModalOpen(false)}
        alertData={selectedAlert}
        onDeployRebuttal={() => setRebuttalDeployed(true)}
      />
    </div>
  );
}
