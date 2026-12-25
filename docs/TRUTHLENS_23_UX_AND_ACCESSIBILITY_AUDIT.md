# TruthLens 2.3 — Frontend UX & Accessibility Audit

**Date:** 2026-12-23 · **Branch:** `feature/truthlens-2.3-reliability`  
**Automated Frontend Suite:** `frontend/src/__tests__/TruthLensApp.test.jsx` (`vitest` + `@testing-library/react` + `jsdom`)

---

## 1. TruthLens 2.3 Frontend Improvements

1. **Central `Start Investigation` Entry Point (`/investigate`):**
   - Primary CTA from Hero, Topbar, and top Sidebar item.
   - Clean tablist (`role="tablist"`) for all 6 input types (`Text / Claim`, `Article URL`, `Live News Item`, `Image`, `Audio`, `Video`), showing exact **Modules That Will Run** vs **Intentionally Skipped** vs **Honest Scope Notes**.
   - Added safe **`Cancel Investigation`** button wired to `AbortController` (`signal`) during active requests, plus accessible `aria-busy` state and actionable `"Recovery tip"` error banners (`role="alert"`).
2. **Citation Provenance in `EvidenceCard.jsx`:**
   - Displays `Pub: <date | unknown>`, `Citation: <verified_public_url | local_archive_reference>`, `Origin: <local_verified_archive | rss_feed_summary | wikimedia_rest_api>`, `Retrieved: <date>`, and direct `"Open Original Source"` external links (`rel="noopener noreferrer"`).
3. **Honest Scope & Separation Disclosures:**
   - `DeepfakePage.jsx`: `"Signal-Level Forensic Screening · Neural Deepfake Classifier Pending"`.
   - `LiveNewsPage.jsx`: `"RSS Article Ingestion Feed · Not a Live TV Broadcast Stream"`.
   - `InvestigationResultView.jsx`: Renders full unified multimodal modules, emotion decoupling disclaimer, and forensic screening limitations cleanly when reopened from `/history`.
4. **Automated Frontend Test Suite (`npm test`):**
   - **`5 / 5` Vitest tests PASSED** (`StartInvestigationPage` 6 tabs & module plan, short-input error + recovery guidance, `EvidenceCard` citation/unknown-date/link rendering, bilingual Kannada result + unified modules rendering, and honest Forensic/RSS disclosures).
5. **Production Build:** `npm run build` succeeded (`2,679` modules, `0` errors).

---

## 2. Responsiveness, Accessibility & Known UX Gaps

- **Verified:** Desktop (`1440×900`) and Mobile (`390×844`, zero horizontal overflow, fixed topbar height `95.65px` with zero clipping), `prefers-reduced-motion` media query, semantic headings, ARIA `tablist`/`tab`/`alert`/`aria-live="polite"`, and `0` broken images across live RSS thumbnails.
- **Known Gaps (Honest Disclosure):**
  1. Main JS bundle (`dist/assets/index-*.js`) is `1,011 KB` (`300 KB` gzip) — route-level `React.lazy()` code splitting should be added to improve first-load LCP on mobile networks.
  2. External moderated usability testing with first-time non-technical English and Kannada users has **not** yet been conducted.

**Gate G11 Verdict:** **`PARTIALLY PASSED`** (Vitest `5/5`, `npm run build` `0` errors, automated desktop/mobile browser UAT passed; external human usability testing & bundle code-splitting outstanding).
