import React, { useState } from 'react';
import { Search, CheckCircle2 } from 'lucide-react';
import {
  getManualNewsState,
  saveManualNewsState,
  generateSmartOfficialTruth
} from '../../utils/customNewsStore';

export default function ManualNewsInputBar({ onUpdate }) {
  const initial = getManualNewsState();
  const [headline, setHeadline] = useState(initial.headline);
  const [spokenText, setSpokenText] = useState(initial.spokenText);
  const [channelName, setChannelName] = useState(initial.channelName);
  const [location, setLocation] = useState(initial.location);
  const [spokenManuallyEdited, setSpokenManuallyEdited] = useState(false);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [statusMessage, setStatusMessage] = useState('');

  const executeAnalyze = (nextValues) => {
    setIsAnalyzing(true);
    const updated = saveManualNewsState(nextValues);
    setHeadline(updated.headline);
    setSpokenText(updated.spokenText);
    setChannelName(updated.channelName);
    setLocation(updated.location);
    setSpokenManuallyEdited(false);

    if (onUpdate) {
      onUpdate({ ...updated });
    }

    setTimeout(() => {
      setIsAnalyzing(false);
      setStatusMessage(
        `Results Updated (#${updated.runCount}) for "${updated.headline.slice(0, 42)}${updated.headline.length > 42 ? '...' : ''}" on ${updated.channelName}`
      );
    }, 150);
  };

  const handleSubmit = (e) => {
    if (e && e.preventDefault) e.preventDefault();
    const cleanHeadline = headline.trim() || 'Breaking News Broadcast Claim';
    const cleanLocation = location.trim() || 'Bengaluru Urban';
    const nextSpoken = spokenManuallyEdited && spokenText.trim()
      ? spokenText.trim()
      : generateSmartOfficialTruth(cleanHeadline, channelName, cleanLocation);

    executeAnalyze({
      headline: cleanHeadline,
      spokenText: nextSpoken,
      spokenManuallyEdited,
      channelName,
      location: cleanLocation
    });
  };

  const handleSampleFill = (sampleType) => {
    let next;
    if (sampleType === 'flood') {
      next = {
        headline: 'Kabini Dam emergency flood water released at midnight flooding villages',
        spokenText: 'State Disaster Monitoring Centre (KSNDMC) confirmed reservoir outflow in Mysuru / Kabini Basin is stable at 15,000 cusecs and there is no flood threat.',
        spokenManuallyEdited: true,
        channelName: 'TV9 Kannada',
        location: 'Mysuru / Kabini Basin'
      };
    } else if (sampleType === 'curfew') {
      next = {
        headline: 'Curfew imposed in Central Bengaluru after protest near Town Hall',
        spokenText: 'Bengaluru Urban Police Control Room confirmed traffic is normal and no curfew or Section 144 order has been declared.',
        spokenManuallyEdited: true,
        channelName: 'Republic TV',
        location: 'Bengaluru Urban'
      };
    } else {
      next = {
        headline: 'Government confirms 5kg monthly free food grain distribution continues',
        spokenText: 'Press Information Bureau (PIB) and Food Ministry records officially verify monthly grain distribution continues for all eligible families.',
        spokenManuallyEdited: true,
        channelName: 'NDTV 24x7',
        location: 'Karnataka / India'
      };
    }
    executeAnalyze(next);
  };

  return (
    <div className="card" style={{ padding: '1.25rem', marginBottom: '1.5rem', border: '1px solid #334155', background: '#0a0e1a' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.85rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
          <span style={{ fontSize: '0.85rem', fontWeight: 800, color: '#38bdf8' }}>
            Enter Any News Headline Manually to Test
          </span>
          {statusMessage && (
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.35rem', fontSize: '0.75rem', fontWeight: 700, color: '#10b981', background: 'rgba(16, 185, 129, 0.14)', border: '1px solid rgba(16, 185, 129, 0.45)', padding: '3px 9px', borderRadius: '4px' }}>
              <CheckCircle2 size={13} />
              <span>{statusMessage}</span>
            </span>
          )}
        </div>

        <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap' }}>
          <button
            type="button"
            onClick={() => handleSampleFill('curfew')}
            style={{ background: '#1e293b', color: '#cbd5e1', border: '1px solid #334155', borderRadius: '4px', padding: '3px 8px', fontSize: '0.72rem', cursor: 'pointer' }}
          >
            Sample 1: Curfew Rumour
          </button>
          <button
            type="button"
            onClick={() => handleSampleFill('flood')}
            style={{ background: '#1e293b', color: '#cbd5e1', border: '1px solid #334155', borderRadius: '4px', padding: '3px 8px', fontSize: '0.72rem', cursor: 'pointer' }}
          >
            Sample 2: Flood Rumour
          </button>
          <button
            type="button"
            onClick={() => handleSampleFill('safe')}
            style={{ background: '#1e293b', color: '#cbd5e1', border: '1px solid #334155', borderRadius: '4px', padding: '3px 8px', fontSize: '0.72rem', cursor: 'pointer' }}
          >
            Sample 3: Verified News
          </button>
        </div>
      </div>

      <form onSubmit={handleSubmit}>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '0.85rem', marginBottom: '0.85rem' }}>
          <div>
            <label style={{ display: 'block', fontSize: '0.74rem', fontWeight: 700, color: '#94a3b8', marginBottom: '0.3rem' }}>
              TV Screen Banner / News Headline
            </label>
            <input
              type="text"
              value={headline}
              onChange={(e) => {
                setHeadline(e.target.value);
                setSpokenManuallyEdited(false);
              }}
              placeholder="Type any breaking news headline or rumour..."
              style={{ width: '100%', background: '#090d16', border: '1px solid #334155', borderRadius: '6px', padding: '0.55rem 0.75rem', color: '#f8fafc', fontSize: '0.85rem' }}
            />
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '0.74rem', fontWeight: 700, color: '#94a3b8', marginBottom: '0.3rem' }}>
              Spoken Audio Details / Official Truth (Auto-updates or type custom)
            </label>
            <input
              type="text"
              value={spokenText}
              onChange={(e) => {
                setSpokenText(e.target.value);
                setSpokenManuallyEdited(true);
              }}
              placeholder="What was spoken in audio or official truth..."
              style={{ width: '100%', background: '#090d16', border: '1px solid #334155', borderRadius: '6px', padding: '0.55rem 0.75rem', color: '#f8fafc', fontSize: '0.85rem' }}
            />
          </div>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr auto', gap: '0.85rem', alignItems: 'end' }}>
          <div>
            <label style={{ display: 'block', fontSize: '0.74rem', fontWeight: 700, color: '#94a3b8', marginBottom: '0.3rem' }}>
              TV Channel Name
            </label>
            <select
              value={channelName}
              onChange={(e) => {
                setChannelName(e.target.value);
                setSpokenManuallyEdited(false);
              }}
              style={{ width: '100%', background: '#090d16', border: '1px solid #334155', borderRadius: '6px', padding: '0.55rem 0.75rem', color: '#f8fafc', fontSize: '0.85rem' }}
            >
              <option value="TV9 Kannada">TV9 Kannada</option>
              <option value="Public TV">Public TV</option>
              <option value="Suvarna News">Suvarna News</option>
              <option value="Kasthuri News">Kasthuri News</option>
              <option value="Republic TV">Republic TV</option>
              <option value="Times Now">Times Now</option>
              <option value="India Today">India Today</option>
              <option value="NDTV 24x7">NDTV 24x7</option>
            </select>
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '0.74rem', fontWeight: 700, color: '#94a3b8', marginBottom: '0.3rem' }}>
              Location / City
            </label>
            <input
              type="text"
              value={location}
              onChange={(e) => {
                setLocation(e.target.value);
                setSpokenManuallyEdited(false);
              }}
              placeholder="e.g. Bengaluru Urban"
              style={{ width: '100%', background: '#090d16', border: '1px solid #334155', borderRadius: '6px', padding: '0.55rem 0.75rem', color: '#f8fafc', fontSize: '0.85rem' }}
            />
          </div>

          <button
            type="submit"
            onClick={handleSubmit}
            className="btn-primary"
            style={{
              height: '38px',
              padding: '0 1.25rem',
              fontSize: '0.84rem',
              fontWeight: 700,
              background: isAnalyzing ? '#10b981' : undefined,
              transition: 'all 0.15s ease'
            }}
          >
            <Search size={15} />
            <span>{isAnalyzing ? 'Updating...' : 'Analyze & Update Results'}</span>
          </button>
        </div>
      </form>
    </div>
  );
}
