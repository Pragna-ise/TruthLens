import React from 'react';
import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import AppLayout from '../components/layout/AppLayout';
import OverviewPage from '../pages/OverviewPage';
import MultimodalVerificationPage from '../pages/MultimodalVerificationPage';
import EmotionPage from '../pages/EmotionPage';
import EvidenceCard from '../components/EvidenceCard';
import InvestigationResultView from '../components/InvestigationResultView';
import LiveNewsPage from '../pages/LiveNewsPage';
import EvidenceExplorerPage from '../pages/EvidenceExplorerPage';
import InformationDnaPage from '../pages/InformationDnaPage';
import CommunityEvidencePage from '../pages/CommunityEvidencePage';
import SystemHealthPage from '../pages/SystemHealthPage';

const jsonResp = (payload) =>
  Promise.resolve({
    ok: true,
    headers: { get: () => 'application/json' },
    json: async () => payload,
  });

beforeEach(() => {
  global.fetch = vi.fn().mockImplementation((url) => {
    const u = String(url);
    if (u.includes('/api/v1/news/emotion/overview')) {
      return jsonResp({
        total_live_news_articles: 327,
        analyzed_completed: 327,
        awaiting_analysis: 0,
        failed_analyses: 0,
        language_coverage: { en: 274, kn: 25, mixed: 28, other: 0 },
        modality_coverage: { text_only_articles: 327, multimodal_articles: 0 },
        emotion_distribution: [
          { emotion: 'Neutral', dominant_count: 233, multilabel_count: 233 },
          { emotion: 'Anger', dominant_count: 19, multilabel_count: 19 },
        ],
      });
    }
    if (u.includes('/api/v1/news?')) {
      return jsonResp({
        items: [
          {
            id: 'NEWS-TEST-1',
            publisher: 'Deccan Herald',
            title: 'Emergency flood alert issued in coastal Karnataka',
            summary: 'Officials published safety instructions for low-lying areas.',
            language: 'en',
            category: 'Regional',
            source_url: 'https://deccanherald.example/flood',
            published_at: '2026-12-25T10:00:00Z',
            processing_status: 'completed',
            freshness_status: 'recent_retrieved',
            db_verification_summary: { overall_verdict: 'INSUFFICIENT DATABASE EVIDENCE', supporting_count: 0, contradicting_count: 0 },
            article_emotion: {
              analysis_status: 'completed',
              dominant_emotion: 'Fear',
              secondary_emotions: ['Anxiety'],
              sentiment: 'negative',
              intensity_band: 'Moderate',
              subjectivity_label: 'factual_oriented',
              headline_tone: 'Fear',
              body_tone: 'Neutral',
              model_name: 'truthlens-multilabel-bilingual-emotion',
              model_version: '2.8.0-lexicon-22class',
              has_vocal_analysis: false,
              has_facial_analysis: false,
              headline_body_comparison: { tone_differs: true, summary: 'Headline reflects Fear while body reflects Neutral.', disclaimer: 'Does not prove misinformation.' },
              textual_detail: { distribution: { Fear: 0.6, Anxiety: 0.4 } },
            },
          },
        ],
        total: 1,
        processing_counts: { completed: 1, pending: 0, processing: 0, failed: 0 },
        provider_status: { health_summary: { HEALTHY: 17 } },
      });
    }
    if (u.includes('/api/v1/dashboard/overview')) {
      return jsonResp({
        updated_at: '2026-12-25T12:00:00Z',
        counters: {
          total_investigations: 9,
          total_news_ingested: 208,
          completed_db_verifications: 208,
          total_dna_traces: 4,
          total_community_reports: 2,
          total_emotion_analyses: 120,
          total_deepfake_analyses: 53,
        },
        charts: {
          news_by_category: [{ name: 'Politics', value: 110 }, { name: 'Regional', value: 55 }],
        },
      });
    }
    if (u.includes('/api/v1/evidence/explorer')) {
      return jsonResp({
        items: [
          {
            evidence_id: 'EVD-NEWS-TEST01',
            stream: 'published_news',
            stream_label: 'Published News Evidence',
            is_verified_news_evidence: true,
            classification: 'supporting',
            discrepancy_classification: 'aligned',
            associated_claim: 'Union Budget capex outlay Rs 11.11 lakh crore.',
            associated_article_publisher: 'The Hindu',
            original_article_title: 'Capex outlay pegged at Rs 11.11 lakh crore',
            publisher: 'The Indian Express',
            parent_organization: 'The Indian Express Group',
            source_url: 'https://indianexpress.example/budget',
            language: 'en',
            published_at: '2026-12-24T10:00:00Z',
            retrieved_at: '2026-12-24T11:00:00Z',
            relevant_excerpt: 'Finance Ministry confirmed capital expenditure at Rs 11.11 lakh crore.',
            matching_explanation: 'Corroborates figure on aligned entities.',
            source_independence: { is_independent_source: true, dna_dependency_type: 'independent_reporting', explanation: 'Distinct reporting.' },
            related_dna_traces: ['DNA-TEST-01'],
            integrity_note: 'Stored database article match.',
          },
        ],
        total: 1,
        page: 1,
        page_size: 20,
        stream_counts: { published_news: 1, community_leads: 0, provenance: 0, reference_archive: 34 },
        classification_counts: { supporting: 1, contradicting: 0, mixed: 0, contextual: 0 },
        available_publishers: ['The Indian Express'],
        integrity_rules: ['Published news and community leads are separated.'],
      });
    }
    if (u.includes('/api/v1/sources/diversity')) {
      return jsonResp({
        feed_summary: {
          configured_feeds: 11,
          healthy_feeds: 9,
          unique_parent_organizations_configured: 9,
          unique_healthy_original_publishers_excluding_aggregators: 6,
        },
        article_diversity_metrics: {
          stored_articles_analyzed: 208,
          publisher_concentration: {
            herfindahl_hirschman_index: 2486.4,
            top_parent_organization: 'The Hindu Group',
            top_parent_org_share_pct: 40.87,
          },
          language_distribution: {
            en: { count: 184, pct: 88.46 },
            kn: { count: 18, pct: 8.65 },
            mixed: { count: 6, pct: 2.88 },
          },
          syndication_and_duplication: { syndicated_content_pct: 1.92, duplicate_content_pct: 0.48 },
          publisher_breakdown: [
            { parent_organization: 'The Hindu Group', is_aggregator: false, article_count: 85, share_pct: 40.87 },
            { parent_organization: 'Google News (Aggregator)', is_aggregator: true, article_count: 31, share_pct: 14.9 },
          ],
        },
        feed_availability_over_time: { overall_fleet_uptime_pct: 81.8 },
        diversity_limitations: [
          'Feed-vs-publisher overlap: The Hindu Group operates 3 separate feeds representing ONE parent organization.',
        ],
      });
    }
    if (u.includes('/api/v1/system/status')) {
      return jsonResp({
        version: '2.7.0',
        database: { status: 'connected', engine: 'sqlite', tables_count: 29, investigations_stored: 9 },
        background_scheduler: { running: true, cycles_completed: 5 },
        processing_queue: { completed: 208, failed: 0, pending: 0, processing: 0 },
        live_notifications: { active_sse_subscribers: 1, latest_event_seq: 42 },
        malware_scanner: { available: false, active_engine: 'unavailable' },
        ml_models: { initialized: false },
        worker_queue: { mode: 'local_in_process_scheduler' },
      });
    }
    if (u.includes('/api/v1/system/operations')) {
      return jsonResp({
        dead_letter_queue: { count: 0, items: [] },
        gap_closure_readiness: {
          bilingual_500_benchmark: { status: 'PENDING_EXTERNAL_VALIDATION', human_annotated_count: 0, target_count: 500 },
          kannada_asr: { indic_whisper_installed: false },
          neural_deepfake_classifier: { onnx_checkpoint_present: false },
        },
      });
    }
    if (u.includes('/api/v1/multimodal/verify/text')) {
      return jsonResp({
        investigation_id: 'INV-MM-TEST01',
        created_at: '2026-12-25T14:00:00Z',
        input_type: 'text',
        title: 'Test Claim',
        original_input: 'Bengaluru Metro Yellow Line test claim.',
        detected_language: { code: 'en', name: 'English' },
        investigation_status: 'completed',
        verification_mode: 'STRICT_DATABASE_ONLY',
        external_search_invoked: false,
        overall_verdict: 'INSUFFICIENT DATABASE EVIDENCE',
        reasoning_summary: 'No sufficient matching evidence found in the current TruthLens database.',
        insufficient_evidence_message: 'No sufficient matching evidence found in the current TruthLens database.',
        eligible_database_articles_scanned: 220,
        compared_database_articles_count: 0,
        independent_reporting_paths_count: 0,
        syndicated_or_dependent_matches_not_double_counted: 0,
        claims: [],
        relevant_evidence: [],
        supporting_evidence: [],
        contradicting_evidence: [],
        context_evidence: [],
        confidence_and_uncertainty: { calibrated_probability_available: false, reason: 'Benchmark pending.' },
        limitations: ['Database-only check.'],
        saved_to_history: true,
      });
    }
    if (u.includes('/api/v1/emotion/text')) {
      return jsonResp({
        analysis_id: 'EMO-TEST-01',
        created_at: '2026-12-25T14:00:00Z',
        title: 'EN Text Check',
        truth_verdict_generated: false,
        modalities_analyzed: ['text'],
        combined_tone: {
          available: true,
          combination_method: 'single_modality_passthrough',
          dominant_emotion: 'Anger',
          distribution: { Anger: 0.72, Neutral: 0.28 },
          note: 'Single modality passthrough.',
        },
        textual_emotion: {
          available: true,
          status: 'ok',
          language: { code: 'en', name: 'English' },
          dominant_emotion: 'Anger',
          sentiment: 'negative',
          emotional_intensity: { score: 0.72, band: 'high', cue_count: 2 },
          segments: [{ segment_index: 0, text: 'Citizens are furious!', dominant_emotion: 'Anger', matched_cues: [{ term: 'furious', emotion: 'Anger' }] }],
        },
        vocal_emotion: { available: false, status: 'not_provided', reason: 'No audio provided.' },
        facial_expression_estimate: { available: false, status: 'not_provided', reason: 'No video provided.' },
        model_limitations: ['Never generates truth verdicts.'],
      });
    }
    if (u.includes('/api/v1/emotion/history')) {
      return jsonResp([]);
    }
    if (u.includes('/api/v1/sources')) {
      return jsonResp({ sources: [], health_summary: {}, total: 0 });
    }
    return jsonResp({ items: [], total: 0 });
  });
});

describe('TruthLens 2.8 Exact 10-Item Nav, Dashboard Video, Multimodal Verification & Emotion Intelligence Suite', () => {
  it('limits primary sidebar navigation strictly to the exact 10 TruthLens 2.8 items and excludes removed tools', () => {
    render(
      <MemoryRouter initialEntries={['/']}>
        <Routes>
          <Route element={<AppLayout />}>
            <Route path="/" element={<div>Dashboard Content</div>} />
          </Route>
        </Routes>
      </MemoryRouter>
    );

    const nav = screen.getByRole('navigation', { name: /Primary sections/i });
    const retained = [
      'Dashboard',
      'Live News',
      'Multimodal Verification',
      'Emotion Intelligence',
      'Evidence Explorer',
      'Information DNA',
      'Community Signals',
      'Investigation History',
      'System Health',
      'Settings',
    ];
    for (const label of retained) {
      expect(nav).toHaveTextContent(label);
    }

    const removed = [
      'Quick Claim Verify',
      'Verify Image',
      'Image OCR',
      'Video & Audio',
      'Reports',
      'Source Management',
      'Narrative Evolution',
      'Narrative Intelligence',
    ];
    for (const bad of removed) {
      expect(nav).not.toHaveTextContent(bad);
    }
  });

  it('Dashboard renders TWO side-by-side videos (Platform Overview + Understanding Information DNA) without Tutorial labels and shows Live News Emotion Overview', async () => {
    render(
      <MemoryRouter>
        <OverviewPage />
      </MemoryRouter>
    );

    expect((await screen.findAllByText('208')).length).toBeGreaterThanOrEqual(2);
    expect(screen.getByRole('heading', { name: /^How TruthLens Works$/i })).toBeInTheDocument();
    expect(screen.getByText(/How TruthLens Works — Platform Overview/i)).toBeInTheDocument();
    expect(screen.getByText(/Understanding Information DNA — From Story Origin to Source Propagation/i)).toBeInTheDocument();
    expect(await screen.findByText(/Live News Emotion Overview/i)).toBeInTheDocument();

    expect(screen.queryByText(/Tutorial/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/How to Use/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Verification Outcomes Distribution/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Emotion Intelligence Distribution/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Investigation Activity Over Time/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Deepfake & Emotion Scans/i)).not.toBeInTheDocument();

    const videos = document.querySelectorAll('video');
    expect(videos.length).toBe(2);
    videos.forEach((v) => {
      expect(v.muted).toBe(true);
      expect(v.controls).toBe(true);
    });
  });

  it('renders unified MultimodalVerificationPage with all 4 input tabs and executes DB-only text check', async () => {
    render(
      <MemoryRouter>
        <MultimodalVerificationPage />
      </MemoryRouter>
    );

    expect(screen.getByRole('heading', { name: /^Multimodal Verification$/i })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /^Text$/i })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /Images & Screenshots/i })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /Videos & Clips/i })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /Article \/ Media URL/i })).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/Claim, headline, or news excerpt/i), {
      target: { value: 'Bengaluru Metro Yellow Line test claim.' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Run Unified Verification/i }));

    expect(await screen.findByText(/INSUFFICIENT DATABASE EVIDENCE/i)).toBeInTheDocument();
    expect((await screen.findAllByText(/No sufficient matching evidence found in the current TruthLens database\./i)).length).toBeGreaterThanOrEqual(1);
  });

  it('renders standalone EmotionPage WITHOUT static 22-emotion pill row while showing 3 separated modalities on analysis', async () => {
    render(
      <MemoryRouter>
        <EmotionPage />
      </MemoryRouter>
    );

    expect(screen.getByRole('heading', { name: /^Emotion Intelligence$/i })).toBeInTheDocument();
    // Part A: static always-visible 22-emotion chip row must be completely absent before analysis!
    expect(screen.queryByLabelText(/22 emotion taxonomy spectrum/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/^Nostalgia$/)).not.toBeInTheDocument();
    expect(screen.queryByText(/^Determination$/)).not.toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/News headline, transcript, or social-media text/i), {
      target: { value: 'Citizens are furious over the outage!' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Run Emotion Intelligence/i }));

    expect(await screen.findByText(/Truth Verdict Generated: None/i)).toBeInTheDocument();
    expect(screen.getByText(/1\. Textual Emotion Estimate/i)).toBeInTheDocument();
    expect(screen.getByText(/2\. Vocal Emotion Estimate/i)).toBeInTheDocument();
    expect(screen.getByText(/3\. Visible Facial-Expression Estimate/i)).toBeInTheDocument();
  });

  it('renders restructured Evidence Explorer with stream separation, integrity banner, and expandable detail', async () => {
    render(
      <MemoryRouter>
        <EvidenceExplorerPage />
      </MemoryRouter>
    );

    expect(screen.getByRole('heading', { name: /^Evidence Explorer$/i })).toBeInTheDocument();
    expect(screen.getByText(/Database presence does NOT verify a claim/i)).toBeInTheDocument();
    expect(await screen.findByText('EVD-NEWS-TEST01')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Inspect Evidence/i }));
    expect(await screen.findByText(/Why This Record Was Matched/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Open Original Article/i })).toHaveAttribute('href', 'https://indianexpress.example/budget');
    expect(screen.getByRole('link', { name: /Information DNA \(DNA-TEST-01\)/i })).toBeInTheDocument();
  });

  it('renders consolidated System Health with integrated Publisher & Source Diversity and gap readiness', async () => {
    render(
      <MemoryRouter>
        <SystemHealthPage />
      </MemoryRouter>
    );

    expect(screen.getByRole('heading', { name: /System Health/i })).toBeInTheDocument();
    expect(await screen.findByRole('heading', { name: /Publisher & Source Diversity Evaluation/i })).toBeInTheDocument();
    expect(screen.getByText(/True Independent Original Publishers/i)).toBeInTheDocument();
    expect(screen.getByText(/The Hindu Group operates 3 separate feeds/i)).toBeInTheDocument();
    expect(screen.getByText(/500-Claim Bilingual Benchmark/i)).toBeInTheDocument();
    expect(screen.getByText(/ClamAV Malware Scanner/i)).toBeInTheDocument();
  });

  it('renders LiveNewsPage with per-article Emotion Intelligence + 22-class filter, InformationDnaPage, and CommunityEvidencePage cleanly', async () => {
    const { unmount: u2 } = render(<MemoryRouter><LiveNewsPage /></MemoryRouter>);
    await waitFor(() => {
      expect(screen.getByText(/RSS Article Ingestion Feed · Not a Live TV Broadcast Stream/i)).toBeInTheDocument();
    });
    expect(await screen.findByLabelText(/Filter by emotion/i)).toBeInTheDocument();
    expect(await screen.findByText(/View Emotion Analysis/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /View Emotion Analysis/i }));
    expect(await screen.findByText(/Vocal Emotion: Unavailable \(no audio\)/i)).toBeInTheDocument();
    u2();

    const { unmount: u3 } = render(<MemoryRouter><InformationDnaPage /></MemoryRouter>);
    expect(screen.getByRole('heading', { name: /Trace a Story's Information DNA/i })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /1\. Article URL/i })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /2\. Article Text/i })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /3\. Story Description/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Start Trace/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /View Example Inputs/i })).toBeInTheDocument();
    u3();

    render(<MemoryRouter><CommunityEvidencePage /></MemoryRouter>);
    expect(screen.getByRole('heading', { name: /Community Evidence/i })).toBeInTheDocument();
    expect(screen.getByText(/Privacy & Anonymity Limitations/i)).toBeInTheDocument();
  });

  it('renders EvidenceCard and bilingual InvestigationResultView with Verdict Stability Explorer', () => {
    const { unmount } = render(
      <EvidenceCard
        passage={{
          passage_id: 'PIB-FC-2024-001',
          publisher: 'PIB Fact Check',
          source_category: 'official_government',
          category_label: 'Official Government Disclosure',
          stance: 'contradicts',
          excerpt: 'No 18% GST has been imposed on savings account interest.',
          source_url: 'https://pib.gov.in/factcheck',
          retrieval_date: '2026-12-23T10:00:00Z',
          scores: { rerank_score: 0.96 },
          citation_verification: {
            citation_status: 'verified_public_url',
            excerpt_provenance: 'local_verified_archive',
            has_valid_url: true,
            publication_date_display: 'unknown',
          },
        }}
      />
    );
    expect(screen.getByText(/Pub: unknown/i)).toBeInTheDocument();
    unmount();

    const knInv = {
      investigation_id: 'INV-TEST-KN',
      created_at: '2026-12-25T10:00:00Z',
      original_input: 'ಕೇಂದ್ರ ಬಜೆಟ್ 2024 ರಲ್ಲಿ ಬಂಡವಾಳ ವೆಚ್ಚಕ್ಕಾಗಿ ರೂ 11.11 ಲಕ್ಷ ಕೋಟಿ ಮೀಸಲಿಡಲಾಗಿದೆ.',
      detected_language: { code: 'kn', name: 'Kannada' },
      requested_language: 'kn',
      overall_verdict: 'SUPPORTED',
      overall_verdict_kn: 'ಸಾಕ್ಷ್ಯದಿಂದ ಬೆಂಬಲಿತವಾಗಿದೆ (Supported)',
      reasoning_summary: 'Supported by primary sources.',
      reasoning_summary_kn: 'ತೀರ್ಮಾನ: ಸಾಕ್ಷ್ಯದಿಂದ ಬೆಂಬಲಿತವಾಗಿದೆ (Supported).',
      uncertainty: { level: 'grounded_multi_source', explanation: 'Grounded in 2 sources.' },
      limitations: [],
      claims: [],
      supporting_sources: [],
      contradicting_sources: [],
      context_sources: [],
      verdict_stability: {
        stability_classification: 'fragile_single_source',
        missing_information: ['External live APIs unconfigured.'],
        weakly_supported_assumptions: ['Single independent source cluster.'],
        hypothetical_revision_conditions: [
          { label: 'HYPOTHETICAL SCENARIO (NOT EVIDENCE)', trigger: 'Official revision', potential_impact: 'May change verdict.' },
        ],
        disclaimer: 'NOT a probability simulator.',
      },
    };
    render(<MemoryRouter><InvestigationResultView investigation={knInv} /></MemoryRouter>);
    expect(screen.getByRole('region', { name: /Verdict Stability Explorer/i })).toBeInTheDocument();
    expect(screen.getByText(/HYPOTHETICAL SCENARIO \(NOT EVIDENCE\)/i)).toBeInTheDocument();
  });
});
