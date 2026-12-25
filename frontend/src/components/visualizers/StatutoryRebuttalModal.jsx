import React, { useState, useEffect } from 'react';
import {
  ShieldCheck,
  Volume2,
  VolumeX,
  Download,
  CheckCircle2,
  X
} from 'lucide-react';

export default function StatutoryRebuttalModal({
  isOpen,
  onClose,
  inlineMode = false,
  report,
  alertData,
  claimTitle: propClaimTitle,
  channelName: propChannelName,
  verdict: propVerdict,
  authorityName: propAuthorityName,
  officialClause: propOfficialClause,
  location: propLocation,
  onDeployRebuttal
}) {
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [speakingLang, setSpeakingLang] = useState(null);
  const [deployed, setDeployed] = useState(false);
  const [waveBars, setWaveBars] = useState([25, 60, 45, 80, 35, 90, 50, 70, 40, 85, 55, 65]);

  const claimTitle =
    propClaimTitle ||
    report?.video_title ||
    report?.extracted_claims?.[0]?.claim_text ||
    alertData?.incident_title ||
    "Unverified Broadcast Claim";

  const channelName =
    propChannelName ||
    report?.channel_name ||
    alertData?.originator_channel ||
    "Broadcast Network";

  const verdict =
    propVerdict ||
    report?.extracted_claims?.[0]?.verdict ||
    alertData?.verdict ||
    "FALSE";

  const authorityName =
    propAuthorityName ||
    report?.extracted_claims?.[0]?.extracted_evidence?.source_name ||
    "Press Information Bureau (PIB) & State Police Control Room";

  const officialClause =
    propOfficialClause ||
    report?.extracted_claims?.[0]?.extracted_evidence?.matching_clause ||
    alertData?.public_advisory ||
    "Official records confirm no emergency order has been issued and the situation is completely normal.";

  const location =
    propLocation ||
    report?.location ||
    alertData?.location ||
    "Bengaluru Urban";

  const todayDate = new Date().toISOString().split('T')[0];
  const docketId = report?.extracted_claims?.[0]?.extracted_evidence?.source_id || `OFFICIAL-NOTICE-${todayDate.replace(/-/g, '')}-8842`;

  // Dynamically include the user's exact headline, channelName, location, and officialClause (spokenText)
  const rebuttalEn =
    verdict === 'TRUE'
      ? `OFFICIAL VERIFICATION NOTICE (${location}): ${authorityName} confirms that the broadcast report "${claimTitle}" aired on ${channelName} is verified and accurate. Official Record: ${officialClause}`
      : `OFFICIAL PUBLIC CLARIFICATION (${location}): ${authorityName} has checked the broadcast headline "${claimTitle}" aired on ${channelName} (Status: ${verdict}). Official Fact for ${location}: ${officialClause} Citizens in ${location} are requested not to panic or forward unverified messages.`;

  const rebuttalKn =
    verdict === 'TRUE'
      ? `ಅಧಿಕೃತ ದೃಢೀಕರಣ ಪ್ರಕಟಣೆ (${location}): ${channelName} ವಾಹಿನಿಯಲ್ಲಿ ಪ್ರಸಾರವಾದ '${claimTitle}' ಸುದ್ದಿಯು ಅಧಿಕೃತ ಸರ್ಕಾರಿ ದಾಖಲೆಗಳ ಪ್ರಕಾರ ಸತ್ಯವಾಗಿದೆ. ಅಧಿಕೃತ ವಿವರ: ${officialClause}`
      : `ಅಧಿಕೃತ ಸರ್ಕಾರಿ ಮತ್ತು ಪೊಲೀಸ್ ಸ್ಪಷ್ಟೀಕರಣ (${location}): ${channelName} ವಾಹಿನಿಯಲ್ಲಿ ಪ್ರಸಾರವಾದ '${claimTitle}' ಸುದ್ದಿಯು ದಾರಿತಪ್ಪಿಸುವಂತಿದೆ (ಫಲಿತಾಂಶ: ${verdict}). ಅಧಿಕೃತ ಮಾಹಿತಿ: ${officialClause} ${location} ಸಾರ್ವಜನಿಕರು ಆತಂಕಪಡಬಾರದು ಮತ್ತು ವದಂತಿಗಳನ್ನು ಹರಡಬಾರದು ಎಂದು ಕೋರಲಾಗಿದೆ.`;

  useEffect(() => {
    setDeployed(false);
  }, [claimTitle, channelName, location, officialClause]);

  useEffect(() => {
    if (!isSpeaking) return;
    const interval = setInterval(() => {
      setWaveBars(prev => prev.map(() => Math.floor(Math.random() * 75) + 20));
    }, 150);
    return () => clearInterval(interval);
  }, [isSpeaking]);

  useEffect(() => {
    return () => {
      if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  if (!inlineMode && !isOpen) return null;

  const handleSpeak = (lang) => {
    if (!('speechSynthesis' in window)) {
      alert("Speech Synthesis is not supported in this browser.");
      return;
    }
    window.speechSynthesis.cancel();

    const textToSpeak = lang === 'kn' ? rebuttalKn : rebuttalEn;
    const utterance = new SpeechSynthesisUtterance(textToSpeak);
    const voices = window.speechSynthesis.getVoices();

    if (lang === 'kn') {
      utterance.lang = 'kn-IN';
      const knVoice = voices.find(v => v.lang.includes('kn') || v.name.toLowerCase().includes('kannada'));
      const inVoice = voices.find(v => v.lang.includes('IN'));
      if (knVoice) utterance.voice = knVoice;
      else if (inVoice) utterance.voice = inVoice;
      utterance.rate = 0.95;
    } else {
      utterance.lang = 'en-IN';
      const enInVoice = voices.find(v => v.lang === 'en-IN' || v.lang.startsWith('en'));
      if (enInVoice) utterance.voice = enInVoice;
      utterance.rate = 1.0;
    }

    utterance.onstart = () => {
      setIsSpeaking(true);
      setSpeakingLang(lang);
    };
    utterance.onend = () => {
      setIsSpeaking(false);
      setSpeakingLang(null);
    };
    utterance.onerror = () => {
      setIsSpeaking(false);
      setSpeakingLang(null);
    };

    setIsSpeaking(true);
    setSpeakingLang(lang);
    window.speechSynthesis.speak(utterance);
  };

  const handleStopSpeech = () => {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setIsSpeaking(false);
    setSpeakingLang(null);
  };

  const handleDownloadBulletin = () => {
    const content = `====================================================================
OFFICIAL PUBLIC CLARIFICATION NOTICE (ENGLISH & KANNADA)
====================================================================
Notice ID        : ${docketId}
Date             : ${todayDate}
Channel Checked  : ${channelName}
Location         : ${location}
News Claim       : ${claimTitle}
Verification     : ${verdict}
Verified By      : ${authorityName}

--------------------------------------------------------------------
1. ENGLISH CLARIFICATION NOTICE
--------------------------------------------------------------------
${rebuttalEn}

--------------------------------------------------------------------
2. KANNADA CLARIFICATION NOTICE (ಕನ್ನಡ ಸ್ಪಷ್ಟೀಕರಣ)
--------------------------------------------------------------------
${rebuttalKn}

--------------------------------------------------------------------
3. OFFICIAL GOVERNMENT RECORD
--------------------------------------------------------------------
${officialClause}
====================================================================
`;
    const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${docketId}_Official_Notice.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDeploy = () => {
    setDeployed(true);
    if (onDeployRebuttal) {
      onDeployRebuttal();
    }
  };

  const cardContent = (
    <div style={{
      background: '#0a0e1a',
      border: '1px solid #10b981',
      borderRadius: '12px',
      maxWidth: inlineMode ? '100%' : '860px',
      width: '100%',
      padding: '1.5rem',
      position: 'relative'
    }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', borderBottom: '1px solid #1e293b', paddingBottom: '1rem', marginBottom: '1.25rem' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: '#10b981', fontSize: '0.76rem', fontWeight: 700, textTransform: 'uppercase', marginBottom: '0.25rem' }}>
            <ShieldCheck size={16} />
            <span>Official Public Clarification &bull; {channelName} ({location})</span>
          </div>
          <h2 style={{ fontSize: '1.3rem', fontWeight: 800, color: '#f8fafc', margin: 0 }}>
            English &amp; Kannada Official Clarification Notice
          </h2>
        </div>

        {!inlineMode && onClose && (
          <button
            onClick={() => {
              handleStopSpeech();
              onClose();
            }}
            style={{ background: '#1e293b', border: '1px solid #334155', color: '#cbd5e1', borderRadius: '6px', padding: '0.35rem', cursor: 'pointer' }}
          >
            <X size={18} />
          </button>
        )}
      </div>

      {/* Metadata Bar */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))', gap: '0.75rem', background: '#0f172a', padding: '0.85rem', borderRadius: '8px', border: '1px solid #1e293b', marginBottom: '1.25rem', fontSize: '0.78rem' }}>
        <div>
          <span style={{ color: '#64748b', display: 'block', fontSize: '0.68rem', fontWeight: 700 }}>NOTICE ID</span>
          <strong style={{ color: '#38bdf8', fontFamily: 'monospace' }}>{docketId}</strong>
        </div>
        <div>
          <span style={{ color: '#64748b', display: 'block', fontSize: '0.68rem', fontWeight: 700 }}>CHANNEL CHECKED</span>
          <strong style={{ color: '#f8fafc' }}>{channelName}</strong>
        </div>
        <div>
          <span style={{ color: '#64748b', display: 'block', fontSize: '0.68rem', fontWeight: 700 }}>STATUS</span>
          <strong style={{ color: verdict === 'TRUE' ? '#10b981' : '#ef4444' }}>{verdict}</strong>
        </div>
        <div>
          <span style={{ color: '#64748b', display: 'block', fontSize: '0.68rem', fontWeight: 700 }}>LOCATION</span>
          <strong style={{ color: '#fbbf24' }}>{location}</strong>
        </div>
      </div>

      {/* English & Kannada Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '1rem', marginBottom: '1.25rem' }}>
        {/* English Notice */}
        <div style={{ background: '#090d16', border: '1px solid #1e3a8a', borderRadius: '8px', padding: '1.1rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem', flexWrap: 'wrap', gap: '0.5rem' }}>
            <span style={{ fontSize: '0.74rem', fontWeight: 800, color: '#60a5fa', textTransform: 'uppercase', background: 'rgba(59, 130, 246, 0.15)', padding: '3px 8px', borderRadius: '4px' }}>
              English Clarification Notice
            </span>
            <button
              type="button"
              onClick={() => isSpeaking && speakingLang === 'en' ? handleStopSpeech() : handleSpeak('en')}
              style={{
                background: isSpeaking && speakingLang === 'en' ? '#ef4444' : '#2563eb',
                color: 'white',
                border: 'none',
                borderRadius: '5px',
                padding: '0.4rem 0.8rem',
                fontSize: '0.76rem',
                fontWeight: 700,
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '0.4rem'
              }}
            >
              {isSpeaking && speakingLang === 'en' ? <VolumeX size={14} /> : <Volume2 size={14} />}
              <span>{isSpeaking && speakingLang === 'en' ? 'Stop Voice' : 'Read Aloud in English'}</span>
            </button>
          </div>
          <p style={{ fontSize: '0.88rem', color: '#e2e8f0', lineHeight: 1.6, margin: 0 }}>
            {rebuttalEn}
          </p>
        </div>

        {/* Kannada Notice */}
        <div style={{ background: '#090d16', border: '1px solid rgba(245, 158, 11, 0.45)', borderRadius: '8px', padding: '1.1rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem', flexWrap: 'wrap', gap: '0.5rem' }}>
            <span style={{ fontSize: '0.74rem', fontWeight: 800, color: '#fbbf24', textTransform: 'uppercase', background: 'rgba(245, 158, 11, 0.15)', padding: '3px 8px', borderRadius: '4px' }}>
              Kannada Clarification Notice (ಕನ್ನಡ)
            </span>
            <button
              type="button"
              onClick={() => isSpeaking && speakingLang === 'kn' ? handleStopSpeech() : handleSpeak('kn')}
              style={{
                background: isSpeaking && speakingLang === 'kn' ? '#ef4444' : '#d97706',
                color: 'white',
                border: 'none',
                borderRadius: '5px',
                padding: '0.4rem 0.8rem',
                fontSize: '0.76rem',
                fontWeight: 700,
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '0.4rem'
              }}
            >
              {isSpeaking && speakingLang === 'kn' ? <VolumeX size={14} /> : <Volume2 size={14} />}
              <span>{isSpeaking && speakingLang === 'kn' ? 'Stop Voice' : 'Read Aloud in Kannada'}</span>
            </button>
          </div>
          <p style={{ fontSize: '0.88rem', color: '#f8fafc', lineHeight: 1.65, margin: 0 }}>
            {rebuttalKn}
          </p>
        </div>
      </div>

      {/* Live Voice Playing Indicator */}
      {isSpeaking && (
        <div style={{ background: 'rgba(16, 185, 129, 0.08)', border: '1px solid rgba(16, 185, 129, 0.4)', borderRadius: '8px', padding: '0.75rem 1rem', marginBottom: '1.25rem', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
            <span className="pulse-dot" />
            <span style={{ fontSize: '0.8rem', fontWeight: 700, color: '#10b981' }}>
              Speaking Official Clarification ({speakingLang === 'kn' ? 'Kannada Voice' : 'English Voice'})...
            </span>
          </div>
          <div style={{ display: 'flex', alignItems: 'flex-end', gap: '3px', height: '24px' }}>
            {waveBars.map((h, i) => (
              <div
                key={i}
                style={{
                  width: '4px',
                  height: `${h}%`,
                  background: '#10b981',
                  borderRadius: '2px',
                  transition: 'height 0.12s ease'
                }}
              />
            ))}
          </div>
        </div>
      )}

      {/* Action Buttons */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem', paddingTop: '0.85rem', borderTop: '1px solid #1e293b' }}>
        <button
          type="button"
          onClick={handleDownloadBulletin}
          className="btn-secondary"
          style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', fontSize: '0.82rem' }}
        >
          <Download size={15} />
          <span>Download Clarification Notice (.TXT)</span>
        </button>

        <button
          type="button"
          onClick={handleDeploy}
          className="btn-primary"
          style={{
            background: deployed ? '#059669' : '#10b981',
            color: '#022c22',
            fontWeight: 800,
            fontSize: '0.82rem',
            display: 'flex',
            alignItems: 'center',
            gap: '0.45rem'
          }}
        >
          <CheckCircle2 size={16} />
          <span>{deployed ? 'Official Clarification Published' : 'Publish Official Clarification Notice'}</span>
        </button>
      </div>
    </div>
  );

  if (inlineMode) {
    return cardContent;
  }

  return (
    <div style={{
      position: 'fixed',
      inset: 0,
      backgroundColor: 'rgba(2, 6, 23, 0.85)',
      backdropFilter: 'blur(6px)',
      zIndex: 9999,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '1.25rem',
      overflowY: 'auto'
    }}>
      {cardContent}
    </div>
  );
}
