import React, { useEffect, useRef, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import { Film, Maximize2, Pause, Play, Volume2, VolumeX } from 'lucide-react';

/**
 * TruthLens 2.8 Consistent 22-Category Emotion Taxonomy Visual Tokens
 * (Always paired with explicit text labels — never colour alone!)
 */
export const EMOTION_22_LIST = [
  'Joy', 'Sadness', 'Anger', 'Fear', 'Disgust', 'Surprise', 'Neutral',
  'Hope', 'Anxiety', 'Frustration', 'Sympathy', 'Compassion', 'Empathy',
  'Trust', 'Pride', 'Guilt', 'Shame', 'Confusion', 'Curiosity', 'Relief',
  'Nostalgia', 'Determination',
];

export const EMOTION_22_COLORS = {
  Joy: '#10b981',
  Happiness: '#10b981',
  Sadness: '#3b82f6',
  Anger: '#ef4444',
  Fear: '#f59e0b',
  Disgust: '#ec4899',
  Surprise: '#8b5cf6',
  Neutral: '#64748b',
  Hope: '#22c55e',
  Anxiety: '#fb923c',
  Frustration: '#f97316',
  Sympathy: '#38bdf8',
  Compassion: '#14b8a6',
  Empathy: '#06b6d4',
  Trust: '#0ea5e9',
  Pride: '#eab308',
  Guilt: '#a855f7',
  Shame: '#d946ef',
  Confusion: '#94a3b8',
  Curiosity: '#6366f1',
  Relief: '#34d399',
  Nostalgia: '#c084fc',
  Determination: '#2563eb',
  UNAVAILABLE: '#475569',
};

export function getEmotionColor(name) {
  return EMOTION_22_COLORS[name] || '#64748b';
}

export function AnimatedCard({ children, delay = 0, className = 'tl-card', style = {}, ...rest }) {
  const reduced = useReducedMotion();
  return (
    <motion.div
      className={className}
      style={style}
      initial={reduced ? false : { opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: reduced ? 0 : 0.24, delay: reduced ? 0 : Math.min(delay, 0.36), ease: 'easeOut' }}
      {...rest}
    >
      {children}
    </motion.div>
  );
}

/**
 * Subtle CSS 3D perspective card with restrained mouse-driven depth tilt.
 * Automatically disables 3D tilt when `prefers-reduced-motion: reduce` is enabled.
 */
export function Tilt3DCard({ children, delay = 0, className = 'tl-card', style = {}, maxTilt = 4, ...rest }) {
  const reduced = useReducedMotion();
  const [tilt, setTilt] = useState({ rx: 0, ry: 0 });

  const handleMove = (e) => {
    if (reduced) return;
    const rect = e.currentTarget.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const px = (e.clientX - rect.left) / rect.width - 0.5;
    const py = (e.clientY - rect.top) / rect.height - 0.5;
    setTilt({ rx: Number((-py * maxTilt * 2).toFixed(2)), ry: Number((px * maxTilt * 2).toFixed(2)) });
  };

  return (
    <div style={{ perspective: '1000px' }}>
      <motion.div
        className={className}
        style={{
          transformStyle: 'preserve-3d',
          willChange: reduced ? 'auto' : 'transform',
          ...style,
        }}
        initial={reduced ? false : { opacity: 0, y: 14, rotateX: 3 }}
        animate={{ opacity: 1, y: 0, rotateX: reduced ? 0 : tilt.rx, rotateY: reduced ? 0 : tilt.ry }}
        transition={{ duration: reduced ? 0 : 0.26, delay: reduced ? 0 : Math.min(delay, 0.35), ease: 'easeOut' }}
        onMouseMove={handleMove}
        onMouseLeave={() => setTilt({ rx: 0, ry: 0 })}
        {...rest}
      >
        {children}
      </motion.div>
    </div>
  );
}

/**
 * Lightweight ambient data-particle canvas background (capped at 32 particles).
 * Respects `prefers-reduced-motion` and cleans up animation frames cleanly on unmount.
 */
export function AmbientDataField({ particleCount = 28 }) {
  const canvasRef = useRef(null);
  const reduced = useReducedMotion();

  useEffect(() => {
    if (reduced) return undefined;
    const canvas = canvasRef.current;
    if (!canvas) return undefined;
    const ctx = canvas.getContext('2d');
    if (!ctx) return undefined;

    let rafId = 0;
    const count = Math.min(36, Math.max(12, particleCount));
    const particles = Array.from({ length: count }, (_, idx) => ({
      x: (idx * 73) % 800,
      y: (idx * 41) % 260,
      vx: ((idx % 5) - 2) * 0.16 + 0.12,
      vy: ((idx % 3) - 1) * 0.12,
      r: 1.4 + (idx % 3) * 0.6,
    }));

    const resize = () => {
      const parent = canvas.parentElement;
      if (!parent) return;
      canvas.width = parent.clientWidth || 800;
      canvas.height = parent.clientHeight || 240;
    };
    resize();
    window.addEventListener('resize', resize);

    const tick = () => {
      const w = canvas.width;
      const h = canvas.height;
      ctx.clearRect(0, 0, w, h);
      for (let i = 0; i < particles.length; i += 1) {
        const p = particles[i];
        p.x = (p.x + p.vx + w) % w;
        p.y = (p.y + p.vy + h) % h;
        ctx.fillStyle = 'rgba(147, 197, 253, 0.28)';
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fill();
        for (let j = i + 1; j < particles.length; j += 1) {
          const q = particles[j];
          const dist = Math.hypot(p.x - q.x, p.y - q.y);
          if (dist < 115) {
            ctx.strokeStyle = `rgba(59, 130, 246, ${(1 - dist / 115) * 0.14})`;
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(p.x, p.y);
            ctx.lineTo(q.x, q.y);
            ctx.stroke();
          }
        }
      }
      rafId = window.requestAnimationFrame(tick);
    };
    rafId = window.requestAnimationFrame(tick);

    return () => {
      window.cancelAnimationFrame(rafId);
      window.removeEventListener('resize', resize);
    };
  }, [reduced, particleCount]);

  if (reduced) return null;
  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      style={{
        position: 'absolute',
        inset: 0,
        width: '100%',
        height: '100%',
        pointerEvents: 'none',
        zIndex: 0,
        opacity: 0.7,
      }}
    />
  );
}

export function SkeletonCardGrid({ count = 6, height = '180px', columnsClass = 'tl-grid-3' }) {
  return (
    <div className={columnsClass} role="status" aria-live="polite" aria-label="Loading content">
      {Array.from({ length: count }).map((_, idx) => (
        <div key={idx} className="tl-card tl-stack" style={{ gap: '0.6rem' }}>
          <div className="tl-skeleton" style={{ height: '18px', width: '48%', borderRadius: '6px' }} />
          <div className="tl-skeleton" style={{ height, borderRadius: '10px' }} />
          <div className="tl-skeleton" style={{ height: '14px', width: '75%', borderRadius: '6px' }} />
        </div>
      ))}
    </div>
  );
}

export function AnimatedDrawer({ open, children, ariaLabel = 'Details drawer', style = {} }) {
  const reduced = useReducedMotion();
  return (
    <AnimatePresence>
      {open && (
        <motion.div
          role="dialog"
          aria-label={ariaLabel}
          className="tl-card"
          style={{ borderColor: 'var(--accent-primary)', boxShadow: 'var(--shadow-glow)', ...style }}
          initial={reduced ? false : { opacity: 0, y: 14, scale: 0.99 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={reduced ? undefined : { opacity: 0, y: 10, scale: 0.99 }}
          transition={{ duration: reduced ? 0 : 0.2, ease: 'easeOut' }}
        >
          {children}
        </motion.div>
      )}
    </AnimatePresence>
  );
}

export function AnimatedExpandPanel({ open, children }) {
  const reduced = useReducedMotion();
  return (
    <AnimatePresence initial={false}>
      {open && (
        <motion.div
          initial={reduced ? false : { opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          exit={reduced ? undefined : { opacity: 0, height: 0 }}
          transition={{ duration: reduced ? 0 : 0.22, ease: 'easeOut' }}
          style={{ overflow: 'hidden' }}
        >
          {children}
        </motion.div>
      )}
    </AnimatePresence>
  );
}

/**
 * Accessible, muted-by-default video player with Play/Pause, Mute/Unmute,
 * Fullscreen, WebVTT captions, lazy loading (`preload="metadata"`), and poster fallback.
 */
export function WalkthroughVideoPlayer({
  src,
  poster,
  captionsSrc,
  title,
  captionText,
  badgeLabel = 'Animated Overview · Muted by Default',
}) {
  const [videoError, setVideoError] = useState(false);
  const [isPlaying, setIsPlaying] = useState(false);
  const [isMuted, setIsMuted] = useState(true);
  const videoRef = useRef(null);

  const togglePlay = () => {
    const el = videoRef.current;
    if (!el) return;
    if (el.paused) {
      el.play().then(() => setIsPlaying(true)).catch(() => {});
    } else {
      el.pause();
      setIsPlaying(false);
    }
  };

  const toggleMute = () => {
    const el = videoRef.current;
    const next = !isMuted;
    setIsMuted(next);
    if (el) el.muted = next;
  };

  const openFullscreen = () => {
    const el = videoRef.current;
    if (!el) return;
    if (el.requestFullscreen) el.requestFullscreen().catch(() => {});
  };

  return (
    <div className="tl-card-subtle tl-stack" style={{ gap: '0.6rem', height: '100%' }}>
      <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.4rem' }}>
        <div className="tl-row" style={{ gap: '0.45rem', flex: '1 1 220px' }}>
          <Film size={15} color="var(--accent-primary)" aria-hidden="true" style={{ flexShrink: 0 }} />
          <strong style={{ fontSize: '0.92rem' }}>{title}</strong>
        </div>
        <span className="tl-chip" style={{ fontSize: '0.7rem' }}>
          {badgeLabel}
        </span>
      </div>

      <div style={{ position: 'relative', width: '100%', aspectRatio: '16 / 9', borderRadius: '10px', overflow: 'hidden', background: '#070b16', border: '1px solid var(--border-subtle)' }}>
        {videoError ? (
          <img
            src={poster}
            alt={title}
            loading="lazy"
            style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }}
          />
        ) : (
          <video
            ref={videoRef}
            src={src}
            poster={poster}
            controls
            muted={isMuted}
            playsInline
            preload="metadata"
            aria-label={title}
            onPlay={() => setIsPlaying(true)}
            onPause={() => setIsPlaying(false)}
            onEnded={() => setIsPlaying(false)}
            onVolumeChange={(e) => setIsMuted(e.currentTarget.muted)}
            onError={() => setVideoError(true)}
            style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }}
          >
            {captionsSrc && (
              <track kind="captions" src={captionsSrc} srcLang="en" label="English captions" default />
            )}
          </video>
        )}
      </div>

      <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.4rem' }}>
        {!videoError && (
          <div className="tl-row" style={{ gap: '0.35rem', flexWrap: 'wrap' }}>
            <button
              type="button"
              className="tl-btn tl-btn-ghost"
              style={{ minHeight: '28px', padding: '0.2rem 0.55rem', fontSize: '0.76rem' }}
              onClick={togglePlay}
              aria-label={isPlaying ? `Pause ${title}` : `Play ${title}`}
            >
              {isPlaying ? <><Pause size={12} /> Pause</> : <><Play size={12} /> Play</>}
            </button>
            <button
              type="button"
              className="tl-btn tl-btn-ghost"
              style={{ minHeight: '28px', padding: '0.2rem 0.55rem', fontSize: '0.76rem' }}
              onClick={toggleMute}
              aria-label={isMuted ? `Unmute ${title}` : `Mute ${title}`}
            >
              {isMuted ? <><VolumeX size={12} /> Muted</> : <><Volume2 size={12} /> Unmuted</>}
            </button>
            <button
              type="button"
              className="tl-btn tl-btn-ghost"
              style={{ minHeight: '28px', padding: '0.2rem 0.55rem', fontSize: '0.76rem' }}
              onClick={openFullscreen}
              aria-label={`Fullscreen ${title}`}
            >
              <Maximize2 size={12} /> Fullscreen
            </button>
          </div>
        )}
        {captionText && (
          <p className="tl-muted" style={{ margin: 0, fontSize: '0.78rem', flex: '1 1 220px' }}>{captionText}</p>
        )}
      </div>
    </div>
  );
}
