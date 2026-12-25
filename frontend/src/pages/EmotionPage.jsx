import React, { useEffect, useState } from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import {
  Activity,
  AlertCircle,
  Download,
  Eye,
  FileText,
  Film,
  Info,
  Loader2,
  Mic,
  Smile,
  Upload,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  analyzeAudioEmotion,
  analyzeTextEmotion,
  analyzeVideoEmotion,
  fetchEmotionHistory,
} from '../services/api';
import { AnimatedCard, AnimatedExpandPanel, EMOTION_22_COLORS, getEmotionColor } from '../components/motion/MotionPrimitives';

const EMO_COLORS = EMOTION_22_COLORS;

function FrequencySpectrumBar({ spectrum = [], reduced = false }) {
  if (!spectrum.length) return null;
  return (
    <div style={{ padding: '0.75rem', background: '#070c17', borderRadius: '10px', border: '1px solid var(--border-subtle)' }}>
      <div className="tl-muted" style={{ marginBottom: '0.4rem', fontSize: '0.74rem' }}>
        Measured STFT Audio Frequency Spectrum ({spectrum.length} bands)
      </div>
      <div style={{ display: 'flex', alignItems: 'flex-end', gap: '4px', height: '54px' }}>
        {spectrum.map((b, i) => (
          <motion.div
            key={b.band_hz || i}
            title={`${b.band_hz} Hz: ${Math.round(b.energy * 100)}%`}
            initial={reduced ? false : { scaleY: 0.1 }}
            animate={{ scaleY: 1 }}
            transition={{ duration: reduced ? 0 : 0.3, delay: reduced ? 0 : i * 0.02 }}
            style={{
              flex: 1,
              height: `${Math.max(10, Math.round(b.energy * 100))}%`,
              background: 'linear-gradient(180deg, #a78bfa, #3b82f6)',
              borderRadius: '3px 3px 0 0',
              transformOrigin: 'bottom',
            }}
          />
        ))}
      </div>
    </div>
  );
}

function WaveformBar({ envelope = [], reduced = false }) {
  if (!envelope.length) return null;
  return (
    <div style={{ padding: '0.85rem', background: '#070c17', borderRadius: '10px', border: '1px solid var(--border-subtle)' }}>
      <div className="tl-muted" style={{ marginBottom: '0.45rem', fontSize: '0.76rem' }}>
        Measured Audio RMS Waveform Envelope ({envelope.length} time buckets)
      </div>
      <div style={{ display: 'flex', alignItems: 'center', gap: '2px', height: '68px' }}>
        {envelope.map((v, i) => (
          <motion.div
            key={i}
            initial={reduced ? false : { scaleY: 0.15, opacity: 0.4 }}
            animate={{ scaleY: 1, opacity: 0.88 }}
            transition={{ duration: reduced ? 0 : 0.25, delay: reduced ? 0 : Math.min(i * 0.004, 0.3) }}
            style={{
              flex: 1,
              height: `${Math.max(8, Math.round(v * 100))}%`,
              background: v > 0.72 ? '#f59e0b' : '#3b82f6',
              borderRadius: '2px',
              transformOrigin: 'center',
            }}
          />
        ))}
      </div>
    </div>
  );
}

export default function EmotionPage() {
  const reduced = useReducedMotion();
  const [mode, setMode] = useState('text'); // 'text' | 'audio' | 'video'
  const [text, setText] = useState('');
  const [file, setFile] = useState(null);
  const [transcript, setTranscript] = useState('');
  const [language, setLanguage] = useState('auto');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [showLimitations, setShowLimitations] = useState(false);

  const loadHistory = () => fetchEmotionHistory(15).then(setHistory).catch(() => {});
  useEffect(() => { loadHistory(); }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    setResult(null);
    try {
      let res;
      if (mode === 'text') {
        res = await analyzeTextEmotion({ text, title: text.slice(0, 80) });
      } else if (mode === 'audio') {
        res = await analyzeAudioEmotion({ file, transcript, language });
      } else {
        res = await analyzeVideoEmotion({ file, transcript, language });
      }
      setResult(res);
      loadHistory();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const chartData =
    result && result.combined_tone?.available
      ? Object.entries(result.combined_tone.active_distribution || result.combined_tone.distribution || {})
          .filter(([, val]) => val > 0)
          .sort((a, b) => b[1] - a[1])
          .slice(0, 10)
          .map(([name, val]) => ({
            name,
            score: Math.round(val * 100),
          }))
      : [];

  const downloadJson = () => {
    if (!result) return;
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${result.analysis_id || 'emotion_report'}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const downloadCsv = () => {
    if (!result) return;
    const rows = [
      ['analysis_id', 'modality', 'status', 'dominant_emotion', 'sentiment', 'notes'],
      [
        result.analysis_id || '',
        'textual_emotion',
        result.textual_emotion?.status || (result.textual_emotion?.available ? 'ok' : 'unavailable'),
        result.textual_emotion?.dominant_emotion || 'UNAVAILABLE',
        result.textual_emotion?.sentiment || '',
        (result.textual_emotion?.reason || result.textual_emotion?.model_used || '').replace(/,/g, ';'),
      ],
      [
        result.analysis_id || '',
        'vocal_emotion',
        result.vocal_emotion?.status || (result.vocal_emotion?.available ? 'ok' : 'unavailable'),
        result.vocal_emotion?.dominant_emotion || 'UNAVAILABLE',
        '',
        (result.vocal_emotion?.reason || '').replace(/,/g, ';'),
      ],
      [
        result.analysis_id || '',
        'facial_expression_estimate',
        result.facial_expression_estimate?.status || (result.facial_expression_estimate?.available ? 'ok' : 'unavailable'),
        result.facial_expression_estimate?.available ? 'OBSERVABLE_LANDMARKS_ONLY' : 'UNAVAILABLE',
        '',
        (result.facial_expression_estimate?.reason || result.facial_expression_estimate?.disclaimer || '').replace(/,/g, ';'),
      ],
    ];
    const csv = rows.map((r) => r.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${result.analysis_id || 'emotion_report'}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const textual = result?.textual_emotion || { available: false, status: 'not_provided' };
  const vocal = result?.vocal_emotion || { available: false, status: 'not_provided' };
  const facial = result?.facial_expression_estimate || { available: false, status: 'not_provided' };

  return (
    <div className="tl-stack" style={{ gap: '1.35rem' }}>
      <motion.div
        initial={reduced ? false : { opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: reduced ? 0 : 0.24 }}
      >
        <div className="tl-row" style={{ flexWrap: 'wrap', gap: '0.45rem', marginBottom: '0.4rem' }}>
          <span className="tl-chip" style={{ background: 'rgba(236, 72, 153, 0.14)', color: '#f9a8d4', borderColor: 'rgba(236, 72, 153, 0.35)' }}>
            <Smile size={12} aria-hidden="true" /> Standalone Emotion Intelligence
          </span>
          <span className="tl-chip" style={{ fontSize: '0.72rem' }}>
            22-Category Multi-Label · Zero Truth Verdicts · 3 Separated Modalities
          </span>
        </div>
        <h1 className="tl-h1" style={{ marginBottom: '0.35rem' }}>Emotion Intelligence</h1>
        <p className="tl-lead" style={{ margin: 0 }}>
          Multi-label emotional analysis across English, Kannada, and code-mixed content — displaying detected emotions dynamically per analysis while keeping textual, vocal, and facial outputs strictly separate.
        </p>
      </motion.div>

      <div className="tl-banner tl-banner-info">
        <Info size={18} style={{ flexShrink: 0, marginTop: '2px' }} />
        <span>
          <strong>Strict Analytical Separation:</strong> Emotion Intelligence does <strong>not</strong> verify facts or generate truth verdicts. Missing or unavailable modalities are never silently defaulted to Neutral, and facial-expression estimates never diagnose internal mental states.
        </span>
      </div>

      {/* Input Workspace */}
      <AnimatedCard delay={0.04}>
        <div className="tl-tabs" role="tablist" aria-label="Emotion analysis input modality" style={{ marginBottom: '1rem', flexWrap: 'wrap' }}>
          <button type="button" role="tab" aria-selected={mode === 'text'} className={`tl-tab ${mode === 'text' ? 'active' : ''}`} onClick={() => { setMode('text'); setError(''); }}>
            <FileText size={15} /> Text (EN / ಕನ್ನಡ / Mixed)
          </button>
          <button type="button" role="tab" aria-selected={mode === 'audio'} className={`tl-tab ${mode === 'audio' ? 'active' : ''}`} onClick={() => { setMode('audio'); setFile(null); setError(''); }}>
            <Mic size={15} /> Audio Waveform &amp; Prosody
          </button>
          <button type="button" role="tab" aria-selected={mode === 'video'} className={`tl-tab ${mode === 'video' ? 'active' : ''}`} onClick={() => { setMode('video'); setFile(null); setError(''); }}>
            <Film size={15} /> Video (Audio + Facial Cues)
          </button>
        </div>

        <form onSubmit={handleSubmit} className="tl-stack">
          {mode === 'text' ? (
            <div>
              <label htmlFor="emo-text" className="tl-label">News headline, transcript, or social-media text</label>
              <textarea
                id="emo-text"
                className="tl-textarea"
                rows={4}
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder="Paste English, Kannada (ಕನ್ನಡ), or code-mixed text..."
                required
                minLength={3}
              />
            </div>
          ) : (
            <>
              <label className="tl-dropzone" htmlFor="emo-file">
                <Upload size={26} color="#f472b6" style={{ marginBottom: '0.5rem' }} />
                <div style={{ fontWeight: 600 }}>
                  {file ? `${file.name} (${(file.size / 1024).toFixed(1)} KB)` : `Select ${mode === 'audio' ? 'audio (WAV, MP3, OGG, FLAC)' : 'video (MP4, MOV, WEBM)'} file`}
                </div>
                <input
                  id="emo-file"
                  type="file"
                  accept={mode === 'audio' ? '.wav,.mp3,.ogg,.flac,.m4a,audio/*' : '.mp4,.mov,.webm,.avi,video/*'}
                  style={{ display: 'none' }}
                  onChange={(e) => setFile(e.target.files?.[0] || null)}
                />
              </label>

              <div className="tl-grid-2">
                <div>
                  <label htmlFor="emo-tr" className="tl-label">Optional transcript (reported separately from vocal prosody)</label>
                  <input id="emo-tr" className="tl-input" value={transcript} onChange={(e) => setTranscript(e.target.value)} placeholder="Optional transcript text..." />
                </div>
                <div>
                  <label htmlFor="emo-lang" className="tl-label">Language</label>
                  <select id="emo-lang" className="tl-select" value={language} onChange={(e) => setLanguage(e.target.value)}>
                    <option value="auto">Auto-detect</option>
                    <option value="en">English</option>
                    <option value="kn">ಕನ್ನಡ (Kannada)</option>
                  </select>
                </div>
              </div>
            </>
          )}

          {error && <div className="tl-banner tl-banner-error" role="alert"><AlertCircle size={18} /> <span>{error}</span></div>}

          <div className="tl-row" style={{ justifyContent: 'flex-end' }}>
            <button type="submit" className="tl-btn tl-btn-primary" disabled={loading || (mode === 'text' ? !text.trim() : !file)}>
              {loading ? <Loader2 size={16} className="tl-spin" /> : <Activity size={16} />}
              {loading ? 'Analyzing Emotional Signals…' : 'Run Emotion Intelligence'}
            </button>
          </div>
        </form>
      </AnimatedCard>

      {/* Modality-Separated Results */}
      {result && (
        <motion.div
          className="tl-stack"
          style={{ gap: '1rem' }}
          initial={reduced ? false : { opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: reduced ? 0 : 0.24 }}
        >
          {/* Header & Export Bar */}
          <AnimatedCard>
            <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.6rem', marginBottom: '0.85rem' }}>
              <div className="tl-row" style={{ flexWrap: 'wrap', gap: '0.45rem' }}>
                <span
                  className="tl-chip"
                  style={{
                    fontSize: '0.86rem',
                    padding: '0.32rem 0.78rem',
                    color: '#e2e8f0',
                    borderColor: EMO_COLORS[result.combined_tone?.dominant_emotion] || '#64748b',
                  }}
                >
                  {result.combined_tone?.available
                    ? <>Summary Tone: <strong>{result.combined_tone.dominant_emotion}</strong></>
                    : <>Summary Tone: <strong>Unavailable (No Neutral Fallback)</strong></>}
                </span>
                <span className="tl-chip" style={{ fontSize: '0.72rem' }}>
                  Truth Verdict Generated: None
                </span>
              </div>
              <div className="tl-row" style={{ gap: '0.45rem' }}>
                <button type="button" className="tl-btn tl-btn-secondary" style={{ minHeight: '32px', fontSize: '0.8rem' }} onClick={downloadJson}>
                  <Download size={14} /> Export JSON
                </button>
                <button type="button" className="tl-btn tl-btn-ghost" style={{ minHeight: '32px', fontSize: '0.8rem' }} onClick={downloadCsv}>
                  <Download size={14} /> Export CSV
                </button>
              </div>
            </div>

            <p className="tl-muted" style={{ margin: '0 0 0.85rem', fontSize: '0.83rem' }}>
              {result.combined_tone?.note}
            </p>

            {/* Distribution Chart ONLY when validated modalities exist */}
            {chartData.length > 0 && (
              <div style={{ width: '100%', height: 215 }}>
                <ResponsiveContainer>
                  <BarChart data={chartData} margin={{ top: 8, right: 12, left: -16, bottom: 8 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                    <XAxis dataKey="name" tick={{ fill: '#cbd5e1', fontSize: 11 }} />
                    <YAxis unit="%" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                    <Tooltip contentStyle={{ background: '#0d1424', border: '1px solid rgba(148,163,184,0.25)', borderRadius: 8 }} />
                    <Bar dataKey="score" radius={[6, 6, 0, 0]} isAnimationActive={!reduced}>
                      {chartData.map((d) => <Cell key={d.name} fill={EMO_COLORS[d.name] || '#3b82f6'} />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </AnimatedCard>

          {/* ALWAYS Display All 3 Separate Modality Cards (Part 3D) */}
          <section className="tl-grid-3" aria-label="Three separate emotion modalities" style={{ alignItems: 'start' }}>
            {/* 1. Textual Emotion Estimate */}
            <AnimatedCard delay={0.05} style={{ borderTop: '3px solid #3b82f6' }}>
              <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                <div className="tl-row" style={{ gap: '0.4rem' }}>
                  <FileText size={16} color="#60a5fa" />
                  <strong>1. Textual Emotion Estimate</strong>
                </div>
                <span className="tl-chip" style={{ fontSize: '0.7rem' }}>
                  {textual.available ? textual.dominant_emotion : (textual.status || 'not_provided')}
                </span>
              </div>
              {textual.available ? (
                <div className="tl-stack" style={{ gap: '0.55rem' }}>
                  <div className="tl-row" style={{ flexWrap: 'wrap', gap: '0.35rem' }}>
                    <span className="tl-chip" style={{ fontSize: '0.72rem' }}>Language: {textual.language?.name || textual.language?.code}</span>
                    {textual.sentiment && <span className="tl-chip" style={{ fontSize: '0.72rem' }}>Sentiment: {textual.sentiment}</span>}
                    {textual.emotional_intensity && (
                      <span className="tl-chip" style={{ fontSize: '0.72rem' }}>
                        Intensity: {textual.emotional_intensity.band} ({Math.round(textual.emotional_intensity.score * 100)}%)
                      </span>
                    )}
                    {textual.subjectivity && (
                      <span className="tl-chip" style={{ fontSize: '0.72rem' }}>
                        Subjectivity: {textual.subjectivity.label.replace(/_/g, ' ')}
                      </span>
                    )}
                  </div>
                  {(textual.secondary_emotions || []).length > 0 && (
                    <div className="tl-row" style={{ flexWrap: 'wrap', gap: '0.3rem', fontSize: '0.72rem' }}>
                      <span className="tl-muted">Secondary Emotions:</span>
                      {textual.secondary_emotions.map((se) => (
                        <span key={se} className="tl-chip" style={{ borderColor: getEmotionColor(se), color: getEmotionColor(se), fontSize: '0.7rem' }}>
                          {se}
                        </span>
                      ))}
                    </div>
                  )}
                  {(textual.segments || []).slice(0, 4).map((seg) => (
                    <div key={seg.segment_index} className="tl-card-subtle" style={{ fontSize: '0.82rem' }}>
                      <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '0.25rem' }}>
                        <span className="tl-mono tl-muted">Segment #{seg.segment_index + 1}</span>
                        <span className="tl-chip" style={{ fontSize: '0.7rem', borderColor: EMO_COLORS[seg.dominant_emotion] }}>{seg.dominant_emotion}</span>
                      </div>
                      <p style={{ margin: '0 0 0.3rem' }}>{seg.text}</p>
                      {(seg.matched_cues || []).length > 0 && (
                        <div className="tl-row" style={{ flexWrap: 'wrap', gap: '0.25rem' }}>
                          {seg.matched_cues.slice(0, 5).map((c, ci) => (
                            <span key={ci} className="tl-chip" style={{ fontSize: '0.68rem' }}>“{c.term}” → {c.emotion}</span>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                  {(textual.uncertainty_notes || []).length > 0 && (
                    <p className="tl-muted" style={{ margin: 0, fontSize: '0.76rem' }}>
                      Uncertainty: {textual.uncertainty_notes[0]}
                    </p>
                  )}
                </div>
              ) : (
                <p className="tl-muted" style={{ margin: 0, fontSize: '0.83rem' }}>
                  {textual.reason || 'Not provided for this input. No Neutral score fabricated.'}
                </p>
              )}
            </AnimatedCard>

            {/* 2. Vocal Emotion Estimate */}
            <AnimatedCard delay={0.09} style={{ borderTop: '3px solid #f59e0b' }}>
              <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                <div className="tl-row" style={{ gap: '0.4rem' }}>
                  <Mic size={16} color="#fbbf24" />
                  <strong>2. Vocal Emotion Estimate</strong>
                </div>
                <span className="tl-chip" style={{ fontSize: '0.7rem' }}>
                  {vocal.available ? vocal.dominant_emotion : (vocal.status || 'not_provided')}
                </span>
              </div>
              {vocal.available ? (
                <div className="tl-stack" style={{ gap: '0.55rem' }}>
                  <div className="tl-mono tl-muted" style={{ fontSize: '0.76rem' }}>
                    Duration: {vocal.duration_seconds}s · Prosody windows: {(vocal.timeline || []).length}
                  </div>
                  <WaveformBar envelope={vocal.waveform_envelope} reduced={reduced} />
                  <FrequencySpectrumBar spectrum={vocal.frequency_spectrum} reduced={reduced} />
                  {(vocal.timeline || []).slice(0, 5).map((seg, i) => (
                    <div key={i} className="tl-card-subtle" style={{ fontSize: '0.8rem' }}>
                      <div className="tl-row" style={{ justifyContent: 'space-between', gap: '0.35rem' }}>
                        <span className="tl-mono" style={{ color: '#93c5fd', fontWeight: 700 }}>{seg.time_range}</span>
                        <span className="tl-chip" style={{ fontSize: '0.7rem', borderColor: EMO_COLORS[seg.emotion] }}>{seg.emotion}</span>
                      </div>
                      <div className="tl-muted" style={{ marginTop: '0.2rem' }}>
                        {seg.cue_description} ({seg.metrics?.loudness_db} dB · ΔF0 {seg.metrics?.pitch_std_hz} Hz)
                      </div>
                    </div>
                  ))}
                  {/* Speech transcription displayed strictly separately from vocal prosody */}
                  {result.transcription && (
                    <div className="tl-card-subtle" style={{ borderLeft: '2px solid #06b6d4', fontSize: '0.8rem' }}>
                      <strong style={{ fontSize: '0.78rem' }}>Separate Speech Transcription ({result.transcription.status})</strong>
                      <p className="tl-muted" style={{ margin: '0.25rem 0 0' }}>
                        {result.transcription.full_text || result.transcription.reason || 'No speech transcript extracted.'}
                      </p>
                    </div>
                  )}
                </div>
              ) : (
                <p className="tl-muted" style={{ margin: 0, fontSize: '0.83rem' }}>
                  {vocal.reason || 'No audio signal provided for vocal prosody analysis. No Neutral score fabricated.'}
                </p>
              )}
            </AnimatedCard>

            {/* 3. Visible Facial-Expression Estimate */}
            <AnimatedCard delay={0.13} style={{ borderTop: '3px solid #ec4899' }}>
              <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                <div className="tl-row" style={{ gap: '0.4rem' }}>
                  <Eye size={16} color="#f472b6" />
                  <strong>3. Visible Facial-Expression Estimate</strong>
                </div>
                <span className="tl-chip" style={{ fontSize: '0.7rem' }}>
                  {facial.available ? 'Observable Cues Only' : (facial.status || 'not_provided')}
                </span>
              </div>
              {facial.available ? (
                <div className="tl-stack" style={{ gap: '0.55rem' }}>
                  <div className="tl-mono tl-muted" style={{ fontSize: '0.78rem' }}>
                    Sampled {facial.frames_sampled} frame(s) · Faces detected in {facial.frames_with_faces} frame(s)
                  </div>
                  <p className="tl-muted" style={{ margin: 0, fontSize: '0.81rem' }}>
                    {facial.disclaimer}
                  </p>
                  {(facial.timeline || []).slice(0, 5).map((fr, idx) => (
                    <div key={idx} className="tl-card-subtle tl-row" style={{ justifyContent: 'space-between', fontSize: '0.78rem' }}>
                      <span className="tl-mono" style={{ color: '#f9a8d4' }}>{fr.timestamp_sec}s</span>
                      <span>Faces: {fr.faces_detected} · {fr.observable_cue || fr.note || 'Landmark frame'}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="tl-muted" style={{ margin: 0, fontSize: '0.83rem' }}>
                  {facial.reason || 'No video stream provided for facial-expression observation. Never infers internal psychological state.'}
                </p>
              )}
            </AnimatedCard>
          </section>

          {/* Model Limitations Panel */}
          <AnimatedCard delay={0.15}>
            <div className="tl-row" style={{ justifyContent: 'space-between' }}>
              <strong>Model Limitations &amp; Ethics Notice</strong>
              <button type="button" className="tl-btn tl-btn-ghost" style={{ minHeight: '28px', fontSize: '0.78rem' }} onClick={() => setShowLimitations((v) => !v)}>
                {showLimitations ? 'Hide' : 'Read Limitations'}
              </button>
            </div>
            <AnimatedExpandPanel open={showLimitations}>
              <ul className="tl-muted" style={{ margin: '0.55rem 0 0', paddingLeft: '1.2rem', fontSize: '0.82rem' }}>
                {(result.model_limitations || []).map((l, i) => <li key={i}>{l}</li>)}
              </ul>
            </AnimatedExpandPanel>
          </AnimatedCard>
        </motion.div>
      )}

      {/* Analysis History */}
      <AnimatedCard delay={0.12}>
        <h2 className="tl-h2" style={{ marginTop: 0 }}>Persisted Emotion Analyses ({history.length})</h2>
        {history.length === 0 ? (
          <div className="tl-card-subtle tl-muted">No emotion analyses saved yet.</div>
        ) : (
          <div className="tl-table-wrap">
            <table className="tl-table">
              <thead>
                <tr><th>ID</th><th>Title</th><th>Modalities</th><th>Summary Tone</th><th>Date</th></tr>
              </thead>
              <tbody>
                {history.map((h) => (
                  <tr key={h.id}>
                    <td className="tl-mono">{h.id}</td>
                    <td>{h.title}</td>
                    <td>{(h.modalities || []).map((m) => <span key={m} className="tl-chip" style={{ marginRight: 4, fontSize: '0.7rem' }}>{m}</span>)}</td>
                    <td><span className="tl-chip" style={{ borderColor: EMO_COLORS[h.dominant_emotion] || '#64748b', fontSize: '0.72rem' }}>{h.dominant_emotion}</span></td>
                    <td className="tl-mono tl-muted">{new Date(h.created_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </AnimatedCard>
    </div>
  );
}
