/**
 * TruthLens 2.1 Real Backend API Client
 * -------------------------------------
 * Strictly communicates with real FastAPI endpoints (`/api/v1/*`).
 * NEVER returns fabricated verdicts, fake news, or simulated AI outputs on error.
 */

export const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');
const TOKEN_KEY = 'truthlens_auth_token';

export function getAuthToken() {
  try {
    return localStorage.getItem(TOKEN_KEY) || '';
  } catch {
    return '';
  }
}

export function setAuthToken(token) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    // ignore storage errors
  }
}

function buildHeaders(extra = {}) {
  const headers = { ...extra };
  const token = getAuthToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  return headers;
}

async function requestJson(path, options = {}) {
  const url = `${API_BASE}${path}`;
  let res;
  try {
    res = await fetch(url, {
      ...options,
      headers: buildHeaders(options.headers || {}),
    });
  } catch (err) {
    const error = new Error(
      'Unable to reach the TruthLens backend server. Ensure FastAPI is running on port 8000.'
    );
    error.code = 'NETWORK_UNAVAILABLE';
    error.cause = err;
    throw error;
  }

  let body = null;
  const contentType = res.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    body = await res.json();
  } else {
    body = await res.text();
  }

  if (!res.ok) {
    const detail =
      (body && typeof body === 'object' && (body.message?.reason || body.message || body.detail?.reason || body.detail)) ||
      `Request failed with HTTP ${res.status}`;
    const error = new Error(typeof detail === 'string' ? detail : JSON.stringify(detail));
    error.status = res.status;
    error.payload = body;
    throw error;
  }

  return body;
}

// --- Dashboard, System & Methodology ---

export function fetchDashboardOverview() {
  return requestJson('/api/v1/dashboard/overview');
}

export function fetchSystemStatus() {
  return requestJson('/api/v1/system/status');
}

export function fetchMethodology() {
  return requestJson('/api/v1/system/methodology');
}

export function fetchVerifiedCorpus() {
  return requestJson('/api/v1/system/corpus');
}

// --- Live News Intelligence ---

export function fetchLiveNews({ language = 'all', category = 'all', emotion = 'all', search = '', time_window = 'all', sort_by = 'published_at', page = 1, page_size = 24 } = {}) {
  const params = new URLSearchParams();
  params.set('language', language);
  params.set('category', category);
  params.set('emotion', emotion);
  params.set('time_window', time_window);
  params.set('sort_by', sort_by);
  params.set('page', String(page));
  params.set('page_size', String(page_size));
  if (search.trim()) params.set('search', search.trim());
  return requestJson(`/api/v1/news?${params.toString()}`);
}

export function fetchLiveNewsEmotionOverview() {
  return requestJson('/api/v1/news/emotion/overview');
}

export function fetchArticleEmotion(newsId) {
  return requestJson(`/api/v1/news/${encodeURIComponent(newsId)}/emotion`);
}

export function triggerArticleEmotionAnalysis(newsId, force = false) {
  return requestJson(`/api/v1/news/${encodeURIComponent(newsId)}/emotion/analyze?force=${force ? 'true' : 'false'}`, {
    method: 'POST',
  });
}

export function fetchEmotionTaxonomy() {
  return requestJson('/api/v1/emotion/taxonomy');
}

export function refreshLiveNews(maxPerProvider = 6) {
  return requestJson(`/api/v1/news/refresh?max_per_provider=${maxPerProvider}`, { method: 'POST' });
}

export function investigateNewsItem(newsId) {
  return requestJson(`/api/v1/news/${encodeURIComponent(newsId)}/investigate`, { method: 'POST' });
}

// --- Deepfake & Visual Forensics ---

export function fetchDeepfakeCapabilities() {
  return requestJson('/api/v1/deepfake/capabilities');
}

export function fetchDeepfakeHistory(limit = 20) {
  return requestJson(`/api/v1/deepfake/history?limit=${limit}`);
}

export function analyzeDeepfakeImage(file) {
  const form = new FormData();
  form.append('file', file);
  return requestJson('/api/v1/deepfake/image', { method: 'POST', body: form });
}

export function analyzeDeepfakeVideo(file, sync = true) {
  const form = new FormData();
  form.append('file', file);
  return requestJson(`/api/v1/deepfake/video?sync=${sync ? 'true' : 'false'}`, { method: 'POST', body: form });
}

// --- Multimodal Emotion Intelligence ---

export function fetchEmotionHistory(limit = 20) {
  return requestJson(`/api/v1/emotion/history?limit=${limit}`);
}

export function analyzeTextEmotion({ text, title = 'Text Emotion Analysis' }) {
  return requestJson('/api/v1/emotion/text', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, title }),
  });
}

export function analyzeAudioEmotion({ file, transcript = '', language = 'auto' }) {
  const form = new FormData();
  form.append('file', file);
  if (transcript.trim()) form.append('transcript', transcript.trim());
  form.append('language', language);
  return requestJson('/api/v1/emotion/audio', { method: 'POST', body: form });
}

export function analyzeVideoEmotion({ file, transcript = '', language = 'auto' }) {
  const form = new FormData();
  form.append('file', file);
  if (transcript.trim()) form.append('transcript', transcript.trim());
  form.append('language', language);
  return requestJson('/api/v1/emotion/video', { method: 'POST', body: form });
}

// --- Unified Evidence Explorer & Operational Diagnostics (TruthLens 2.7) ---

export function fetchEvidenceExplorer({
  q = '',
  stream = 'all',
  classification = 'all',
  language = 'all',
  publisher = '',
  date_from = '',
  date_to = '',
  investigation_id = '',
  article_id = '',
  page = 1,
  page_size = 24,
} = {}) {
  const params = new URLSearchParams();
  if (q.trim()) params.set('q', q.trim());
  if (stream && stream !== 'all') params.set('stream', stream);
  if (classification && classification !== 'all') params.set('classification', classification);
  if (language && language !== 'all') params.set('language', language);
  if (publisher.trim()) params.set('publisher', publisher.trim());
  if (date_from) params.set('date_from', date_from);
  if (date_to) params.set('date_to', date_to);
  if (investigation_id.trim()) params.set('investigation_id', investigation_id.trim());
  if (article_id.trim()) params.set('article_id', article_id.trim());
  params.set('page', String(page));
  params.set('page_size', String(page_size));
  return requestJson(`/api/v1/evidence/explorer?${params.toString()}`);
}

export function fetchEvidenceDetail(evidenceId) {
  return requestJson(`/api/v1/evidence/explorer/${encodeURIComponent(evidenceId)}`);
}

export function fetchArticleUnifiedContext(articleId) {
  return requestJson(`/api/v1/evidence/article-context/${encodeURIComponent(articleId)}`);
}

export function fetchSystemOperations() {
  return requestJson('/api/v1/system/operations');
}

export function retryDeadLetterArticles() {
  return requestJson('/api/v1/system/retry-dead-letter', { method: 'POST' });
}

export function compareNews({ text_a, text_b, label_a, label_b }) {
  return requestJson('/api/v1/compare', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text_a, text_b, label_a, label_b }),
  });
}

// --- Investigations, Reports & Human Reviews ---

export function fetchHistory({ page = 1, page_size = 15, search = '', verdict = 'all', language = 'all', input_type = 'all' } = {}) {
  const params = new URLSearchParams();
  params.set('page', String(page));
  params.set('page_size', String(page_size));
  if (search.trim()) params.set('search', search.trim());
  if (verdict && verdict !== 'all') params.set('verdict', verdict);
  if (language && language !== 'all') params.set('language', language);
  if (input_type && input_type !== 'all') params.set('input_type', input_type);
  return requestJson(`/api/v1/history?${params.toString()}`);
}

export function fetchInvestigation(investigationId) {
  return requestJson(`/api/v1/investigations/${encodeURIComponent(investigationId)}`);
}

export function deleteInvestigation(investigationId) {
  return requestJson(`/api/v1/history/${encodeURIComponent(investigationId)}`, { method: 'DELETE' });
}

export function submitHumanReview(investigationId, { reviewer_name, assessed_verdict, notes }) {
  return requestJson(`/api/v1/investigations/${encodeURIComponent(investigationId)}/reviews`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ reviewer_name, assessed_verdict, notes }),
  });
}

export function fetchSharedReport(shareToken) {
  return requestJson(`/api/v1/reports/${encodeURIComponent(shareToken)}?format=json`);
}

export function getMarkdownReportUrl(shareToken) {
  return `${API_BASE}/api/v1/reports/${encodeURIComponent(shareToken)}?format=markdown`;
}

// --- Authentication ---

export function registerAccount({ email, full_name, password }) {
  return requestJson('/api/v1/auth/register', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, full_name, password }),
  });
}

export function loginAccount({ email, password }) {
  return requestJson('/api/v1/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  });
}

export function fetchCurrentUser() {
  return requestJson('/api/v1/auth/me');
}

// --- TruthLens 2.2 Unified Start Investigation & Privacy / Monitoring ---

export function fetchUnifiedCapabilities() {
  return requestJson('/api/v1/investigate/capabilities');
}

export function runUnifiedInvestigation({
  input_type = 'text',
  text,
  url,
  news_item_id,
  language = 'auto',
  include_emotion = true,
  title,
  signal,
}) {
  return requestJson('/api/v1/investigate/unified', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    signal,
    body: JSON.stringify({
      input_type,
      text,
      url,
      news_item_id,
      language,
      include_emotion,
      title,
    }),
  });
}

export function runUnifiedMediaInvestigation({
  modality,
  file,
  language = 'auto',
  caption_or_transcript = '',
  include_forensics = true,
  include_emotion = true,
  signal,
}) {
  const form = new FormData();
  form.append('modality', modality);
  form.append('file', file);
  form.append('language', language);
  if (caption_or_transcript) form.append('caption_or_transcript', caption_or_transcript);
  form.append('include_forensics', include_forensics ? 'true' : 'false');
  form.append('include_emotion', include_emotion ? 'true' : 'false');
  return requestJson('/api/v1/investigate/unified/media', { method: 'POST', body: form, signal });
}

export function fetchPrivacyPolicy() {
  return requestJson('/api/v1/privacy/policy');
}

export function runRetentionCleanup(retentionDays = 30) {
  return requestJson(`/api/v1/privacy/cleanup?retention_days=${encodeURIComponent(retentionDays)}`, { method: 'POST' });
}

export function eraseMyData() {
  return requestJson('/api/v1/privacy/my-data', { method: 'DELETE' });
}

export function fetchOperationalMetrics() {
  return requestJson('/api/v1/system/metrics');
}

// --- TruthLens 2.4: Verdict Stability Explorer ---

export function fetchVerdictStability(investigationId) {
  return requestJson(`/api/v1/investigations/${encodeURIComponent(investigationId)}/stability`);
}

// --- TruthLens 2.5: Live News DB-Only Verification, Sources, SSE Fallback, Information DNA & Community Signal ---

export function fetchArticleDbVerification(newsId) {
  return requestJson(`/api/v1/news/${encodeURIComponent(newsId)}/verification`);
}

export function rerunArticleDbVerification(newsId) {
  return requestJson(`/api/v1/news/${encodeURIComponent(newsId)}/verify-db`, { method: 'POST' });
}

export function fetchSources(includeHistory = false) {
  return requestJson(`/api/v1/sources?include_history=${includeHistory ? 'true' : 'false'}`);
}

export function addNewsSource(payload) {
  return requestJson('/api/v1/sources', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export function updateNewsSource(sourceId, payload) {
  return requestJson(`/api/v1/sources/${encodeURIComponent(sourceId)}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export function testNewsSource(sourceId) {
  return requestJson(`/api/v1/sources/${encodeURIComponent(sourceId)}/test`, { method: 'POST' });
}

export function pollSourcesNow(onlyDue = false) {
  return requestJson(`/api/v1/sources/poll-now?only_due=${onlyDue ? 'true' : 'false'}`, { method: 'POST' });
}

export function fetchSourceDiversity(maxArticles = 500) {
  return requestJson(`/api/v1/sources/diversity?max_articles=${encodeURIComponent(maxArticles)}`);
}

export function saveArticleDbVerification(newsId) {
  return requestJson(`/api/v1/news/${encodeURIComponent(newsId)}/save-investigation`, { method: 'POST' });
}

export function fetchRecentLiveEvents(afterSeq = 0) {
  return requestJson(`/api/v1/live/events/recent?after_seq=${encodeURIComponent(afterSeq)}`);
}

// --- TruthLens 2.5: Information DNA (Decoupled from Narrative; Direct Live News DB Integration) ---

export function createDnaInvestigation(payload) {
  return requestJson('/api/v1/dna', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export function listDnaInvestigations({ page = 1, page_size = 20 } = {}) {
  return requestJson(`/api/v1/dna?page=${page}&page_size=${page_size}`);
}

export function getDnaInvestigation(investigationId) {
  return requestJson(`/api/v1/dna/${encodeURIComponent(investigationId)}`);
}

export function traceDnaFromNews(newsId) {
  return requestJson(`/api/v1/dna/from-news/${encodeURIComponent(newsId)}`, { method: 'POST' });
}

export function addDnaArticles(investigationId, payload) {
  return requestJson(`/api/v1/dna/${encodeURIComponent(investigationId)}/articles`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export function exportDnaReport(investigationId, format = 'markdown') {
  return requestJson(`/api/v1/dna/${encodeURIComponent(investigationId)}/export?format=${encodeURIComponent(format)}`);
}

// --- TruthLens 2.5: Community Signal (Anonymous Submission & Reviewer Console) ---

export function fetchCommunityInfo() {
  return requestJson('/api/v1/community/info');
}

export function submitCommunityReport(formData) {
  return requestJson('/api/v1/community/reports', { method: 'POST', body: formData });
}

export function fetchCommunityReceiptStatus(publicReportId) {
  return requestJson(`/api/v1/community/reports/status/${encodeURIComponent(publicReportId)}`);
}

export function deleteCommunityReportByReceipt(publicReportId, receiptToken) {
  return requestJson(`/api/v1/community/reports/${encodeURIComponent(publicReportId)}`, {
    method: 'DELETE',
    headers: { 'X-Receipt-Token': receiptToken },
  });
}

export function fetchPublicCommunitySummaries({ page = 1, page_size = 20 } = {}) {
  return requestJson(`/api/v1/community/public?page=${page}&page_size=${page_size}`);
}

export function fetchReviewerCommunityReports({ status = 'all', unmatched_only = false, page = 1, page_size = 25 } = {}) {
  const params = new URLSearchParams({
    status,
    unmatched_only: unmatched_only ? 'true' : 'false',
    page: String(page),
    page_size: String(page_size),
  });
  return requestJson(`/api/v1/community/reviewer/reports?${params.toString()}`);
}

export function fetchReviewerCommunityDetail(publicReportId) {
  return requestJson(`/api/v1/community/reviewer/reports/${encodeURIComponent(publicReportId)}`);
}

export function reviewCommunityReport(publicReportId, payload) {
  return requestJson(`/api/v1/community/reviewer/reports/${encodeURIComponent(publicReportId)}/review`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export function reviewCommunityMatch(matchId, payload) {
  return requestJson(`/api/v1/community/reviewer/matches/${encodeURIComponent(matchId)}/review`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export function reviewerDeleteCommunityReport(publicReportId) {
  return requestJson(`/api/v1/community/reviewer/reports/${encodeURIComponent(publicReportId)}`, { method: 'DELETE' });
}

// --- TruthLens 2.8 Unified Multimodal Verification (Strict Database-Only) ---

export function fetchMultimodalCapabilities() {
  return requestJson('/api/v1/multimodal/capabilities');
}

export function verifyMultimodalText({ text, title, language = 'auto' }) {
  return requestJson('/api/v1/multimodal/verify/text', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, title, language }),
  });
}

export function verifyMultimodalImage({ file, caption = '', language = 'auto' }) {
  const fd = new FormData();
  fd.append('file', file);
  if (caption) fd.append('caption', caption);
  fd.append('language', language);
  return requestJson('/api/v1/multimodal/verify/image', { method: 'POST', body: fd });
}

export function verifyMultimodalVideo({ file, video_url, transcript_hint = '', language = 'auto', max_frames = 8 }) {
  const fd = new FormData();
  if (file) fd.append('file', file);
  if (video_url) fd.append('video_url', video_url);
  if (transcript_hint) fd.append('transcript_hint', transcript_hint);
  fd.append('language', language);
  fd.append('max_frames', String(max_frames));
  return requestJson('/api/v1/multimodal/verify/video', { method: 'POST', body: fd });
}

export function verifyMultimodalUrl({ url, language = 'auto', manual_fallback_text }) {
  return requestJson('/api/v1/multimodal/verify/url', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url, language, manual_fallback_text }),
  });
}

// --- TruthLens 2.8 Guided 3-Mode Information DNA Pre-Trace & Trace ---

export function previewDnaMatches(payload) {
  return requestJson('/api/v1/dna/preview-match', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export function traceDnaGuided(payload) {
  return requestJson('/api/v1/dna/trace', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}
