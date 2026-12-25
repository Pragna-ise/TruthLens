import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Download,
  ExternalLink,
  FileText,
  Film,
  Globe,
  HelpCircle,
  Image as ImageIcon,
  Info,
  Layers,
  Loader2,
  ShieldAlert,
  ShieldCheck,
  Upload,
  XCircle,
} from 'lucide-react';
import {
  verifyMultimodalImage,
  verifyMultimodalText,
  verifyMultimodalUrl,
  verifyMultimodalVideo,
} from '../services/api';
import { AnimatedCard, AnimatedExpandPanel } from '../components/motion/MotionPrimitives';
import MultimodalHub3D from '../components/motion/MultimodalHub3D';

const INPUT_TABS = [
  { id: 'text', label: 'Text', icon: FileText, hint: 'Sentence, headline, paragraph, or multiple claims (EN / ಕನ್ನಡ)' },
  { id: 'image', label: 'Images & Screenshots', icon: ImageIcon, hint: 'OCR text extraction, EXIF, dHash duplicate & signal forensics' },
  { id: 'video', label: 'Videos & Clips', icon: Film, hint: 'Keyframes, scene timestamps, OCR, FFmpeg audio & Whisper ASR' },
  { id: 'url', label: 'Article / Media URL', icon: Globe, hint: 'SSRF-safe, robots.txt-compliant extraction & DB-only verification' },
];

const VERDICT_META = {
  'SUPPORTED BY DATABASE REPORTS': {
    color: '#34d399',
    bg: 'rgba(16, 185, 129, 0.14)',
    border: 'rgba(16, 185, 129, 0.4)',
    icon: CheckCircle2,
  },
  'CONTRADICTED BY DATABASE REPORTS': {
    color: '#f87171',
    bg: 'rgba(239, 68, 68, 0.14)',
    border: 'rgba(239, 68, 68, 0.4)',
    icon: XCircle,
  },
  'MIXED DATABASE EVIDENCE': {
    color: '#fbbf24',
    bg: 'rgba(245, 158, 11, 0.14)',
    border: 'rgba(245, 158, 11, 0.4)',
    icon: AlertTriangle,
  },
  'OUTDATED OR MISSING CONTEXT': {
    color: '#fb923c',
    bg: 'rgba(249, 115, 22, 0.14)',
    border: 'rgba(249, 115, 22, 0.4)',
    icon: Clock,
  },
  'OPINION / NOT OBJECTIVELY VERIFIABLE': {
    color: '#c084fc',
    bg: 'rgba(168, 85, 247, 0.14)',
    border: 'rgba(168, 85, 247, 0.4)',
    icon: HelpCircle,
  },
  'INSUFFICIENT DATABASE EVIDENCE': {
    color: '#94a3b8',
    bg: 'rgba(100, 116, 139, 0.16)',
    border: 'rgba(148, 163, 184, 0.35)',
    icon: Info,
  },
};

function EvidenceCard({ item, stanceLabel, accentColor }) {
  return (
    <div className="tl-card-subtle tl-stack" style={{ gap: '0.4rem', borderLeft: `3px solid ${accentColor}` }}>
      <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.4rem' }}>
        <div className="tl-row" style={{ gap: '0.4rem', flexWrap: 'wrap' }}>
          <strong style={{ fontSize: '0.88rem' }}>{item.publisher || 'Stored News Source'}</strong>
          <span className="tl-chip" style={{ fontSize: '0.7rem', borderColor: accentColor, color: accentColor }}>
            {stanceLabel}
          </span>
          <span className="tl-chip" style={{ fontSize: '0.7rem' }}>
            {item.is_independent_source !== false ? 'Independent Path' : 'Syndicated / Same Org'}
          </span>
        </div>
        {item.source_url && (
          <a
            href={item.source_url}
            target="_blank"
            rel="noopener noreferrer"
            className="tl-btn tl-btn-ghost"
            style={{ minHeight: '26px', padding: '0.15rem 0.5rem', fontSize: '0.74rem' }}
          >
            Original Source <ExternalLink size={12} />
          </a>
        )}
      </div>
      {item.title && <div style={{ fontWeight: 600, fontSize: '0.86rem' }}>{item.title}</div>}
      {(item.relevant_excerpt || item.excerpt) && (
        <blockquote
          style={{
            margin: 0,
            padding: '0.5rem 0.7rem',
            background: 'rgba(7, 11, 22, 0.65)',
            borderRadius: '8px',
            fontSize: '0.82rem',
            color: '#cbd5e1',
            border: '1px solid var(--border-subtle)',
          }}
        >
          “{item.relevant_excerpt || item.excerpt}”
        </blockquote>
      )}
      <div className="tl-row tl-muted tl-mono" style={{ fontSize: '0.72rem', flexWrap: 'wrap', gap: '0.65rem' }}>
        <span>Published: {item.published_at ? new Date(item.published_at).toLocaleString() : 'Not stated'}</span>
        <span>Retrieved: {item.retrieved_at ? new Date(item.retrieved_at).toLocaleString() : 'N/A'}</span>
        {item.discrepancy_classification && (
          <span>Relation: {item.discrepancy_classification.replace(/_/g, ' ')}</span>
        )}
      </div>
    </div>
  );
}

export default function MultimodalVerificationPage() {
  const reduced = useReducedMotion();
  const [activeTab, setActiveTab] = useState('text');
  const [language, setLanguage] = useState('auto');

  // Text tab state
  const [textInput, setTextInput] = useState('');
  const [textTitle, setTextTitle] = useState('');

  // Image tab state
  const [imageFile, setImageFile] = useState(null);
  const [imagePreviewUrl, setImagePreviewUrl] = useState('');
  const [imageCaption, setImageCaption] = useState('');

  // Video tab state
  const [videoFile, setVideoFile] = useState(null);
  const [videoUrl, setVideoUrl] = useState('');
  const [videoHint, setVideoHint] = useState('');
  const [maxFrames, setMaxFrames] = useState(8);

  // URL tab state
  const [articleUrl, setArticleUrl] = useState('');
  const [manualFallbackText, setManualFallbackText] = useState('');

  // Shared workflow state
  const [loading, setLoading] = useState(false);
  const [activeStage, setActiveStage] = useState('');
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);
  const [showLimitations, setShowLimitations] = useState(false);

  const handleImageSelect = (file) => {
    if (imagePreviewUrl) URL.revokeObjectURL(imagePreviewUrl);
    setImageFile(file || null);
    setImagePreviewUrl(file ? URL.createObjectURL(file) : '');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setResult(null);
    setLoading(true);
    try {
      let res;
      if (activeTab === 'text') {
        setActiveStage('Extracting structured claims and comparing against stored TruthLens news…');
        res = await verifyMultimodalText({
          text: textInput,
          title: textTitle || undefined,
          language,
        });
      } else if (activeTab === 'image') {
        if (!imageFile) throw new Error('Please choose an image or screenshot to verify.');
        setActiveStage('Running OCR, EXIF audit, 64-bit dHash check, Signal-Level forensics & DB-only verification…');
        res = await verifyMultimodalImage({
          file: imageFile,
          caption: imageCaption,
          language,
        });
      } else if (activeTab === 'video') {
        if (!videoFile && !videoUrl.trim()) {
          throw new Error('Please upload a video clip or provide a direct public video URL.');
        }
        setActiveStage('Extracting keyframes, running OCR & FFmpeg/Whisper transcription, screening reused footage & verifying claims…');
        res = await verifyMultimodalVideo({
          file: videoFile,
          video_url: videoUrl.trim() || undefined,
          transcript_hint: videoHint,
          language,
          max_frames: maxFrames,
        });
      } else {
        if (!articleUrl.trim()) throw new Error('Please enter an article or public media URL.');
        setActiveStage('Validating URL safety (SSRF & robots.txt), extracting article content & comparing against stored news…');
        res = await verifyMultimodalUrl({
          url: articleUrl.trim(),
          language,
          manual_fallback_text: manualFallbackText.trim() || undefined,
        });
      }
      setResult(res);
    } catch (err) {
      setError(err.message || 'Verification failed. Please check your input and try again.');
    } finally {
      setLoading(false);
      setActiveStage('');
    }
  };

  const exportJson = () => {
    if (!result) return;
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: 'application/json' });
    const u = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = u;
    a.download = `${result.investigation_id || 'multimodal_verification'}.json`;
    a.click();
    URL.revokeObjectURL(u);
  };

  const vMeta = VERDICT_META[result?.overall_verdict] || VERDICT_META['INSUFFICIENT DATABASE EVIDENCE'];
  const VerdictIcon = vMeta.icon;

  return (
    <div className="tl-stack" style={{ gap: '1.35rem' }}>
      {/* Header */}
      <motion.div
        initial={reduced ? false : { opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: reduced ? 0 : 0.24 }}
      >
        <div className="tl-row" style={{ flexWrap: 'wrap', gap: '0.45rem', marginBottom: '0.4rem' }}>
          <span className="tl-chip" style={{ background: 'rgba(59, 130, 246, 0.14)', color: '#93c5fd', borderColor: 'rgba(59, 130, 246, 0.35)' }}>
            <Layers size={12} aria-hidden="true" /> Unified Multimodal Verification
          </span>
          <span className="tl-chip" style={{ background: 'rgba(16, 185, 129, 0.14)', color: '#6ee7b7', borderColor: 'rgba(16, 185, 129, 0.35)' }}>
            <ShieldCheck size={12} aria-hidden="true" /> Strict Database-Only Evidence Engine
          </span>
        </div>
        <h1 className="tl-h1" style={{ marginBottom: '0.35rem' }}>Multimodal Verification</h1>
        <p className="tl-lead" style={{ margin: 0 }}>
          Verify text claims, images/screenshots, video clips, or article URLs through one unified investigation workflow compared exclusively against stored published news in the TruthLens database.
        </p>
      </motion.div>

      <div className="tl-banner tl-banner-info">
        <Info size={18} style={{ flexShrink: 0, marginTop: '2px' }} />
        <span>
          <strong>Strict Database-Only Policy:</strong> Verification compares extracted claims solely against eligible published news stored in TruthLens (no external web search or Wikipedia). Self-articles, syndicated copies, and anonymous Community Signals are never counted as independent published-news confirmation.
        </span>
      </div>

      {/* Interactive 3D Multimodal Verification Hub */}
      <MultimodalHub3D activeTab={activeTab} onSelectTab={(id) => { setActiveTab(id); setError(''); }} isProcessing={loading} />

      {/* Unified 4-Tab Input Workspace */}
      <AnimatedCard delay={0.04}>
        <div className="tl-tabs" role="tablist" aria-label="Verification input type" style={{ marginBottom: '1rem', flexWrap: 'wrap' }}>
          {INPUT_TABS.map((t) => {
            const Icon = t.icon;
            const isActive = activeTab === t.id;
            return (
              <button
                key={t.id}
                type="button"
                role="tab"
                aria-selected={isActive}
                className={`tl-tab ${isActive ? 'active' : ''}`}
                onClick={() => { setActiveTab(t.id); setError(''); }}
              >
                <Icon size={15} aria-hidden="true" /> {t.label}
              </button>
            );
          })}
        </div>

        <form onSubmit={handleSubmit} className="tl-stack" style={{ gap: '1rem' }}>
          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              initial={reduced ? false : { opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={reduced ? undefined : { opacity: 0, y: -6 }}
              transition={{ duration: reduced ? 0 : 0.16 }}
              className="tl-stack"
              style={{ gap: '0.85rem' }}
            >
              {activeTab === 'text' && (
                <>
                  <div>
                    <label htmlFor="mm-text" className="tl-label">Claim, headline, or news excerpt (English, ಕನ್ನಡ, or mixed)</label>
                    <textarea
                      id="mm-text"
                      className="tl-textarea"
                      rows={4}
                      value={textInput}
                      onChange={(e) => setTextInput(e.target.value)}
                      placeholder="Paste one or more factual statements to compare against stored published news..."
                      required
                      minLength={5}
                    />
                  </div>
                  <div className="tl-grid-2">
                    <div>
                      <label htmlFor="mm-title" className="tl-label">Optional investigation title</label>
                      <input
                        id="mm-title"
                        className="tl-input"
                        value={textTitle}
                        onChange={(e) => setTextTitle(e.target.value)}
                        placeholder="Short label for Investigation History"
                      />
                    </div>
                    <div>
                      <label htmlFor="mm-lang" className="tl-label">Language</label>
                      <select id="mm-lang" className="tl-select" value={language} onChange={(e) => setLanguage(e.target.value)}>
                        <option value="auto">Auto-detect (EN / ಕನ್ನಡ / Mixed)</option>
                        <option value="en">English</option>
                        <option value="kn">ಕನ್ನಡ (Kannada)</option>
                      </select>
                    </div>
                  </div>
                </>
              )}

              {activeTab === 'image' && (
                <>
                  <label className="tl-dropzone" htmlFor="mm-img-file">
                    <Upload size={26} color="#60a5fa" style={{ marginBottom: '0.45rem' }} />
                    <div style={{ fontWeight: 600 }}>
                      {imageFile ? `${imageFile.name} (${(imageFile.size / 1024).toFixed(1)} KB)` : 'Select or drop an image / screenshot (PNG, JPG, WEBP, BMP · max 15 MB)'}
                    </div>
                    <div className="tl-muted" style={{ fontSize: '0.8rem', marginTop: '0.2rem' }}>
                      Runs OCR, EXIF audit, 64-bit dHash duplicate screening, ELA/noise forensic screening &amp; DB-only claim check.
                    </div>
                    <input
                      id="mm-img-file"
                      type="file"
                      accept=".png,.jpg,.jpeg,.webp,.bmp,image/*"
                      style={{ display: 'none' }}
                      onChange={(e) => handleImageSelect(e.target.files?.[0] || null)}
                    />
                  </label>

                  {imagePreviewUrl && (
                    <div className="tl-card-subtle" style={{ textAlign: 'center' }}>
                      <img
                        src={imagePreviewUrl}
                        alt="Uploaded image preview"
                        style={{ maxHeight: '200px', maxWidth: '100%', borderRadius: '8px', objectFit: 'contain' }}
                      />
                    </div>
                  )}

                  <div className="tl-grid-2">
                    <div>
                      <label htmlFor="mm-img-cap" className="tl-label">Optional accompanying caption or claim</label>
                      <input
                        id="mm-img-cap"
                        className="tl-input"
                        value={imageCaption}
                        onChange={(e) => setImageCaption(e.target.value)}
                        placeholder="Optional caption accompanying this image..."
                      />
                    </div>
                    <div>
                      <label htmlFor="mm-img-lang" className="tl-label">Language</label>
                      <select id="mm-img-lang" className="tl-select" value={language} onChange={(e) => setLanguage(e.target.value)}>
                        <option value="auto">Auto-detect (EN / ಕನ್ನಡ)</option>
                        <option value="en">English</option>
                        <option value="kn">ಕನ್ನಡ (Kannada)</option>
                      </select>
                    </div>
                  </div>
                </>
              )}

              {activeTab === 'video' && (
                <>
                  <label className="tl-dropzone" htmlFor="mm-vid-file">
                    <Film size={26} color="#a78bfa" style={{ marginBottom: '0.45rem' }} />
                    <div style={{ fontWeight: 600 }}>
                      {videoFile ? `${videoFile.name} (${(videoFile.size / (1024 * 1024)).toFixed(2)} MB)` : 'Select a video clip (MP4, MOV, WEBM, AVI · max 25 MB)'}
                    </div>
                    <div className="tl-muted" style={{ fontSize: '0.8rem', marginTop: '0.2rem' }}>
                      Bounded keyframe extraction, scene timestamps, frame OCR, FFmpeg audio extraction, Whisper ASR &amp; reused-footage dHash screening.
                    </div>
                    <input
                      id="mm-vid-file"
                      type="file"
                      accept=".mp4,.mov,.webm,.avi,.mkv,video/*"
                      style={{ display: 'none' }}
                      onChange={(e) => setVideoFile(e.target.files?.[0] || null)}
                    />
                  </label>

                  <div className="tl-grid-2">
                    <div>
                      <label htmlFor="mm-vid-url" className="tl-label">Or direct public video URL (optional)</label>
                      <input
                        id="mm-vid-url"
                        type="url"
                        className="tl-input"
                        value={videoUrl}
                        onChange={(e) => setVideoUrl(e.target.value)}
                        placeholder="https://example.org/clip.mp4"
                      />
                    </div>
                    <div>
                      <label htmlFor="mm-vid-frames" className="tl-label">Sampled keyframes (2–10): {maxFrames}</label>
                      <input
                        id="mm-vid-frames"
                        type="range"
                        min={2}
                        max={10}
                        value={maxFrames}
                        onChange={(e) => setMaxFrames(Number(e.target.value))}
                        style={{ width: '100%' }}
                      />
                    </div>
                  </div>

                  <div className="tl-grid-2">
                    <div>
                      <label htmlFor="mm-vid-hint" className="tl-label">Optional spoken/caption context (if ASR is noisy or unavailable)</label>
                      <input
                        id="mm-vid-hint"
                        className="tl-input"
                        value={videoHint}
                        onChange={(e) => setVideoHint(e.target.value)}
                        placeholder="Optional spoken claim or caption..."
                      />
                    </div>
                    <div>
                      <label htmlFor="mm-vid-lang" className="tl-label">Language</label>
                      <select id="mm-vid-lang" className="tl-select" value={language} onChange={(e) => setLanguage(e.target.value)}>
                        <option value="auto">Auto-detect</option>
                        <option value="en">English</option>
                        <option value="kn">ಕನ್ನಡ (Kannada)</option>
                      </select>
                    </div>
                  </div>
                </>
              )}

              {activeTab === 'url' && (
                <>
                  <div>
                    <label htmlFor="mm-url" className="tl-label">News article or public media URL</label>
                    <input
                      id="mm-url"
                      type="url"
                      className="tl-input"
                      value={articleUrl}
                      onChange={(e) => setArticleUrl(e.target.value)}
                      placeholder="https://www.thehindu.com/..."
                      required
                    />
                    <div className="tl-muted" style={{ fontSize: '0.78rem', marginTop: '0.25rem' }}>
                      SSRF-hardened with per-hop redirect checks and respectful <code>robots.txt</code> verification. Paywalls are never bypassed.
                    </div>
                  </div>
                  <div className="tl-grid-2">
                    <div>
                      <label htmlFor="mm-url-fallback" className="tl-label">Optional manual text fallback (if publisher blocks/paywalls)</label>
                      <input
                        id="mm-url-fallback"
                        className="tl-input"
                        value={manualFallbackText}
                        onChange={(e) => setManualFallbackText(e.target.value)}
                        placeholder="Paste excerpt manually if URL cannot be fetched..."
                      />
                    </div>
                    <div>
                      <label htmlFor="mm-url-lang" className="tl-label">Language</label>
                      <select id="mm-url-lang" className="tl-select" value={language} onChange={(e) => setLanguage(e.target.value)}>
                        <option value="auto">Auto-detect</option>
                        <option value="en">English</option>
                        <option value="kn">ಕನ್ನಡ (Kannada)</option>
                      </select>
                    </div>
                  </div>
                </>
              )}
            </motion.div>
          </AnimatePresence>

          {loading && activeStage && (
            <div className="tl-card-subtle tl-row" role="status" aria-live="polite" style={{ gap: '0.6rem', borderColor: 'rgba(59, 130, 246, 0.4)' }}>
              <Loader2 size={16} className="tl-spin" color="#60a5fa" />
              <span style={{ fontSize: '0.86rem' }}>{activeStage}</span>
            </div>
          )}

          {error && (
            <div className="tl-banner tl-banner-error" role="alert">
              <AlertCircle size={18} style={{ flexShrink: 0 }} />
              <span>{error}</span>
            </div>
          )}

          <div className="tl-row" style={{ justifyContent: 'flex-end', gap: '0.6rem' }}>
            <button type="submit" className="tl-btn tl-btn-primary" disabled={loading}>
              {loading ? <Loader2 size={16} className="tl-spin" /> : <ShieldCheck size={16} />}
              {loading ? 'Verifying Against Stored News…' : 'Run Unified Verification'}
            </button>
          </div>
        </form>
      </AnimatedCard>

      {/* Unified Verification Results */}
      {result && (
        <motion.div
          className="tl-stack"
          style={{ gap: '1.1rem' }}
          initial={reduced ? false : { opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: reduced ? 0 : 0.24 }}
        >
          {/* URL Access Blocked Recovery Notice */}
          {result.investigation_status === 'url_access_blocked' && result.url_analysis && (
            <div className="tl-banner tl-banner-warning" role="alert">
              <AlertTriangle size={18} style={{ flexShrink: 0, marginTop: '2px' }} />
              <div className="tl-stack" style={{ gap: '0.35rem' }}>
                <strong>URL Could Not Be Retrieved ({result.url_analysis.url_access_status.replace(/_/g, ' ')})</strong>
                <span>{result.url_analysis.reason}</span>
                <span className="tl-muted">{result.url_analysis.manual_fallback_guidance}</span>
              </div>
            </div>
          )}

          {/* Top Verdict Summary Card */}
          <AnimatedCard style={{ borderColor: vMeta.border, background: vMeta.bg }}>
            <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '0.75rem' }}>
              <div className="tl-row" style={{ gap: '0.6rem', flexWrap: 'wrap' }}>
                <VerdictIcon size={24} color={vMeta.color} aria-hidden="true" />
                <div>
                  <div className="tl-mono tl-muted" style={{ fontSize: '0.74rem' }}>
                    {result.investigation_id} · Input: {result.input_type.toUpperCase()} · Language: {result.detected_language?.name || result.detected_language?.code}
                  </div>
                  <h2 className="tl-h2" style={{ margin: '0.1rem 0 0', color: vMeta.color, fontSize: '1.22rem' }}>
                    {result.overall_verdict}
                  </h2>
                </div>
              </div>
              <div className="tl-row" style={{ gap: '0.45rem', flexWrap: 'wrap' }}>
                {result.saved_to_history && (
                  <Link to={`/investigation/${result.investigation_id}`} className="tl-btn tl-btn-secondary" style={{ minHeight: '32px', fontSize: '0.8rem' }}>
                    Open Full Record
                  </Link>
                )}
                <button type="button" className="tl-btn tl-btn-ghost" style={{ minHeight: '32px', fontSize: '0.8rem' }} onClick={exportJson}>
                  <Download size={14} /> Export JSON
                </button>
              </div>
            </div>

            <p style={{ margin: '0 0 0.85rem', fontSize: '0.94rem', lineHeight: 1.55 }}>
              {result.reasoning_summary}
            </p>

            <div className="tl-grid-4">
              <div className="tl-card-subtle">
                <div className="tl-muted" style={{ fontSize: '0.74rem' }}>DB Articles Scanned</div>
                <strong style={{ fontSize: '1.25rem' }}>{result.eligible_database_articles_scanned ?? 0}</strong>
              </div>
              <div className="tl-card-subtle">
                <div className="tl-muted" style={{ fontSize: '0.74rem' }}>Matched DB Reports</div>
                <strong style={{ fontSize: '1.25rem' }}>{result.compared_database_articles_count ?? 0}</strong>
              </div>
              <div className="tl-card-subtle">
                <div className="tl-muted" style={{ fontSize: '0.74rem' }}>Independent Paths</div>
                <strong style={{ fontSize: '1.25rem', color: '#34d399' }}>{result.independent_reporting_paths_count ?? 0}</strong>
              </div>
              <div className="tl-card-subtle">
                <div className="tl-muted" style={{ fontSize: '0.74rem' }}>Syndicated Excluded</div>
                <strong style={{ fontSize: '1.25rem', color: '#fbbf24' }}>{result.syndicated_or_dependent_matches_not_double_counted ?? 0}</strong>
              </div>
            </div>
          </AnimatedCard>

          {/* Media-Specific Analysis (Image or Video) */}
          {result.media_analysis && result.media_analysis.modality === 'image' && (
            <AnimatedCard delay={0.05}>
              <h3 className="tl-h2" style={{ marginTop: 0 }}>Image &amp; Screenshot Inspection (5 Separated Layers)</h3>
              <div className="tl-grid-2" style={{ gap: '0.85rem' }}>
                <div className="tl-card-subtle tl-stack" style={{ gap: '0.4rem' }}>
                  <strong>1. Visible Text in Image (OCR)</strong>
                  <div className="tl-mono tl-muted" style={{ fontSize: '0.75rem' }}>
                    Status: {result.media_analysis.visible_text_in_image?.ocr_status} ({result.media_analysis.visible_text_in_image?.ocr_engine || 'none'})
                  </div>
                  <p style={{ margin: 0, fontSize: '0.86rem' }}>
                    {result.media_analysis.visible_text_in_image?.extracted_text || result.media_analysis.visible_text_in_image?.reason || 'No readable text detected in image.'}
                  </p>
                </div>

                <div className="tl-card-subtle tl-stack" style={{ gap: '0.4rem' }}>
                  <strong>2. What Image Depicts (Measured Metadata &amp; Faces)</strong>
                  <div className="tl-mono tl-muted" style={{ fontSize: '0.78rem' }}>
                    {result.media_analysis.what_image_depicts?.width}×{result.media_analysis.what_image_depicts?.height} ({result.media_analysis.what_image_depicts?.format}) · Faces detected: {result.media_analysis.what_image_depicts?.faces_detected}
                  </div>
                  <div className="tl-muted" style={{ fontSize: '0.78rem' }}>{result.media_analysis.what_image_depicts?.note}</div>
                </div>

                <div className="tl-card-subtle tl-stack" style={{ gap: '0.4rem' }}>
                  <strong>3. Perceptual Duplicate Screening (64-bit dHash)</strong>
                  <div className="tl-mono tl-muted" style={{ fontSize: '0.75rem' }}>
                    dHash: {result.media_analysis.perceptual_dhash} · Compared against {result.media_analysis.perceptual_duplicate_screening?.compared_media_count ?? 0} stored item(s)
                  </div>
                  <div style={{ fontSize: '0.84rem' }}>
                    {result.media_analysis.perceptual_duplicate_screening?.duplicate_or_reused_detected
                      ? `${result.media_analysis.perceptual_duplicate_screening.matches.length} visually similar / duplicate upload(s) found in TruthLens history.`
                      : 'No perceptual duplicate found among stored TruthLens uploads.'}
                  </div>
                </div>

                <div className="tl-card-subtle tl-stack" style={{ gap: '0.4rem' }}>
                  <strong>4. Signal-Level Forensic Screening</strong>
                  <div className="tl-chip" style={{ width: 'fit-content', fontSize: '0.72rem' }}>
                    <ShieldAlert size={12} /> {result.media_analysis.forensic_indicators?.screening_label}
                  </div>
                  <div className="tl-mono tl-muted" style={{ fontSize: '0.76rem' }}>
                    ELA mean: {result.media_analysis.forensic_indicators?.ela_metrics?.mean_residual ?? '—'} · Noise CV: {result.media_analysis.forensic_indicators?.noise_consistency?.spatial_noise_cv ?? '—'} · Neural checkpoint: {result.media_analysis.forensic_indicators?.neural_deepfake_classifier?.status || 'pending'}
                  </div>
                </div>
              </div>
              <div className="tl-card-subtle" style={{ marginTop: '0.85rem' }}>
                <strong style={{ fontSize: '0.86rem' }}>5. What Remains Unverified</strong>
                <ul className="tl-muted" style={{ margin: '0.35rem 0 0', paddingLeft: '1.2rem', fontSize: '0.82rem' }}>
                  {(result.media_analysis.what_remains_unverified || []).map((u, idx) => <li key={idx}>{u}</li>)}
                </ul>
              </div>
            </AnimatedCard>
          )}

          {result.media_analysis && result.media_analysis.modality === 'video' && (
            <AnimatedCard delay={0.05}>
              <h3 className="tl-h2" style={{ marginTop: 0 }}>Video Inspection, Timestamps &amp; Reused-Footage Screening</h3>
              <div className="tl-grid-3" style={{ marginBottom: '0.85rem' }}>
                <div className="tl-card-subtle">
                  <div className="tl-muted" style={{ fontSize: '0.74rem' }}>Video Stream</div>
                  <strong className="tl-mono" style={{ fontSize: '0.9rem' }}>
                    {result.media_analysis.video_metadata?.width}×{result.media_analysis.video_metadata?.height} · {result.media_analysis.video_metadata?.duration_seconds}s · {result.media_analysis.video_metadata?.sampled_keyframes_count} keyframes
                  </strong>
                </div>
                <div className="tl-card-subtle">
                  <div className="tl-muted" style={{ fontSize: '0.74rem' }}>Audio &amp; Speech ASR</div>
                  <strong style={{ fontSize: '0.88rem' }}>
                    Audio: {result.media_analysis.audio_extraction?.status} · ASR: {result.media_analysis.speech_transcription?.status}
                  </strong>
                </div>
                <div className="tl-card-subtle">
                  <div className="tl-muted" style={{ fontSize: '0.74rem' }}>Reused-Footage Screening</div>
                  <strong style={{ fontSize: '0.88rem' }}>
                    {result.media_analysis.reused_footage_screening?.duplicate_or_reused_detected
                      ? `${result.media_analysis.reused_footage_screening.matches.length} prior match(es)`
                      : 'No reused-frame match in local history'}
                  </strong>
                </div>
              </div>

              {(result.media_analysis.timestamped_content_segments || []).length > 0 && (
                <div className="tl-stack" style={{ gap: '0.45rem', marginBottom: '0.85rem' }}>
                  <strong style={{ fontSize: '0.88rem' }}>Timestamped Spoken &amp; On-Screen Segments</strong>
                  {result.media_analysis.timestamped_content_segments.map((seg, i) => (
                    <div key={i} className="tl-card-subtle tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.4rem' }}>
                      <span className="tl-mono" style={{ color: '#93c5fd', fontSize: '0.78rem' }}>
                        {seg.start_sec}s{seg.end_sec !== seg.start_sec ? `–${seg.end_sec}s` : ''} · {seg.modality}
                      </span>
                      <span style={{ flex: 1, fontSize: '0.84rem' }}>{seg.text}</span>
                    </div>
                  ))}
                </div>
              )}

              <div className="tl-card-subtle">
                <strong style={{ fontSize: '0.86rem' }}>Forensic &amp; Context Limitations</strong>
                <ul className="tl-muted" style={{ margin: '0.35rem 0 0', paddingLeft: '1.2rem', fontSize: '0.82rem' }}>
                  {(result.media_analysis.what_remains_unverified || []).map((u, idx) => <li key={idx}>{u}</li>)}
                </ul>
              </div>
            </AnimatedCard>
          )}

          {/* URL Analysis Summary */}
          {result.url_analysis && result.investigation_status !== 'url_access_blocked' && (
            <AnimatedCard delay={0.05}>
              <h3 className="tl-h2" style={{ marginTop: 0 }}>URL Extraction &amp; Publisher Provenance</h3>
              <div className="tl-grid-3">
                <div className="tl-card-subtle">
                  <div className="tl-muted" style={{ fontSize: '0.74rem' }}>Publisher / Domain</div>
                  <strong>{result.url_analysis.parent_organization} ({result.url_analysis.domain})</strong>
                </div>
                <div className="tl-card-subtle">
                  <div className="tl-muted" style={{ fontSize: '0.74rem' }}>Published Timestamp</div>
                  <strong className="tl-mono" style={{ fontSize: '0.84rem' }}>{result.url_analysis.published_at || 'Not provided by page'}</strong>
                </div>
                <div className="tl-card-subtle">
                  <div className="tl-muted" style={{ fontSize: '0.74rem' }}>Self-Exclusion Guard</div>
                  <strong style={{ color: '#34d399', fontSize: '0.86rem' }}>
                    {result.url_analysis.already_in_database ? 'Matched DB duplicate excluded' : 'Active (self-URL excluded)'}
                  </strong>
                </div>
              </div>
            </AnimatedCard>
          )}

          {/* Extracted Claims */}
          <AnimatedCard delay={0.08}>
            <h3 className="tl-h2" style={{ marginTop: 0 }}>Extracted Claims ({(result.claims || []).length})</h3>
            {(result.claims || []).length === 0 ? (
              <div className="tl-card-subtle tl-muted">No objectively checkable factual claims were extracted from this input.</div>
            ) : (
              <div className="tl-stack" style={{ gap: '0.7rem' }}>
                {result.claims.map((clm) => {
                  const cm = VERDICT_META[clm.verdict] || VERDICT_META['INSUFFICIENT DATABASE EVIDENCE'];
                  return (
                    <div key={clm.claim_index} className="tl-card-subtle tl-stack" style={{ gap: '0.45rem' }}>
                      <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.4rem' }}>
                        <span className="tl-mono tl-muted" style={{ fontSize: '0.75rem' }}>
                          Claim #{clm.claim_index + 1} · {clm.statement_type}
                        </span>
                        <span className="tl-chip" style={{ borderColor: cm.border, color: cm.color, background: cm.bg, fontSize: '0.74rem' }}>
                          {clm.verdict}
                        </span>
                      </div>
                      <p style={{ margin: 0, fontWeight: 600, fontSize: '0.92rem' }}>{clm.text}</p>
                      <p className="tl-muted" style={{ margin: 0, fontSize: '0.83rem' }}>{clm.reasoning_summary}</p>
                      <div className="tl-row" style={{ flexWrap: 'wrap', gap: '0.35rem' }}>
                        {clm.conditional_or_ambiguous && <span className="tl-chip" style={{ fontSize: '0.7rem' }}>Conditional / Ambiguous Wording</span>}
                        {(clm.locations || []).slice(0, 3).map((loc) => <span key={loc} className="tl-chip" style={{ fontSize: '0.7rem' }}>Place: {loc}</span>)}
                        {(clm.dates || []).slice(0, 3).map((dt) => <span key={dt} className="tl-chip" style={{ fontSize: '0.7rem' }}>Date: {dt}</span>)}
                        {(clm.quantities || []).slice(0, 3).map((q, qi) => (
                          <span key={qi} className="tl-chip" style={{ fontSize: '0.7rem' }}>
                            Qty: {typeof q === 'object' ? (q.raw || q.value) : q}
                          </span>
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </AnimatedCard>

          {/* Supporting vs Contradicting vs Contextual Stored Evidence */}
          <AnimatedCard delay={0.11}>
            <h3 className="tl-h2" style={{ marginTop: 0 }}>
              Stored Database Evidence ({(result.relevant_evidence || []).length})
            </h3>
            {(result.relevant_evidence || []).length === 0 ? (
              <div className="tl-card-subtle tl-muted">
                No sufficient matching evidence found in the current TruthLens database.
              </div>
            ) : (
              <div className="tl-stack" style={{ gap: '0.65rem' }}>
                {(result.supporting_evidence || []).map((item, i) => (
                  <EvidenceCard key={`s-${item.article_id || i}`} item={item} stanceLabel="Supporting" accentColor="#10b981" />
                ))}
                {(result.contradicting_evidence || []).map((item, i) => (
                  <EvidenceCard key={`c-${item.article_id || i}`} item={item} stanceLabel="Contradicting" accentColor="#ef4444" />
                ))}
                {(result.context_evidence || []).map((item, i) => (
                  <EvidenceCard key={`x-${item.article_id || i}`} item={item} stanceLabel="Context / Updated" accentColor="#f59e0b" />
                ))}
              </div>
            )}
          </AnimatedCard>

          {/* Confidence, Uncertainty & Limitations */}
          <AnimatedCard delay={0.14}>
            <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem' }}>
              <strong>Uncertainty &amp; Database Coverage Limitations</strong>
              <button
                type="button"
                className="tl-btn tl-btn-ghost"
                style={{ minHeight: '28px', fontSize: '0.78rem' }}
                onClick={() => setShowLimitations((v) => !v)}
              >
                {showLimitations ? 'Hide Details' : 'Show Full Limitations'}
              </button>
            </div>
            <p className="tl-muted" style={{ margin: '0.4rem 0 0', fontSize: '0.83rem' }}>
              {result.confidence_and_uncertainty?.reason}
            </p>
            <AnimatedExpandPanel open={showLimitations}>
              <ul className="tl-muted" style={{ margin: '0.6rem 0 0', paddingLeft: '1.2rem', fontSize: '0.82rem' }}>
                {(result.limitations || []).map((lim, i) => <li key={i}>{lim}</li>)}
              </ul>
            </AnimatedExpandPanel>
          </AnimatedCard>
        </motion.div>
      )}
    </div>
  );
}
