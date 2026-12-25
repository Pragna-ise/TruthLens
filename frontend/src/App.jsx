import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import AppLayout from './components/layout/AppLayout';

// Route-level code splitting with React.lazy() across all 10 retained TruthLens 2.8 sections
const OverviewPage = lazy(() => import('./pages/OverviewPage'));
const LiveNewsPage = lazy(() => import('./pages/LiveNewsPage'));
const MultimodalVerificationPage = lazy(() => import('./pages/MultimodalVerificationPage'));
const EmotionPage = lazy(() => import('./pages/EmotionPage'));
const EvidenceExplorerPage = lazy(() => import('./pages/EvidenceExplorerPage'));
const InformationDnaPage = lazy(() => import('./pages/InformationDnaPage'));
const CommunityEvidencePage = lazy(() => import('./pages/CommunityEvidencePage'));
const HistoryPage = lazy(() => import('./pages/HistoryPage'));
const SystemHealthPage = lazy(() => import('./pages/SystemHealthPage'));
const SettingsPage = lazy(() => import('./pages/SettingsPage'));

// Detail & shareable report routes (accessible from History / Multimodal Verification)
const InvestigationDetailPage = lazy(() => import('./pages/InvestigationDetailPage'));
const SharedReportPage = lazy(() => import('./pages/SharedReportPage'));

function RouteLoader() {
  return (
    <div className="tl-stack" style={{ gap: '0.9rem' }} role="status" aria-live="polite" aria-label="Loading workspace module">
      <div className="tl-skeleton" style={{ height: '92px', borderRadius: '14px' }} />
      <div className="tl-grid-3">
        <div className="tl-skeleton" style={{ height: '140px', borderRadius: '14px' }} />
        <div className="tl-skeleton" style={{ height: '140px', borderRadius: '14px' }} />
        <div className="tl-skeleton" style={{ height: '140px', borderRadius: '14px' }} />
      </div>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Suspense fallback={<RouteLoader />}>
        <Routes>
          <Route element={<AppLayout />}>
            {/* Exact 10 Retained Primary Navigation Routes */}
            <Route path="/" element={<OverviewPage />} />
            <Route path="/live-news" element={<LiveNewsPage />} />
            <Route path="/multimodal-verify" element={<MultimodalVerificationPage />} />
            <Route path="/emotion" element={<EmotionPage />} />
            <Route path="/evidence-explorer" element={<EvidenceExplorerPage />} />
            <Route path="/information-dna" element={<InformationDnaPage />} />
            <Route path="/community-evidence" element={<CommunityEvidencePage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/system-health" element={<SystemHealthPage />} />
            <Route path="/settings" element={<SettingsPage />} />

            {/* Investigation Detail & Shareable Report Routes */}
            <Route path="/investigation/:investigationId" element={<InvestigationDetailPage />} />
            <Route path="/report/:shareToken" element={<SharedReportPage />} />

            {/* Clean redirects from legacy / consolidated routes */}
            <Route path="/investigate" element={<Navigate to="/multimodal-verify" replace />} />
            <Route path="/sources" element={<Navigate to="/system-health" replace />} />
            <Route path="/methodology" element={<Navigate to="/evidence-explorer" replace />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}
