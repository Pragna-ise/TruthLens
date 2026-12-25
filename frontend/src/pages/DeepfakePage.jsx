import React, { useEffect, useState } from 'react';
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Download,
  Film,
  Image as ImageIcon,
  Info,
  Loader2,
  ScanFace,
  ShieldQuestion,
  Upload,
} from 'lucide-react';
import {
  analyzeDeepfakeImage,
  analyzeDeepfakeVideo,
  fetchDeepfakeCapabilities,
  fetchDeepfakeHistory,
} from '../services/api';

const FORENSIC_BADGES = {
  POTENTIAL_MANIPULATION_DETECTED: { label: 'Potential Manipulation Signals Detected', color: '#fca5a5', bg: 'rgba(239,68,68,0.16)', border: 'rgba(239,68,68,0.44)', Icon: AlertTriangle },
  NO_MANIPULATION_DETECTED_BY_SIGNALS: { label: 'No Manipulation Detected by Selected Signals', color: '#6ee7b7', bg: 'rgba(16,185,129,0.14)', border: 'rgba(16,185,129,0.4)', Icon: CheckCircle2 },
  INCONCLUSIVE: { label: 'Inconclusive', color: '#fcd34d', bg: 'rgba(245,158,11,0.15)', border: 'rgba(245,158,11,0.42)', Icon: ShieldQuestion },
  UNSUPPORTED_INPUT: { label: 'Unsupported Input', color: '#cbd5e1', bg: 'rgba(148,163,184,0.14)', border: 'rgba(148,163,184,0.35)', Icon: AlertCircle },
};

export default function DeepfakePage() {
  const [mode, setMode] = useState('image'); // 'image' | 'video'
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);
  const [caps, setCaps] = useState(null);
  const [history, setHistory] = useState([]);

  const loadMeta = () => {
    fetchDeepfakeCapabilities().then(setCaps).catch(() => {});
    fetchDeepfakeHistory(15).then(setHistory).catch(() => {});
  };

  useEffect(() => {
    loadMeta();
  }, []);

  const handleFileChange = (f) => {
    setFile(f);
    setResult(null);
    setError('');
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(f ? URL.createObjectURL(f) : '');
  };

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (!file) return;
    setLoading(true);
    setError('');
    setResult(null);
    try {
      if (mode === 'image') {
        const res = await analyzeDeepfakeImage(file);
        setResult(res);
      } else {
        const resp = await analyzeDeepfakeVideo(file, true);
        setResult(resp.result || resp);
      }
      loadMeta();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const downloadReport = () => {
    if (!result) return;
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${result.analysis_id || 'deepfake_report'}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const badge = result ? (FORENSIC_BADGES[result.verdict] || FORENSIC_BADGES.INCONCLUSIVE) : null;

  return (
    <div className="tl-stack">
      <div>
        <div className="tl-row" style={{ gap: '0.5rem', marginBottom: '0.35rem' }}>
          <span className="tl-chip" style={{ color: '#fcd34d', borderColor: 'rgba(245,158,11,0.4)' }}>
            Signal-Level Forensic Screening · Neural Deepfake Classifier Pending
          </span>
        </div>
        <h1 className="tl-h1">Media Forensic Screening &amp; Deepfake Readiness</h1>
        <p className="tl-lead">
          Inspect images and videos with OpenCV YuNet ONNX face detection, JPEG Error Level Analysis (ELA) heatmaps, spatial high-frequency noise audits, EXIF software inspection, and multi-frame temporal consistency. Signal heuristics are strictly separated from neural deepfake classification.
        </p>
      </div>

      <div className="tl-banner tl-banner-info">
        <Info size={18} style={{ flexShrink: 0, marginTop: '2px' }} />
        <div>
          <strong>Honest Forensic Scope:</strong> Signal-level forensics (ELA, noise-floor variance, face-boundary sharpness, temporal flicker) are distinct from a trained FaceForensics++ neural deepfake CNN. Absence of detected anomalies <strong>never</strong> proves a media file is authentic.
          {caps && !caps.neural_face_manipulation_classifier?.available && (
            <div className="tl-mono" style={{ marginTop: '0.35rem', opacity: 0.9 }}>
              Neural classifier status: {caps.neural_face_manipulation_classifier.status} — {caps.neural_face_manipulation_classifier.integration_path}
            </div>
          )}
        </div>
      </div>

      <section className="tl-card">
        <div className="tl-tabs" style={{ marginBottom: '1rem' }}>
          <button type="button" className={`tl-tab ${mode === 'image' ? 'active' : ''}`} onClick={() => { setMode('image'); handleFileChange(null); }}>
            <ImageIcon size={15} /> Image Forensics
          </button>
          <button type="button" className={`tl-tab ${mode === 'video' ? 'active' : ''}`} onClick={() => { setMode('video'); handleFileChange(null); }}>
            <Film size={15} /> Video Temporal Scan
          </button>
        </div>

        <form onSubmit={handleAnalyze} className="tl-stack">
          <label className="tl-dropzone" htmlFor="df-upload">
            <Upload size={26} color="#60a5fa" style={{ marginBottom: '0.5rem' }} />
            <div style={{ fontWeight: 600 }}>
              {file ? `${file.name} (${(file.size / 1024).toFixed(1)} KB)` : mode === 'image' ? 'Drop or select an image (PNG, JPG, WEBP)' : 'Drop or select a video clip (MP4, MOV, WEBM, AVI)'}
            </div>
            <div className="tl-muted">Validated by extension, MIME type, size limit, and magic bytes.</div>
            <input
              id="df-upload"
              type="file"
              accept={mode === 'image' ? '.png,.jpg,.jpeg,.webp,.bmp,image/*' : '.mp4,.mov,.webm,.avi,.mkv,video/*'}
              style={{ display: 'none' }}
              onChange={(e) => handleFileChange(e.target.files?.[0] || null)}
            />
          </label>

          {previewUrl && (
            <div className="tl-card-subtle" style={{ textAlign: 'center' }}>
              {mode === 'image' ? (
                <img src={previewUrl} alt="Upload preview" style={{ maxHeight: '240px', maxWidth: '100%', borderRadius: '8px' }} />
              ) : (
                <video src={previewUrl} controls style={{ maxHeight: '240px', maxWidth: '100%', borderRadius: '8px' }} />
              )}
            </div>
          )}

          {error && (
            <div className="tl-banner tl-banner-error" role="alert">
              <AlertCircle size={18} style={{ flexShrink: 0, marginTop: '2px' }} />
              <span>{error}</span>
            </div>
          )}

          <div className="tl-row" style={{ justifyContent: 'flex-end' }}>
            <button type="submit" className="tl-btn tl-btn-primary" disabled={!file || loading}>
              {loading ? <Loader2 size={16} className="tl-spin" /> : <ScanFace size={16} />}
              {loading ? 'Running Forensic Analysis...' : `Analyze ${mode === 'image' ? 'Image' : 'Video'}`}
            </button>
          </div>
        </form>
      </section>

      {result && badge && (
        <div className="tl-stack">
          <section className="tl-card">
            <div className="tl-row" style={{ justifyContent: 'space-between', marginBottom: '0.85rem' }}>
              <span
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '0.45rem',
                  padding: '0.45rem 0.95rem',
                  borderRadius: '999px',
                  fontWeight: 700,
                  color: badge.color,
                  background: badge.bg,
                  border: `1px solid ${badge.border}`,
                }}
              >
                <badge.Icon size={17} /> {badge.label}
              </span>
              <button type="button" className="tl-btn tl-btn-secondary" onClick={downloadReport}>
                <Download size={15} /> Download JSON Report
              </button>
            </div>

            <p style={{ margin: '0 0 0.85rem', color: 'var(--text-secondary)' }}>{result.summary}</p>

            {(result.anomaly_flags || []).length > 0 && (
              <div className="tl-banner tl-banner-warning" style={{ marginBottom: '0.9rem' }}>
                <div>
                  <strong>Flagged Signal Anomalies:</strong>
                  <ul style={{ margin: '0.35rem 0 0', paddingLeft: '1.2rem' }}>
                    {result.anomaly_flags.map((f, i) => <li key={i}>{f}</li>)}
                  </ul>
                </div>
              </div>
            )}

            {/* Image Side-by-Side YuNet + ELA Previews */}
            {result.modality === 'image' && result.previews && (
              <div className="tl-grid-2" style={{ marginBottom: '1rem' }}>
                <div className="tl-card-subtle">
                  <div className="tl-label">YuNet Face &amp; 5-Point Landmark Detection ({result.signal_forensics?.face_detection?.face_count || 0} face(s))</div>
                  {result.previews.annotated_face_preview && (
                    <img src={result.previews.annotated_face_preview} alt="YuNet face detection" style={{ width: '100%', borderRadius: '8px' }} />
                  )}
                </div>
                <div className="tl-card-subtle">
                  <div className="tl-label">JPEG Error Level Analysis (ELA) Residual Heatmap</div>
                  {result.previews.ela_heatmap_preview && (
                    <img src={result.previews.ela_heatmap_preview} alt="ELA heatmap" style={{ width: '100%', borderRadius: '8px' }} />
                  )}
                  <div className="tl-mono tl-muted" style={{ marginTop: '0.4rem' }}>
                    Mean: {result.signal_forensics?.ela?.mean_residual} · P95: {result.signal_forensics?.ela?.p95_residual} · Hotspot: {(result.signal_forensics?.ela?.localized_hotspot_ratio * 100).toFixed(2)}%
                  </div>
                </div>
              </div>
            )}

            {/* Video Suspicious Frame Timeline */}
            {result.modality === 'video' && result.frame_timeline && (
              <div className="tl-stack" style={{ gap: '0.85rem', marginBottom: '1rem' }}>
                <div className="tl-grid-4">
                  <div className="tl-card-subtle"><div className="tl-muted">Duration</div><strong>{result.video_metrics?.duration_seconds}s</strong></div>
                  <div className="tl-card-subtle"><div className="tl-muted">Frames Analyzed</div><strong>{result.video_metrics?.frames_analyzed}</strong></div>
                  <div className="tl-card-subtle"><div className="tl-muted">Frames with Faces</div><strong>{result.video_metrics?.frames_with_faces}</strong></div>
                  <div className="tl-card-subtle"><div className="tl-muted">Flagged Frames</div><strong>{result.suspicious_frame_count}</strong></div>
                </div>

                <h3 className="tl-h3">Timestamped Frame Inspection Timeline</h3>
                <div className="tl-table-wrap">
                  <table className="tl-table">
                    <thead>
                      <tr>
                        <th>Timestamp</th>
                        <th>Frame</th>
                        <th>Faces</th>
                        <th>ELA P95</th>
                        <th>Face Luma Δ</th>
                        <th>Status / Flags</th>
                      </tr>
                    </thead>
                    <tbody>
                      {result.frame_timeline.map((fr) => (
                        <tr key={fr.frame_index}>
                          <td className="tl-mono">{fr.timestamp_label}</td>
                          <td className="tl-mono">#{fr.frame_index}</td>
                          <td>{fr.faces_detected}</td>
                          <td className="tl-mono">{fr.ela_p95}</td>
                          <td className="tl-mono">{fr.face_luma_delta}</td>
                          <td>
                            {fr.suspicious ? (
                              <span className="tl-chip" style={{ color: '#fca5a5', borderColor: 'rgba(239,68,68,0.4)' }}>
                                {fr.flags.join(', ')}
                              </span>
                            ) : (
                              <span className="tl-muted">Normal signal</span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* Model Info & Limitations */}
            <div className="tl-card-subtle">
              <div className="tl-label">Model Information &amp; Limitations</div>
              <div className="tl-mono tl-muted" style={{ marginBottom: '0.4rem' }}>
                Face Detector: {result.model_info?.face_detector} · {result.model_info?.signal_engine || result.model_info?.aggregation_method}
              </div>
              <ul style={{ margin: 0, paddingLeft: '1.2rem', color: 'var(--text-muted)', fontSize: '0.83rem' }}>
                {(result.limitations || []).map((l, idx) => <li key={idx}>{l}</li>)}
              </ul>
            </div>
          </section>
        </div>
      )}

      {/* Persisted Deepfake Analysis History */}
      <section className="tl-card">
        <h2 className="tl-h2">Persisted Deepfake Analysis History ({history.length})</h2>
        {history.length === 0 ? (
          <div className="tl-card-subtle tl-muted">No deepfake analyses recorded yet.</div>
        ) : (
          <div className="tl-table-wrap">
            <table className="tl-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>File</th>
                  <th>Modality</th>
                  <th>Result</th>
                  <th>Anomalies</th>
                  <th>Date</th>
                </tr>
              </thead>
              <tbody>
                {history.map((h) => (
                  <tr key={h.id}>
                    <td className="tl-mono">{h.id}</td>
                    <td>{h.filename}</td>
                    <td><span className="tl-chip">{h.modality}</span></td>
                    <td><span className="tl-chip">{h.verdict.replace(/_/g, ' ')}</span></td>
                    <td className="tl-mono">{h.anomaly_count}</td>
                    <td className="tl-mono tl-muted">{new Date(h.created_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
