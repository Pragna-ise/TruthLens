import React, { useEffect, useState } from 'react';
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  FileAudio,
  FileSearch,
  Film,
  Globe,
  Image as ImageIcon,
  Info,
  Loader2,
  Newspaper,
  ScanFace,
  ShieldAlert,
  Sparkles,
  Type,
  Upload,
} from 'lucide-react';
import InvestigationResultView from '../components/InvestigationResultView';
import {
  fetchLiveNews,
  runUnifiedInvestigation,
  runUnifiedMediaInvestigation,
} from '../services/api';

const INPUT_MODES = [
  {
    id: 'text',
    label: 'Text / Claim',
    icon: Type,
    desc: 'Paste a headline, WhatsApp forward, or factual statement in English or Kannada.',
    willRun: ['Claim Extraction & Statement Typing', 'Hybrid Evidence Retrieval (BM25 + TF-IDF + MiniLM + RSS + Wikimedia)', 'Multi-Signal Verification & Conflict Graph', 'Textual Emotion Analysis (optional)'],
    willSkip: ['Image OCR', 'Image Forensic Screening', 'Whisper Audio ASR', 'Video Temporal Forensics'],
    caveat: 'Only factual statements are checked; opinions and satire are labeled honestly.',
  },
  {
    id: 'url',
    label: 'Article URL',
    icon: Globe,
    desc: 'Inspect a public news article URL via SSRF-hardened per-hop extraction.',
    willRun: ['SSRF-Safe Full Article Extraction (Title, Author, Date, Body)', 'Claim Extraction & Verification', 'Evidence Conflict Graph', 'Textual Emotion Analysis (optional)'],
    willSkip: ['Image OCR', 'Image Forensic Screening', 'Whisper Audio ASR', 'Video Temporal Forensics'],
    caveat: 'Paywalled or WAF-blocked publishers cannot be bypassed; paste article text directly if a site blocks automated reads.',
  },
  {
    id: 'news_item',
    label: 'Live News Item',
    icon: Newspaper,
    desc: 'Select an article already ingested from real English & Kannada RSS feeds.',
    willRun: ['RSS Metadata & Freshness Audit', 'Full-Article Body Extraction Attempt', 'Claim Verification & Conflict Graph', 'Textual Emotion Analysis (optional)'],
    willSkip: ['Image Forensic Screening', 'Whisper Audio ASR', 'Video Temporal Forensics'],
    caveat: 'RSS feeds are publisher articles, NOT live television broadcast streams.',
  },
  {
    id: 'image',
    label: 'Image',
    icon: ImageIcon,
    desc: 'Upload a screenshot, meme, or news frame (PNG/JPG/WEBP/BMP, up to 15 MB).',
    willRun: ['EasyOCR Text Extraction (English + Kannada)', 'Signal Forensic Screening (YuNet ONNX + JPEG ELA + Noise + EXIF)', 'Contextual Claim Verification on Extracted Text / Caption'],
    willSkip: ['Whisper Audio ASR', 'Vocal Prosody Emotion', 'Video Temporal Forensics'],
    caveat: 'Signal-level forensic screening only; neural deepfake CNN checkpoint is pending. No manipulation detected NEVER proves authenticity.',
  },
  {
    id: 'audio',
    label: 'Audio',
    icon: FileAudio,
    desc: 'Upload a speech clip or voice note (WAV/MP3/OGG/FLAC/M4A, up to 25 MB).',
    willRun: ['OpenAI Whisper Speech Transcription (Timestamped)', 'Librosa Vocal Prosody & Synchronized Audio/Text Emotion Timeline', 'Claim Verification on Transcript'],
    willSkip: ['Image OCR', 'Image Forensic Screening', 'Video Temporal Forensics'],
    caveat: 'Acoustic prosody reflects physical loudness/pitch energy, not mind-reading. No voice-clone deepfake detector is claimed.',
  },
  {
    id: 'video',
    label: 'Video',
    icon: Film,
    desc: 'Upload a short news clip or social video (MP4/MOV/WEBM/AVI/MKV, up to 25 MB).',
    willRun: ['OpenCV Stride Keyframe OCR (EN + KN)', 'FFmpeg Audio Extraction + Whisper ASR (if audio track present)', 'Video Temporal Forensic Screening (YuNet + Frame ELA)', 'Video Emotion (Audio Prosody + Facial Landmarks)', 'Claim Verification'],
    willSkip: ['Static URL Article Extraction'],
    caveat: 'Video-only clips cleanly report no_audio_track. Facial landmarks never infer internal psychological feelings.',
  },
];

const QUICK_EXAMPLES = [
  {
    label: 'EN: 18% GST Claim',
    mode: 'text',
    language: 'en',
    text: 'The Central Government has introduced an 18% GST on all savings account interest and retirement pensions in Union Budget.',
  },
  {
    label: 'KN: Union Budget Capex',
    mode: 'text',
    language: 'kn',
    text: 'ಕೇಂದ್ರ ಬಜೆಟ್ 2024 ರಲ್ಲಿ ಬಂಡವಾಳ ವೆಚ್ಚಕ್ಕಾಗಿ ರೂ 11.11 ಲಕ್ಷ ಕೋಟಿ ಮೀಸಲಿಡಲಾಗಿದೆ.',
  },
  {
    label: 'Abstention Demo (No Evidence)',
    mode: 'text',
    language: 'en',
    text: 'A floating neon castle appeared above Bengaluru airport on December 2026.',
  },
];

export default function StartInvestigationPage() {
  const [mode, setMode] = useState('text');
  const [text, setText] = useState('');
  const [url, setUrl] = useState('');
  const [newsItems, setNewsItems] = useState([]);
  const [selectedNewsId, setSelectedNewsId] = useState('');
  const [file, setFile] = useState(null);
  const [captionOrTranscript, setCaptionOrTranscript] = useState('');
  const [language, setLanguage] = useState('auto');
  const [includeEmotion, setIncludeEmotion] = useState(true);
  const [includeForensics, setIncludeForensics] = useState(true);

  const [loading, setLoading] = useState(false);
  const [abortCtrl, setAbortCtrl] = useState(null);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  const activeSpec = INPUT_MODES.find((m) => m.id === mode) || INPUT_MODES[0];

  useEffect(() => {
    if (mode === 'news_item' && newsItems.length === 0) {
      fetchLiveNews({ page: 1, page_size: 20 })
        .then((res) => {
          const items = res.items || [];
          setNewsItems(items);
          if (items.length > 0 && !selectedNewsId) {
            setSelectedNewsId(items[0].id);
          }
        })
        .catch(() => {});
    }
  }, [mode]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setResult(null);
    const ctrl = new AbortController();
    setAbortCtrl(ctrl);
    setLoading(true);
    try {
      let data;
      if (mode === 'text' || mode === 'url' || mode === 'news_item') {
        if (mode === 'text' && text.trim().length < 5) {
          throw new Error('Please enter at least 5 characters of text or a factual claim to investigate.');
        }
        if (mode === 'url' && !url.trim().startsWith('http')) {
          throw new Error('Please enter a valid public http:// or https:// article URL.');
        }
        if (mode === 'news_item' && !selectedNewsId) {
          throw new Error('No ingested live RSS news item is selected. Refresh feeds in Live News Intelligence first.');
        }
        data = await runUnifiedInvestigation({
          input_type: mode,
          text: mode === 'text' ? text.trim() : undefined,
          url: mode === 'url' ? url.trim() : undefined,
          news_item_id: mode === 'news_item' ? selectedNewsId : undefined,
          language,
          include_emotion: includeEmotion,
          signal: ctrl.signal,
        });
      } else {
        if (!file) {
          throw new Error(`Please select a ${mode} file to upload.`);
        }
        data = await runUnifiedMediaInvestigation({
          modality: mode,
          file,
          language,
          caption_or_transcript: captionOrTranscript.trim(),
          include_forensics: includeForensics,
          include_emotion: includeEmotion,
          signal: ctrl.signal,
        });
      }
      setResult(data);
    } catch (err) {
      if (err.name === 'AbortError') {
        setError('Investigation cancelled by user.');
      } else {
        setError(err.message || 'Investigation failed.');
      }
    } finally {
      setAbortCtrl(null);
      setLoading(false);
    }
  };

  const acceptAttr =
    mode === 'image'
      ? '.png,.jpg,.jpeg,.webp,.bmp,image/*'
      : mode === 'audio'
        ? '.wav,.mp3,.ogg,.flac,.m4a,.webm,audio/*'
        : '.mp4,.mov,.webm,.avi,.mkv,video/*';

  return (
    <div className="tl-stack">
      <div>
        <div className="tl-row" style={{ gap: '0.5rem', marginBottom: '0.35rem' }}>
          <span className="tl-chip" style={{ color: '#93c5fd', borderColor: 'rgba(59,130,246,0.4)' }}>
            <Sparkles size={13} /> Primary Entry Point · Unified Workflow
          </span>
        </div>
        <h1 className="tl-h1">Start Investigation</h1>
        <p className="tl-lead">
          Submit a claim, article URL, ingested RSS news item, image, audio clip, or video. TruthLens automatically routes only the relevant verification, forensic screening, and emotion modules and saves a complete auditable report.
        </p>
      </div>

      {/* Input Type Selector Tabs */}
      <section className="tl-card">
        <div className="tl-row" style={{ gap: '0.45rem', flexWrap: 'wrap', marginBottom: '1.15rem' }} role="tablist" aria-label="Investigation input type">
          {INPUT_MODES.map(({ id, label, icon: Icon }) => {
            const active = mode === id;
            return (
              <button
                key={id}
                type="button"
                role="tab"
                aria-selected={active}
                className={`tl-btn ${active ? 'tl-btn-primary' : 'tl-btn-secondary'}`}
                onClick={() => {
                  setMode(id);
                  setError('');
                  setFile(null);
                }}
                style={{ fontSize: '0.84rem', padding: '0.5rem 0.85rem' }}
              >
                <Icon size={15} /> {label}
              </button>
            );
          })}
        </div>

        <p className="tl-muted" style={{ marginBottom: '1rem', fontSize: '0.9rem' }}>
          {activeSpec.desc}
        </p>

        <form onSubmit={handleSubmit} className="tl-stack" style={{ gap: '1rem' }}>
          {mode === 'text' && (
            <div>
              <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '0.4rem' }}>
                <label htmlFor="uni-text" className="tl-label" style={{ marginBottom: 0 }}>
                  Claim, headline, or social post (English / ಕನ್ನಡ)
                </label>
                <div className="tl-row" style={{ gap: '0.35rem' }}>
                  {QUICK_EXAMPLES.map((ex) => (
                    <button
                      key={ex.label}
                      type="button"
                      className="tl-btn tl-btn-ghost"
                      style={{ fontSize: '0.75rem', padding: '0.2rem 0.55rem', minHeight: '26px', border: '1px solid var(--border-subtle)' }}
                      onClick={() => {
                        setText(ex.text);
                        setLanguage(ex.language);
                      }}
                    >
                      {ex.label}
                    </button>
                  ))}
                </div>
              </div>
              <textarea
                id="uni-text"
                className="tl-textarea"
                rows={4}
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder="Paste the factual claim or news headline to verify against primary sources..."
              />
            </div>
          )}

          {mode === 'url' && (
            <div>
              <label htmlFor="uni-url" className="tl-label">Public News Article URL</label>
              <input
                id="uni-url"
                type="url"
                className="tl-input"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://www.thehindu.com/..."
              />
              <p className="tl-muted" style={{ fontSize: '0.78rem', marginTop: '0.35rem' }}>
                Protected by SSRF per-hop redirect validation. Private IPs, localhost, and internal addresses are blocked.
              </p>
            </div>
          )}

          {mode === 'news_item' && (
            <div>
              <label htmlFor="uni-news" className="tl-label">Select an Ingested Live RSS News Article</label>
              {newsItems.length === 0 ? (
                <div className="tl-banner tl-banner-info">
                  <Info size={16} />
                  <span>No RSS articles cached yet. Open <strong>Live News Intelligence</strong> and click <strong>Refresh Live Feeds</strong> first.</span>
                </div>
              ) : (
                <select
                  id="uni-news"
                  className="tl-select"
                  value={selectedNewsId}
                  onChange={(e) => setSelectedNewsId(e.target.value)}
                >
                  {newsItems.map((it) => (
                    <option key={it.id} value={it.id}>
                      [{it.language?.toUpperCase()}] {it.publisher} — {it.title?.slice(0, 110)}
                    </option>
                  ))}
                </select>
              )}
            </div>
          )}

          {(mode === 'image' || mode === 'audio' || mode === 'video') && (
            <div className="tl-stack" style={{ gap: '0.85rem' }}>
              <div>
                <label htmlFor="uni-file" className="tl-label">Upload {mode.toUpperCase()} File</label>
                <input
                  id="uni-file"
                  type="file"
                  accept={acceptAttr}
                  className="tl-input"
                  onChange={(e) => setFile(e.target.files?.[0] || null)}
                />
                {file && (
                  <div className="tl-muted" style={{ fontSize: '0.8rem', marginTop: '0.3rem' }}>
                    Selected: <strong>{file.name}</strong> ({(file.size / 1024).toFixed(1)} KB)
                  </div>
                )}
              </div>
              <div>
                <label htmlFor="uni-cap" className="tl-label">
                  Optional Context ({mode === 'image' ? 'Image caption or circulating claim' : 'Known transcript excerpt (fallback if speech is unclear)'})
                </label>
                <input
                  id="uni-cap"
                  type="text"
                  className="tl-input"
                  value={captionOrTranscript}
                  onChange={(e) => setCaptionOrTranscript(e.target.value)}
                  placeholder="Optional accompanying claim or transcript..."
                />
              </div>
            </div>
          )}

          {/* Options Row */}
          <div className="tl-row" style={{ gap: '1rem', flexWrap: 'wrap', alignItems: 'center', paddingTop: '0.25rem' }}>
            <div>
              <label htmlFor="uni-lang" className="tl-label" style={{ marginBottom: '0.25rem' }}>Language</label>
              <select id="uni-lang" className="tl-select" value={language} onChange={(e) => setLanguage(e.target.value)} style={{ minWidth: '170px' }}>
                <option value="auto">Auto-detect (EN / ಕನ್ನಡ)</option>
                <option value="en">English</option>
                <option value="kn">ಕನ್ನಡ (Kannada)</option>
              </select>
            </div>

            <label className="tl-row" style={{ gap: '0.45rem', cursor: 'pointer', marginTop: '1.1rem' }}>
              <input type="checkbox" checked={includeEmotion} onChange={(e) => setIncludeEmotion(e.target.checked)} />
              <Activity size={15} /> Include Emotion Analysis
            </label>

            {(mode === 'image' || mode === 'video') && (
              <label className="tl-row" style={{ gap: '0.45rem', cursor: 'pointer', marginTop: '1.1rem' }}>
                <input type="checkbox" checked={includeForensics} onChange={(e) => setIncludeForensics(e.target.checked)} />
                <ScanFace size={15} /> Include Signal Forensic Screening
              </label>
            )}
          </div>

          {/* Transparent Pre-Flight Module Plan */}
          <div className="tl-card-subtle" style={{ padding: '0.9rem 1rem' }}>
            <div className="tl-grid-2" style={{ gap: '0.85rem' }}>
              <div>
                <div style={{ fontSize: '0.78rem', fontWeight: 700, color: '#34d399', marginBottom: '0.35rem' }}>
                  <CheckCircle2 size={13} style={{ verticalAlign: '-2px', marginRight: '4px' }} />
                  MODULES THAT WILL RUN
                </div>
                <ul style={{ margin: 0, paddingLeft: '1.1rem', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                  {activeSpec.willRun.map((m) => <li key={m}>{m}</li>)}
                </ul>
              </div>
              <div>
                <div style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--text-muted)', marginBottom: '0.35rem' }}>
                  INTENTIONALLY SKIPPED (IRRELEVANT FOR {mode.toUpperCase()})
                </div>
                <ul style={{ margin: 0, paddingLeft: '1.1rem', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                  {activeSpec.willSkip.map((m) => <li key={m}>{m}</li>)}
                </ul>
              </div>
            </div>
            <div style={{ marginTop: '0.65rem', paddingTop: '0.55rem', borderTop: '1px solid var(--border-subtle)', fontSize: '0.79rem', color: '#fbbf24' }}>
              <ShieldAlert size={13} style={{ verticalAlign: '-2px', marginRight: '5px' }} />
              <strong>Honest Scope:</strong> {activeSpec.caveat}
            </div>
          </div>

          <div className="tl-row" style={{ gap: '0.6rem', flexWrap: 'wrap' }}>
            <button type="submit" className="tl-btn tl-btn-primary" disabled={loading} aria-busy={loading}>
              {loading ? (
                <>
                  <Loader2 size={16} className="tl-spin" /> Running Selected Verification Modules...
                </>
              ) : (
                <>
                  {mode === 'image' || mode === 'audio' || mode === 'video' ? <Upload size={16} /> : <FileSearch size={16} />}
                  Start Unified Investigation
                </>
              )}
            </button>
            {loading && abortCtrl && (
              <button
                type="button"
                className="tl-btn tl-btn-danger"
                onClick={() => abortCtrl.abort()}
              >
                Cancel Investigation
              </button>
            )}
          </div>
        </form>
      </section>

      {error && (
        <div className="tl-banner tl-banner-error" role="alert">
          <AlertCircle size={18} style={{ flexShrink: 0, marginTop: '2px' }} />
          <div>
            <strong>Could not complete investigation:</strong> {error}
            <div style={{ fontSize: '0.82rem', marginTop: '0.25rem', opacity: 0.9 }}>
              Recovery tip: Check that your input meets format/size limits, or switch to the <strong>Text / Claim</strong> tab to paste the claim directly.
            </div>
          </div>
        </div>
      )}

      {result && (
        <InvestigationResultView
          investigation={result}
          onReviewAdded={(rev) =>
            setResult((prev) => ({
              ...prev,
              human_reviews: [rev, ...(prev?.human_reviews || [])],
            }))
          }
        />
      )}
    </div>
  );
}
