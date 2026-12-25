import React from 'react';

export default function FilterBar({
  events,
  channels,
  selectedEvent,
  setSelectedEvent,
  selectedChannel,
  setSelectedChannel,
  selectedLanguage,
  setSelectedLanguage
}) {
  return (
    <div className="panel" style={{ marginBottom: '1.5rem', padding: '1rem 1.5rem' }}>
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        flexWrap: 'wrap',
        gap: '1rem'
      }}>
        {/* Story Selector */}
        <div style={{ flex: '1 1 240px' }}>
          <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: '600', color: 'var(--text-secondary)', marginBottom: '0.35rem' }}>
            SELECT NEWS EVENT / STORY
          </label>
          <select
            className="input-field"
            value={selectedEvent}
            onChange={(e) => setSelectedEvent(e.target.value)}
          >
            <option value="all">🌐 All Tracked Events (10 Stories)</option>
            {events.map((ev) => (
              <option key={ev.event_id || ev.event_name} value={ev.event_name}>
                {ev.event_name} ({ev.clip_count} clips)
              </option>
            ))}
          </select>
        </div>

        {/* Channel Selector */}
        <div style={{ flex: '1 1 200px' }}>
          <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: '600', color: 'var(--text-secondary)', marginBottom: '0.35rem' }}>
            SELECT BROADCAST CHANNEL
          </label>
          <select
            className="input-field"
            value={selectedChannel}
            onChange={(e) => setSelectedChannel(e.target.value)}
          >
            <option value="all">📺 All 8 Broadcast Channels</option>
            {channels.map((ch) => (
              <option key={ch.channel_id} value={ch.channel_name}>
                {ch.channel_name.toUpperCase()} ({ch.language.toUpperCase()})
              </option>
            ))}
          </select>
        </div>

        {/* Language Filter */}
        <div style={{ flex: '0 1 180px' }}>
          <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: '600', color: 'var(--text-secondary)', marginBottom: '0.35rem' }}>
            LANGUAGE FILTER
          </label>
          <div style={{ display: 'flex', gap: '0.35rem' }}>
            {['all', 'en', 'kn'].map((lang) => (
              <button
                key={lang}
                className={`btn btn-outline ${selectedLanguage === lang ? 'btn-active' : ''}`}
                style={{ padding: '0.45rem 0.75rem', fontSize: '0.75rem', flex: 1 }}
                onClick={() => setSelectedLanguage(lang)}
              >
                {lang === 'all' ? 'All' : lang === 'en' ? 'English' : 'Kannada'}
              </button>
            ))}
          </div>
        </div>

        {/* Reset Button */}
        <div style={{ alignSelf: 'flex-end' }}>
          <button
            className="btn btn-outline"
            style={{ padding: '0.55rem 1rem', fontSize: '0.8rem' }}
            onClick={() => {
              setSelectedEvent('all');
              setSelectedChannel('all');
              setSelectedLanguage('all');
            }}
          >
            Reset Filters
          </button>
        </div>
      </div>
    </div>
  );
}
