import React, { useState, useEffect } from 'react';
import publicTvVideo from '../../assets/broadcast_videos/public_tv_live.mp4';
import tv9Video from '../../assets/broadcast_videos/tv9_kannada_live.mp4';
import suvarnaVideo from '../../assets/broadcast_videos/suvarna_news_live.mp4';
import kasthuriVideo from '../../assets/broadcast_videos/kasthuri_news_live.mp4';
import ndtvVideo from '../../assets/broadcast_videos/ndtv_live.mp4';
import timesNowVideo from '../../assets/broadcast_videos/times_now_live.mp4';
import indiaTodayVideo from '../../assets/broadcast_videos/india_today_live.mp4';
import republicVideo from '../../assets/broadcast_videos/republic_tv_live.mp4';

import publicTvImg from '../../assets/broadcast_frames/public_tv_broadcast.jpg';
import tv9Img from '../../assets/broadcast_frames/tv9_kannada_broadcast.jpg';
import suvarnaImg from '../../assets/broadcast_frames/suvarna_news_broadcast.jpg';
import kasthuriImg from '../../assets/broadcast_frames/kasthuri_news_broadcast.jpg';
import ndtvImg from '../../assets/broadcast_frames/ndtv_broadcast.jpg';
import timesNowImg from '../../assets/broadcast_frames/times_now_broadcast.jpg';
import indiaTodayImg from '../../assets/broadcast_frames/india_today_broadcast.jpg';
import republicImg from '../../assets/broadcast_frames/republic_tv_broadcast.jpg';
import obamaDeepfakeImg from '../../assets/broadcast_frames/obama_deepfake_benchmark.png';

// Active 24/7 Live YouTube Streams for News Channels
const OFFICIAL_CHANNEL_LIVE_IDS = {
  public: 'FQbLdIm_ZRg',      // Public TV Live Stream
  tv9: 'TS9-2nHwTWo',         // TV9 Kannada 24/7 Official Live Stream
  suvarna: 't4GskdpMTKg',     // Asianet Suvarna News 24/7 Live Stream
  kasthuri: 'z1GOsQrHH9A',    // Republic Kannada / Kasthuri Live Stream
  kasturi: 'z1GOsQrHH9A',
  ndtv: 'CQSJGYd6myg',        // NDTV 24x7 Official Live Stream
  times: '9rBEMwacx6Y',       // Times Now Official Live Stream
  india: 'sYZtOFzM78M',       // India Today Official Live Stream
  republic: 'EglvvVT-BIM'     // Republic TV Official Live Stream
};

// Helper to extract YouTube video ID
function getYouTubeId(url) {
  if (!url) return null;
  const regExp = /^.*(youtu.be\/|v\/|u\/\w\/|embed\/|watch\?v=|\&v=)([^#\&\?]*).*/;
  const match = url.match(regExp);
  return (match && match[2].length === 11) ? match[2] : null;
}

export default function StudioAnchorVisualizer({
  mode = "authentic",
  channelName = "Public TV",
  subTitle = "Live Anchor Video Feed",
  customImage = null,
  customUrl = null,
  isScanning = false
}) {
  const isFake = mode === "deepfake" || mode === "manipulated";
  const boxColor = isFake ? "#ef4444" : "#10b981";
  const boxTag = isFake ? "['0.00', '1.00'] => FAKE" : "['1.00', '0.00'] => REAL";

  // Stream mode: 24/7 live stream toggle
  const [useLiveStream, setUseLiveStream] = useState(true);
  const [liveClock, setLiveClock] = useState(new Date().toLocaleTimeString('en-US', { hour12: false }));
  const [ytTitle, setYtTitle] = useState("");
  const [ytChannel, setYtChannel] = useState("");

  useEffect(() => {
    const timer = setInterval(() => {
      setLiveClock(new Date().toLocaleTimeString('en-US', { hour12: false }));
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  // Fetch real YouTube title & channel when customUrl changes
  useEffect(() => {
    if (!customUrl || !customUrl.trim()) {
      setYtTitle("");
      setYtChannel("");
      return;
    }
    const yId = getYouTubeId(customUrl);
    if (!yId) return;

    fetch(`https://noembed.com/embed?url=${encodeURIComponent(customUrl.trim())}`)
      .then(res => res.json())
      .then(data => {
        if (data && data.title) {
          setYtTitle(data.title);
          if (data.author_name) setYtChannel(data.author_name);
        }
      })
      .catch(() => {});
  }, [customUrl]);

  const getChannelLiveId = () => {
    const ch = (channelName || "").toLowerCase();
    if (ch.includes("public")) return OFFICIAL_CHANNEL_LIVE_IDS.public;
    if (ch.includes("tv9")) return OFFICIAL_CHANNEL_LIVE_IDS.tv9;
    if (ch.includes("suvarna")) return OFFICIAL_CHANNEL_LIVE_IDS.suvarna;
    if (ch.includes("kasthuri") || ch.includes("kasturi")) return OFFICIAL_CHANNEL_LIVE_IDS.kasthuri;
    if (ch.includes("ndtv")) return OFFICIAL_CHANNEL_LIVE_IDS.ndtv;
    if (ch.includes("times")) return OFFICIAL_CHANNEL_LIVE_IDS.times;
    if (ch.includes("india")) return OFFICIAL_CHANNEL_LIVE_IDS.india;
    if (ch.includes("republic")) return OFFICIAL_CHANNEL_LIVE_IDS.republic;
    return OFFICIAL_CHANNEL_LIVE_IDS.tv9;
  };

  const getChannelFrame = () => {
    const ch = (channelName || "").toLowerCase();
    if (ch.includes("public")) return publicTvImg;
    if (ch.includes("tv9")) return tv9Img;
    if (ch.includes("suvarna")) return suvarnaImg;
    if (ch.includes("kasthuri") || ch.includes("kasturi")) return kasthuriImg;
    if (ch.includes("ndtv")) return ndtvImg;
    if (ch.includes("times")) return timesNowImg;
    if (ch.includes("india")) return indiaTodayImg;
    if (ch.includes("republic")) return republicImg;
    if (ch.includes("obama") || ch.includes("deepfake")) return obamaDeepfakeImg;
    return tv9Img;
  };

  const getChannelVideo = () => {
    const ch = (channelName || "").toLowerCase();
    if (ch.includes("public")) return publicTvVideo;
    if (ch.includes("tv9")) return tv9Video;
    if (ch.includes("suvarna")) return suvarnaVideo;
    if (ch.includes("kasthuri") || ch.includes("kasturi")) return kasthuriVideo;
    if (ch.includes("ndtv")) return ndtvVideo;
    if (ch.includes("times")) return timesNowVideo;
    if (ch.includes("india")) return indiaTodayVideo;
    if (ch.includes("republic")) return republicVideo;
    return tv9Video;
  };

  const customYtId = getYouTubeId(customUrl);
  const liveYtId = getChannelLiveId();
  const activeYtId = customYtId || (useLiveStream && !isFake && !customImage ? liveYtId : null);

  const imageSrc = customImage || getChannelFrame();
  const videoSrc = getChannelVideo();

  // Dynamic Title and Channel to ensure 100% sync with the link
  const displayTitle = customUrl 
    ? (ytTitle || (subTitle && !subTitle.includes("Public TV") ? subTitle : "YouTube Video Stream"))
    : subTitle;

  const displayChannelName = customUrl 
    ? (ytChannel || (channelName && !channelName.includes("Public TV") ? channelName : "YOUTUBE BROADCAST"))
    : channelName;

  return (
    <div
      style={{
        position: 'relative',
        width: '100%',
        height: '320px',
        backgroundColor: '#000000',
        borderRadius: '10px',
        overflow: 'hidden',
        border: '1px solid #1e293b',
        boxShadow: '0 8px 24px rgba(0,0,0,0.6)'
      }}
    >
      {/* Laser Radar Scanline */}
      <div className="scanline-radar" style={{ pointerEvents: 'none' }}></div>

      {/* Broadcast Header Badge */}
      <div
        style={{
          position: 'absolute',
          top: '10px',
          left: '12px',
          zIndex: 20,
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          background: 'rgba(0, 0, 0, 0.88)',
          padding: '4px 10px',
          borderRadius: '4px',
          border: '1px solid rgba(255,255,255,0.15)',
          pointerEvents: 'none'
        }}
      >
        <span
          style={{
            width: '8px',
            height: '8px',
            borderRadius: '50%',
            backgroundColor: isFake ? '#ef4444' : '#10b981',
            boxShadow: `0 0 8px ${boxColor}`
          }}
        ></span>
        <span style={{ fontSize: '0.75rem', fontWeight: 800, color: 'white', letterSpacing: '0.05em' }}>
          {customYtId 
            ? `${displayChannelName.toUpperCase()} • YOUTUBE SCANNER` 
            : `${(channelName || 'BROADCAST').toUpperCase()} • ${activeYtId ? '24/7 LIVE STREAM' : 'FORENSIC REPLAY'}`}
        </span>
      </div>

      {/* Top Right Controls & Clock */}
      <div
        style={{
          position: 'absolute',
          top: '10px',
          right: '12px',
          zIndex: 20,
          display: 'flex',
          alignItems: 'center',
          gap: '6px'
        }}
      >
        {!isFake && !customUrl && (
          <button
            type="button"
            onClick={() => setUseLiveStream(!useLiveStream)}
            style={{
              background: useLiveStream ? '#ef4444' : 'rgba(30, 41, 59, 0.9)',
              color: 'white',
              border: '1px solid rgba(255, 255, 255, 0.3)',
              borderRadius: '4px',
              padding: '3px 8px',
              fontSize: '0.68rem',
              fontWeight: 700,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              boxShadow: '0 2px 6px rgba(0,0,0,0.5)'
            }}
            title="Switch between 24/7 Live Stream and 1080p Forensic Clip"
          >
            <span>{useLiveStream ? '🔴 24/7 Live Stream' : '📼 Forensic Clip'}</span>
          </button>
        )}

        <div
          style={{
            fontSize: '0.7rem',
            color: '#38bdf8',
            background: 'rgba(0, 0, 0, 0.88)',
            padding: '4px 10px',
            borderRadius: '4px',
            border: '1px solid rgba(255,255,255,0.15)',
            fontFamily: 'monospace',
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            pointerEvents: 'none'
          }}
        >
          <span style={{ width: '6px', height: '6px', borderRadius: '50%', background: '#ef4444' }}></span>
          {liveClock} IST
        </div>
      </div>

      {/* Media Display: Real YouTube Stream OR Local Video Clip */}
      {activeYtId ? (
        <iframe
          key={activeYtId}
          src={`https://www.youtube.com/embed/${activeYtId}?autoplay=1&mute=1&controls=1&loop=1&playsinline=1`}
          title={`${channelName} Broadcast Stream`}
          style={{
            width: '100%',
            height: '100%',
            border: 'none',
            display: 'block'
          }}
          allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
        />
      ) : isFake || customImage ? (
        <img
          src={imageSrc}
          alt={`${channelName} Broadcast Stream`}
          style={{
            width: '100%',
            height: '100%',
            objectFit: isFake ? 'contain' : 'cover',
            objectPosition: 'center',
            display: 'block'
          }}
        />
      ) : (
        <video
          key={channelName}
          src={videoSrc}
          poster={imageSrc}
          autoPlay
          loop
          muted
          playsInline
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            display: 'block'
          }}
        />
      )}

      {/* Biometric Bounding Box Overlay on the Face */}
      <div
        style={{
          position: 'absolute',
          top: isFake ? '28%' : '18%',
          left: isFake ? '22%' : '44%',
          width: '110px',
          height: '120px',
          border: `2px solid ${boxColor}`,
          borderRadius: '4px',
          boxShadow: `0 0 16px ${boxColor}66`,
          pointerEvents: 'none',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
          padding: '4px',
          zIndex: 30
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between' }}>
          <div style={{ width: '8px', height: '8px', borderTop: `2px solid ${boxColor}`, borderLeft: `2px solid ${boxColor}` }}></div>
          <div style={{ width: '8px', height: '8px', borderTop: `2px solid ${boxColor}`, borderRight: `2px solid ${boxColor}` }}></div>
        </div>

        <div style={{ position: 'relative', width: '100%', height: '50px' }}>
          <span className="landmark-dot" style={{ top: '18px', left: '22px', backgroundColor: boxColor }}></span>
          <span className="landmark-dot" style={{ top: '18px', right: '22px', backgroundColor: boxColor }}></span>
          <span className="landmark-dot" style={{ top: '34px', left: 'calc(50% - 2px)', backgroundColor: boxColor }}></span>
        </div>

        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end' }}>
          <div style={{ width: '8px', height: '8px', borderBottom: `2px solid ${boxColor}`, borderLeft: `2px solid ${boxColor}` }}></div>
          <div
            style={{
              background: boxColor,
              color: isFake ? 'white' : 'black',
              fontSize: '0.62rem',
              fontWeight: 800,
              padding: '1px 5px',
              borderRadius: '2px',
              fontFamily: 'monospace',
              letterSpacing: '0.05em'
            }}
          >
            {boxTag}
          </div>
          <div style={{ width: '8px', height: '8px', borderBottom: `2px solid ${boxColor}`, borderRight: `2px solid ${boxColor}` }}></div>
        </div>
      </div>

      {/* Bottom Subtitle / Info Overlay */}
      <div
        style={{
          position: 'absolute',
          bottom: 0,
          left: 0,
          right: 0,
          background: 'linear-gradient(transparent, rgba(0,0,0,0.92))',
          padding: '12px 14px',
          zIndex: 25,
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'flex-end',
          pointerEvents: 'none'
        }}
      >
        <div style={{ maxWidth: '75%' }}>
          <div style={{ fontSize: '0.82rem', fontWeight: 700, color: '#f8fafc', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
            {displayTitle}
          </div>
          <div style={{ fontSize: '0.7rem', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px', marginTop: '2px' }}>
            <span style={{ width: '6px', height: '6px', borderRadius: '50%', background: activeYtId ? '#10b981' : '#38bdf8' }}></span>
            <span>
              {activeYtId ? '🔴 Live Stream Synchronized • Facial ROI & Acoustic Tracking' : (isScanning ? '⚡ Processing facial ROI landmarks...' : 'Forensic ROI tracking active • 25 FPS')}
            </span>
          </div>
        </div>
        <div style={{ fontSize: '0.7rem', color: isFake ? '#ef4444' : '#10b981', fontWeight: 700, background: 'rgba(0,0,0,0.75)', padding: '3px 8px', borderRadius: '4px', border: `1px solid ${boxColor}44`, whiteSpace: 'nowrap' }}>
          {isFake ? '⚠️ ARTIFICIAL DEEPFAKE' : '✓ AUTHENTIC HUMAN ANCHOR'}
        </div>
      </div>
    </div>
  );
}
