# TruthLens 2.0 Visual Design System

## 1. Visual Direction
A restrained, high-trust editorial fact-checking SaaS aesthetic — designed for ordinary citizens, journalists, and researchers verifying claims in English and Kannada.

## 2. Color Tokens (WCAG AA Accessible Contrast)
- **Page Canvas (`--bg-canvas`):** `#F8FAFC`
- **Card Surface (`--bg-surface`):** `#FFFFFF`
- **Muted Surface (`--bg-subtle`):** `#F1F5F9`
- **Borders:** `#E2E8F0` (subtle), `#CBD5E1` (interactive hover/focus)
- **Ink Typography:** `#0F172A` (primary, 16.5:1 on white), `#334155` (body), `#64748B` (meta/caption)
- **Primary Action Accent:** `#1D4ED8` (hover `#1E40AF`, soft tint `#EFF6FF`)

## 3. Non-Binary 9-Class Verdict Visual Treatments (Icon + Label + Distinct Semantic Palette)
Never relies solely on red/green color cues; every verdict pairs a distinct Lucide icon, plain-language English + Kannada label, border, and accessible tint:
- `SUPPORTED`: Emerald `#047857` / `#ECFDF5` + `CheckCircle2`
- `CONTRADICTED`: Crimson `#B91C1C` / `#FEF2F2` + `XCircle`
- `MISLEADING_CONTEXT`: Amber `#B45309` / `#FFFBEB` + `AlertTriangle`
- `PARTIALLY_SUPPORTED`: Indigo `#3730A3` / `#EEF2FF` + `Scale`
- `OUTDATED_INFORMATION`: Slate-Blue `#0369A1` / `#F0F9FF` + `Clock`
- `OPINION_OR_NON_FACTUAL`: Neutral Slate `#334155` / `#F1F5F9` + `MessageSquare`
- `SATIRE_OR_PARODY`: Violet `#6D28D9` / `#F5F3FF` + `Smile`
- `UNVERIFIABLE`: Warm Stone `#57534E` / `#F5F5F4` + `HelpCircle`
- `INSUFFICIENT_EVIDENCE`: Neutral Gray `#475569` / `#F8FAFC` (dashed border) + `ShieldAlert`

## 4. Typography & Spacing
- **UI Sans:** `'Plus Jakarta Sans', 'Noto Sans Kannada', system-ui, sans-serif`
- **Monospace (IDs, citations, timestamps):** `'JetBrains Mono', monospace`
- **Scale:** `0.75rem` caption, `0.875rem` secondary, `0.95rem` body, `1.25rem` section title, `1.75rem–2.25rem` hero heading.
- **Spacing Grid:** 4px base (`0.25rem` increments), generous `1.5rem` card padding, max reading container `1120px`.
- **Responsive Breakpoints:** Desktop (`>=1024px` sticky sidebar/top nav), Tablet (`768px–1023px` collapsible drawer), Mobile (`<768px` stacked cards, full-width buttons, 44px minimum touch targets).
