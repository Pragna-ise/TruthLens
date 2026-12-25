import React from 'react';
import { Volume2, VolumeX, Eye } from 'lucide-react';

export default function CognitiveSplitSimulator({
  report,
  alertData,
  claimTitle: propClaimTitle = "",
  chyronText: propChyronText = "",
  transcriptText: propTranscriptText = "",
  verdict: propVerdict
}) {
  const claimTitle =
    propClaimTitle ||
    report?.video_title ||
    report?.extracted_claims?.[0]?.claim_text ||
    alertData?.incident_title ||
    "Breaking News Broadcast";

  const chyronText =
    propChyronText ||
    report?.extracted_claims?.[0]?.claim_text ||
    report?.video_title ||
    alertData?.incident_title ||
    claimTitle;

  const transcriptText =
    propTranscriptText ||
    report?.extracted_claims?.[0]?.extracted_evidence?.matching_clause ||
    alertData?.public_advisory ||
    "Official records show the ground situation is normal and no emergency order has been issued.";

  const channelName = report?.channel_name || alertData?.originator_channel || "TV Broadcast";
  const location = report?.location || alertData?.location || "Bengaluru Urban";

  const verdict =
    propVerdict ||
    report?.extracted_claims?.[0]?.verdict ||
    alertData?.verdict ||
    (report?.threat_metrics?.threat_level === 'LOW' ? 'TRUE' : 'FALSE');

  const muteViewerPanic =
    report?.muteViewerPanic ??
    (verdict === 'TRUE' ? 18 : 86);

  const audioListenerPanic =
    report?.audioListenerPanic ??
    (verdict === 'TRUE' ? 12 : 24);

  const differencePct = Math.max(4, muteViewerPanic - audioListenerPanic);

  const muteBelief =
    verdict === 'TRUE'
      ? `Watching ${channelName} on mute in ${location}: Reads the screen banner "${chyronText}" and understands it as a normal verified update.`
      : `Watching ${channelName} on mute in ${location}: Sees only the flashing banner "${chyronText}" on screen without hearing the audio and believes an emergency is happening in ${location} right now.`;

  const audioBelief =
    verdict === 'TRUE'
      ? `Listening to ${channelName} audio in ${location}: Hears the spoken details ("${transcriptText}") and confirms it matches official government announcements.`
      : `Listening to ${channelName} audio in ${location}: Hears the spoken clarification ("${transcriptText}") and understands there is no need to panic.`;

  return (
    <div className="card" style={{ padding: '1.5rem', border: '1px solid #1e293b', background: '#0a0e1a' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '1rem', borderBottom: '1px solid #1e293b', paddingBottom: '0.9rem' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', color: '#38bdf8', fontSize: '0.75rem', fontWeight: 700, textTransform: 'uppercase', marginBottom: '0.25rem' }}>
            <Eye size={15} />
            <span>Viewer Impact Comparison &bull; {channelName} ({location})</span>
          </div>
          <h3 style={{ fontSize: '1.25rem', fontWeight: 800, color: '#f8fafc', margin: 0 }}>
            Muted TV Viewer vs. Audio Listener Comparison
          </h3>
          <p style={{ fontSize: '0.84rem', color: '#94a3b8', margin: '0.25rem 0 0 0' }}>
            Active Headline: <strong style={{ color: '#e2e8f0' }}>"{claimTitle}"</strong>
          </p>
        </div>

        <div style={{ background: differencePct > 35 ? 'rgba(239, 68, 68, 0.15)' : 'rgba(16, 185, 129, 0.15)', border: `1px solid ${differencePct > 35 ? '#ef4444' : '#10b981'}`, padding: '0.5rem 1rem', borderRadius: '8px', textAlign: 'right' }}>
          <div style={{ fontSize: '0.7rem', color: '#cbd5e1', fontWeight: 700 }}>
            DIFFERENCE IN PUBLIC PANIC
          </div>
          <div style={{ fontSize: '1.3rem', fontWeight: 800, color: differencePct > 35 ? '#ef4444' : '#10b981' }}>
            {differencePct}% Difference
          </div>
        </div>
      </div>

      {/* Side-by-Side Comparison */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1.25rem' }}>
        {/* Left: Muted TV Viewer */}
        <div style={{ background: '#090d16', border: '1px solid rgba(239, 68, 68, 0.4)', borderRadius: '10px', padding: '1.25rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
            <span style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', fontSize: '0.85rem', fontWeight: 800, color: '#f87171' }}>
              <VolumeX size={16} />
              <span>1. Person Watching Muted TV ({channelName})</span>
            </span>
            <span style={{ fontSize: '0.78rem', fontWeight: 800, color: '#ef4444', background: 'rgba(239,68,68,0.15)', padding: '3px 8px', borderRadius: '4px' }}>
              Panic Level: {muteViewerPanic}%
            </span>
          </div>

          <div style={{ fontSize: '0.8rem', color: '#94a3b8', marginBottom: '0.6rem' }}>
            <strong>What They See on Screen:</strong> "{chyronText}" (TV volume is muted in public places in {location}).
          </div>

          <div style={{ height: '8px', background: '#1e293b', borderRadius: '4px', overflow: 'hidden', marginBottom: '0.85rem' }}>
            <div style={{ width: `${muteViewerPanic}%`, height: '100%', background: 'linear-gradient(90deg, #f59e0b, #ef4444)', transition: 'width 0.3s ease' }} />
          </div>

          <div style={{ background: '#0f172a', padding: '0.85rem', borderRadius: '6px', borderLeft: '3px solid #ef4444', fontSize: '0.85rem', color: '#f8fafc', lineHeight: 1.5 }}>
            <strong>What They Believe:</strong> {muteBelief}
          </div>
        </div>

        {/* Right: Full Audio Listener */}
        <div style={{ background: '#090d16', border: '1px solid rgba(16, 185, 129, 0.4)', borderRadius: '10px', padding: '1.25rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
            <span style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', fontSize: '0.85rem', fontWeight: 800, color: '#34d399' }}>
              <Volume2 size={16} />
              <span>2. Person Listening to Full Audio ({channelName})</span>
            </span>
            <span style={{ fontSize: '0.78rem', fontWeight: 800, color: '#10b981', background: 'rgba(16,185,129,0.15)', padding: '3px 8px', borderRadius: '4px' }}>
              Panic Level: {audioListenerPanic}%
            </span>
          </div>

          <div style={{ fontSize: '0.8rem', color: '#94a3b8', marginBottom: '0.6rem' }}>
            <strong>What They Hear in Audio:</strong> "{transcriptText}"
          </div>

          <div style={{ height: '8px', background: '#1e293b', borderRadius: '4px', overflow: 'hidden', marginBottom: '0.85rem' }}>
            <div style={{ width: `${audioListenerPanic}%`, height: '100%', background: '#10b981', transition: 'width 0.3s ease' }} />
          </div>

          <div style={{ background: '#0f172a', padding: '0.85rem', borderRadius: '6px', borderLeft: '3px solid #10b981', fontSize: '0.85rem', color: '#f8fafc', lineHeight: 1.5 }}>
            <strong>What They Understand:</strong> {audioBelief}
          </div>
        </div>
      </div>
    </div>
  );
}
