# SmartLearn AI — Master Design System Specification

> **Status:** Design-System-Only Specification (Phase 7 Preparation — No app files modified)  
> **Stack:** Django 6.1.4 · Django Templates · Tailwind CSS v4 (`@tailwindcss/cli v4.3.5`) · Vanilla JS  
> **Typography:** Plus Jakarta Sans (`400 / 500 / 600 / 700 / 800`)  
> **Mode:** Light-mode academic SaaS (default) · Deep Navy anchored navigation  
> **Design Dials (UI UX Pro Max):** Variance `5/10` (Balanced / Modern) · Motion `3/10` (Subtle) · Density `5/10` (Comfortable)

---

## 1. Design Research Summary

### A. UI UX Pro Max (`--design-system`, `html-tailwind`, `chart`, `ux`)
- **Product classification:** Academic SaaS / AI EdTech Dashboard (`SaaS (General)` + `Educational App` hybrid).
- **Recommended visual direction:** Clean light canvas (`#F8FAFC`), crisp elevated white cards (`#FFFFFF`), Deep Navy authority (`#1E3A5F`), Professional Blue interactive focus (`#2563EB`), restrained translucency on sticky bars only (avoid heavy glassmorphism or dark-mode-by-default).
- **Key UX & Chart rules enforced:**
  - Always use **SVG icons** (Lucide/Heroicons 20–24px stroke style) — never emojis as UI icons.
  - Pair **color + text/icon/line-style** on every badge, alert, and chart series (never rely on hue alone).
  - Minimum **4.5:1** contrast for normal text, **3:1** for large text and UI boundaries.
  - Tables always wrap in `overflow-x-auto` containers (or transform cleanly on narrow viewports).
  - Empty states always explain *why* nothing is shown and provide a clear next CTA (never blank white boxes or fake placeholder data).
  - Charts: Line/area chart for `G1 → G2 → G3 (est.)` trends (only when sufficient points exist), bullet/progress bar for attendance & study-plan completion, always with accessible text/table fallback.
  - Forms: visible `<label>`, helper text, field-level errors, validate on blur/submit (not prematurely on focus/first keystroke).

### B. 21st.dev Curated Inspiration (Preview-Only — 0/2 Code-Fetch Credits Spent)
All patterns below were inspected via `find` thumbnails and shown in the gallery; **structure and interaction only** are adapted into Django HTML + Tailwind CSS v4 + Vanilla JS (zero React/Next.js):
1. **Instructor Course Dashboard** (`id 51059`) — LMS sidebar hierarchy, role context header, clean empty-to-active card flow.
2. **Dashboard Shell** (`id 43212`) — Collapsible desktop sidebar becoming a smooth mobile slide-over drawer.
3. **Advanced Stats** (`id 19070`) — Clean KPI stat strip paired above a soft-gradient trend chart card.
4. **KPI Stat Card** (`id 47840`) — High-clarity metric number, concise uppercase label, semantic delta badge.
5. **Minimal AI Dev Workspace** (`id 45469`) — Focused off-white AI workspace with calm sidebar + reading canvas.
6. **Prompt Composer** (`id 29337`) — Structured rounded composer card with character counter, inline tool pills, and clear send button.
7. **Sidebar Nav Group** (`id 24865`) — Grouped sections with subtle active state and chevron disclosure.
8. **Card Table** (`id 22174`) — Data table nested cleanly inside a titled card with aligned numeric columns and semantic status pills.
9. **Status Badge** (`id 4869`) — Tinted pill badges pairing crisp icon + label (`Pending`, `In Progress`, `Success`, `Failed`).
10. **Chart Data Empty State** (`id 26586`) — Dashed-border centered card with icon, clear copy, and single primary CTA.

### C. Findings from Existing Template Audit (To Resolve During Implementation)
1. `templates/accounts/student_dashboard.html` still displays **stale "Soon" sidebar labels** for `AI Study Assistant`, `Deep Learning`, and `Agentic Study Plan` even though Phases 4–6 are live.
2. Several templates apply shadows via inline `style="box-shadow: var(--shadow-card);"` instead of Tailwind v4 theme utilities (`shadow-card`).
3. `static/css/input.css` `@source` directives explicitly cover `templates/**`, `core/templates/**`, and `static/js/**` — good practice to verify no template drops outside `templates/` if apps expand later.
4. Shared UI patterns (KPI card, status badge, empty state, form field wrapper, page header) are duplicated inline across templates and should be centralized into `templates/components/*.html`.

---

## 2. Brand Identity & Color System

Preserves SmartLearn AI's established Deep Navy + Professional Blue identity while adding complete semantic, neutral, interactive, and chart tokens (all verified for light-mode contrast).

### Core Brand
| Role | Token | Hex | Contrast Note |
| --- | --- | --- | --- |
| Navy 950 (Deepest heading/footer) | `--color-navy-950` | `#0B192C` | `17.5:1` on white |
| Navy 900 (Sidebar bg / hover) | `--color-navy-900` | `#11243E` | `15.2:1` on white |
| Navy 800 (**Primary Brand Navy**) | `--color-navy-800` | `#1E3A5F` | `11.5:1` on white |
| Navy 700 (Active sidebar/hover) | `--color-navy-700` | `#274B7A` | `8.8:1` on white |
| Navy 600 (Secondary navy accent) | `--color-navy-600` | `#335F99` | `6.5:1` on white |
| Brand 700 (Hover / link text) | `--color-brand-700` | `#1D4ED8` | `6.7:1` on white |
| Brand 600 (**Primary Action Blue**) | `--color-brand-600` | `#2563EB` | `5.1:1` white-on-blue |
| Brand 500 (Decorative / icon on dark) | `--color-brand-500` | `#3B82F6` | Large/icon use only |
| Brand 100 (Soft ring / badge border) | `--color-brand-100` | `#DBEAFE` | Surface tint |
| Brand 50 (Active light pill / info bg) | `--color-brand-50` | `#EFF6FF` | Surface tint |

> **Design Note on UI UX Pro Max Orange Accent (`#EA580C`):** Keep **SmartLearn AI's primary CTA in Deep Navy (`#1E3A5F`) / Blue (`#2563EB`)** to preserve academic trust and brand consistency. Reserve warm amber (`#B45309` / `#FEF3C7`) strictly for warning/developing states, avoiding generic flashy orange CTAs.

### Neutrals, Surfaces & Text Hierarchy
| Role | Token | Hex | Usage |
| --- | --- | --- | --- |
| Page Canvas (Dashboard) | `--color-surface-subtle` | `#F8FAFC` | Main app background |
| Card / Primary Surface | `--color-surface` | `#FFFFFF` | Cards, header, modals, inputs |
| Muted Surface | `--color-surface-muted` | `#EFF3F8` | Hover rows, table header, subtle chips |
| Elevated Inset | `--color-surface-inset` | `#F1F5F9` | Prompt bar, code inline, skeleton base |
| Subtle Border | `--color-border-subtle` | `#E2E8F0` | Cards, dividers, table rows |
| Strong Border | `--color-border-strong` | `#CBD5E1` | Inputs, secondary buttons |
| Primary Ink | `--color-ink-primary` | `#0F172A` | Headings, body copy (`17.7:1`) |
| Secondary Ink | `--color-ink-secondary` | `#475569` | Descriptions, metadata (`7.6:1`) |
| Muted Ink | `--color-ink-muted` | `#64748B` | Captions, placeholders, labels (`4.7:1`) |

### Semantic Status Colors
| State | Text / Icon | Soft Background | Border | Academic Mapping |
| --- | --- | --- | --- | --- |
| **Success** | `#047857` | `#ECFDF5` | `#A7F3D0` | `Not At Risk`, `COMPLETED`, `Approved`, `Excellent` |
| **Info** | `#1D4ED8` | `#EFF6FF` | `#BFDBFE` | `IN_PROGRESS`, `Good`, `PROCESSING`, active links |
| **Teal (AI)** | `#0F766E` | `#F0FDFA` | `#99F6E4` | AI-generated insights, Roman Urdu badge, OCR ready |
| **Warning** | `#B45309` | `#FFFBEB` | `#FDE68A` | `Pending Approval`, `Developing`, `MEDIUM` priority |
| **Danger** | `#B91C1C` | `#FEF2F2` | `#FECACA` | `At Risk`, `FAILED`, `HIGH` priority, destructive |
| **Neutral** | `#475569` | `#F1F5F9` | `#CBD5E1` | `TODO`, `SKIPPED`, `LOW` priority, unavailable |

### Chart Series Palette (Accessible Distinct Hues + Patterns)
1. Series 1 (Primary Grade / Trend): `#2563EB` (solid line, 2.5px)
2. Series 2 (Benchmark / Period Comparison): `#1E3A5F` (dashed line `6 4`, 2px)
3. Series 3 (Completion / Positive Target): `#047857` (solid bar or dotted line)
4. Series 4 (AI / Handwriting Metric): `#0F766E`
5. Series 5 (At-Risk / Threshold Alert): `#B91C1C` (dashed threshold line)
6. Qualitative Zone Bands: Low `#FEE2E2` · Developing `#FEF3C7` · Good `#DBEAFE` · Excellent `#D1FAE5`

---

## 3. Typography, Spacing, Radius & Elevation

### Typography Scale (`Plus Jakarta Sans`)
| Role | Size / Line-Height | Weight | Tracking | Tailwind Class |
| --- | --- | --- | --- | --- |
| Hero Display (H1 landing) | `48px / 54px` (`clamp(2.25rem, 4vw, 3rem)`) | `800` | `-0.025em` | `text-4xl lg:text-5xl font-extrabold tracking-tight leading-[1.12]` |
| Page Title (Dashboard H1) | `24px / 32px` | `800` | `-0.02em` | `text-2xl font-extrabold tracking-tight` |
| Section Heading (H2) | `20px / 28px` | `700` | `-0.015em` | `text-xl font-bold tracking-tight` |
| Card Title (H3) | `16px / 24px` | `700` | `-0.01em` | `text-base font-bold` |
| Body Standard | `15px / 24px` (`1.6`) | `400` | `0` | `text-[15px] leading-relaxed` |
| Body Compact / Table Cell | `14px / 20px` | `400–500` | `0` | `text-sm leading-5` |
| KPI Value | `30px–36px / 36px` | `800` | `-0.03em` | `text-3xl font-extrabold tabular-nums` |
| UI Label / Button | `14px / 20px` | `600` | `0` | `text-sm font-semibold` |
| Overline / Column Header | `11px–12px / 16px` | `700` | `+0.06em` | `text-[11px] font-bold uppercase tracking-wider` |
| Caption / Helper | `12px / 16px` | `400–500` | `0` | `text-xs text-ink-muted` |

*Always apply `tabular-nums` to KPI numbers, percentages, grades (`G1/G2/G3`), dates, and table metric columns.*

### Spacing System (4px Base Grid — Comfortable Density `5/10`)
- Micro: `4px` (`gap-1`) · Tight: `8px` (`gap-2`) · Inner control: `12px` (`gap-3`)
- Base: `16px` (`p-4`, `gap-4`) · Card compact: `20px` (`p-5`) · Card standard: `24px` (`p-6`)
- Section gap: `24px–32px` (`space-y-6` / `mt-8`) · Landing section padding: `64px–96px` (`py-16 lg:py-24`)
- Page horizontal gutters: `px-4 sm:px-6 lg:px-8`
- Max content widths: Landing `max-w-7xl` · Dashboards `max-w-6xl` · Forms/Reading `max-w-3xl`

### Border Radius Scale
- Badge / Chip: `9999px` (`rounded-full`)
- Small icon box / Tag: `6px–8px` (`rounded-md` / `rounded-lg`)
- Buttons & Form Inputs: `10px` (`rounded-[10px]` or `rounded-lg`)
- Standard Card / KPI Tile / Alert: `14px–16px` (`rounded-2xl` / `rounded-xl`)
- Feature / Hero Container / Modal: `20px` (`rounded-2xl` / `rounded-[20px]`)

### Elevation & Shadow Scale (Tailwind v4 `@theme`)
- `shadow-xs`: Subtle button lift (`0 1px 2px rgba(11, 25, 44, 0.05)`)
- `shadow-card`: Default card rest (`0 1px 2px rgba(15, 23, 42, 0.04), 0 4px 12px rgba(15, 23, 42, 0.04)`)
- `shadow-card-hover`: Interactive card hover (`0 10px 24px rgba(15, 23, 42, 0.08), 0 2px 6px rgba(15, 23, 42, 0.04)`)
- `shadow-elevated`: Dropdowns, drawers, modals (`0 20px 48px rgba(11, 25, 44, 0.14), 0 4px 12px rgba(11, 25, 44, 0.06)`)
- `ring-focus`: `0 0 0 3px rgba(37, 99, 235, 0.25)` paired with `2px solid #2563EB` outline.

---

## 4. Core Component Specifications (Summary)

Full include contracts and Tailwind recipes live in [COMPONENT_ARCHITECTURE.md](file:///c:/Users/DELL/OneDrive/Desktop/SmartLearn_AI/design-system/smartlearn-ai/COMPONENT_ARCHITECTURE.md).

| Component | Standard Specification |
| --- | --- |
| **Buttons** | 4 variants (`primary` Navy 800, `brand` Blue 600, `secondary` white + border-strong, `ghost`, `danger` Red 700). Min height `40px` (`44px` on mobile touch targets). Disabled: `opacity-50 cursor-not-allowed`. `cursor-pointer` always on interactive buttons. |
| **Cards** | `bg-white border border-border-subtle rounded-2xl p-6 shadow-card`. Interactive cards add `hover:border-border-strong hover:shadow-card-hover transition`. |
| **KPI Cards** | Uppercase muted label (`11px`), `30px` `extrabold tabular-nums` value, compact semantic badge/caption below, optional top-right soft-tinted SVG icon box (`h-10 w-10 rounded-xl`). Never fake numbers when empty. |
| **Form Fields** | Visible `<label>` above input (`text-sm font-semibold text-navy-900`), `min-h-[44px] w-full rounded-lg border border-border-strong bg-white px-3.5 text-sm`, helper text in `ink-muted`, error state `border-red-500` + inline `<p role="alert">` directly under field. |
| **Badges** | `inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold border` pairing icon or dot + concise text (e.g., `ML Estimate`, `At Risk`, `Roman Urdu`, `Completed`). |
| **Navbar (Public)** | Sticky `h-16 bg-white/92 backdrop-blur-md border-b border-border-subtle`. Logo left, ≤4 nav links center, Auth CTAs right, `44×44px` hamburger button on `<md`. |
| **Sidebar (Dashboard)** | Fixed `w-64 bg-navy-900 text-slate-200`, grouped sections (`Workspace`, `AI & Planning`, `Account`), active pill `bg-brand-600 text-white` with `aria-current="page"`, user card + POST CSRF Logout footer. Slide-over drawer on `<lg` with backdrop & Escape close. |
| **Tables** | Nested inside titled card (`min-w-0` on parent grid/flex items), wrapped in `overflow-x-auto`. Sticky subtle header `bg-surface-subtle text-[11px] font-bold uppercase tracking-wider text-ink-muted`. Row hover `hover:bg-surface-muted/60`, numeric columns right-aligned `tabular-nums`, status pills aligned cleanly. |
| **Empty States** | Centered dashed-border container (`border-2 border-dashed border-border-strong bg-surface-subtle/60 rounded-2xl p-8 text-center`) with muted SVG icon tile, honest headline, concise explanation, and one clear primary CTA. |
| **Loading States** | Shimmer/pulse skeleton (`bg-surface-inset animate-pulse rounded-lg`) matching target layout dimensions to prevent CLS `< 0.1`. Submit buttons show inline spinner + disabled state while POSTing (especially Gemini & CRNN uploads). |
| **Alerts & Toasts** | Semantic tinted banner with left SVG icon (`role="alert"` for errors/warnings, `role="status"` for success/info), `aria-live="polite"` container. Never color-only. |
| **AI Markdown (`.ai-prose`)** | Refined heading spacing, readable `65ch–72ch` measure, crisp table borders, navy code blocks, subtle blue callout blockquotes. Keep sanitized via existing `nh3` pipeline. |

---

## 5. Responsive Layout Guidelines

| Breakpoint | Width | Layout Strategy |
| --- | --- | --- |
| **Mobile** | `375px–639px` | Single column, `px-4`, sidebar as slide-over drawer, tables inside `overflow-x-auto` (or stacked cards), full-width primary CTAs (`min-h-[44px]`), stacked hero & auth forms. Zero horizontal page overflow. |
| **Tablet** | `640px–1023px` | 2-column KPI & feature grids (`sm:grid-cols-2`), `px-6`, drawer sidebar below `lg`, two-column form pairs where logical. |
| **Desktop** | `1024px–1279px` | Persistent `w-64` sidebar + fluid workspace (`px-6 lg:px-8`), 2–4 column KPI grids (`lg:grid-cols-4`), balanced asymmetric content splits (`lg:grid-cols-12`). |
| **Wide** | `1280px–1440px+` | Centered container caps (`max-w-7xl` marketing, `max-w-6xl` dashboards) preserving comfortable reading line length and breathing room. |

---

## 6. Motion & Interaction Guidelines (Subtle `3/10`)

- **Hover/Focus transitions:** `150ms–200ms cubic-bezier(0.2, 0, 0, 1)` on color, border, background, and shadow only (never animate `width`/`height`).
- **Drawer & Modal enter/exit:** Enter `220ms ease-out`, exit `160ms ease-in`. Transform + opacity only.
- **Landing scroll reveal:** `0.35s–0.45s cubic-bezier(0.22, 1, 0.36, 1)` with small `y: 12px` offset via existing `IntersectionObserver` (no GSAP dependency needed).
- **Reduced motion:** `@media (prefers-reduced-motion: reduce)` disables smooth scroll, reveals elements immediately at `opacity: 1; transform: none`, and disables pulse skeletons (falls back to static inset fill).
- **Loading feedback:** Button submit lock + inline spinner during Gemini/agent/CRNN requests so users know work is running and avoid double-POSTs.

---

## 7. Accessibility Requirements (WCAG 2.1 AA)

- [ ] **Contrast:** All text ≥ `4.5:1` (`#475569` on white is `7.6:1`; `#64748B` on white is `4.7:1`); large text & borders ≥ `3:1`.
- [ ] **Keyboard Navigation:** Skip link on both `base.html` and `dashboard_base.html`; logical tab order; visible `2px solid #2563EB` focus ring (`:focus-visible`) on every interactive element; Escape closes mobile menu & sidebar drawer and returns focus to trigger.
- [ ] **Semantics & ARIA:** `<header>`, `<nav aria-label="...">`, `<main>`, `<aside>`, `<footer>`; `aria-current="page"` on active links; `aria-label` on icon-only buttons; `aria-hidden="true"` on decorative SVGs; `role="alert"` / `role="status"` on messages.
- [ ] **Touch Targets:** Minimum `44×44px` on mobile controls (`h-11 w-11` toggles, `min-h-[44px]` mobile buttons/inputs).
- [ ] **Forms:** Every input paired with `<label for="...">`; required markers explained; inline field errors linked via `aria-describedby` and `aria-invalid="true"`.
- [ ] **Charts & Data:** Always pair chart visuals with numeric labels, text legends, and accessible table/summary fallbacks.
- [ ] **Media:** Meaningful `alt` text on uploaded handwriting images and user avatars.
- [ ] **No fake UI states:** All AI estimates carry `ML Estimate` disclaimer; unavailable data shows honest empty states.

---

## 8. Companion Files in `design-system/smartlearn-ai/`
- [tokens.css](file:///c:/Users/DELL/OneDrive/Desktop/SmartLearn_AI/design-system/smartlearn-ai/tokens.css) — Proposed Tailwind v4 `@theme` & utility token stylesheet (not yet applied to `static/css/input.css`).
- [COMPONENT_ARCHITECTURE.md](file:///c:/Users/DELL/OneDrive/Desktop/SmartLearn_AI/design-system/smartlearn-ai/COMPONENT_ARCHITECTURE.md) — Django partial specs & reusable patterns.
- [IMPLEMENTATION_ROADMAP.md](file:///c:/Users/DELL/OneDrive/Desktop/SmartLearn_AI/design-system/smartlearn-ai/IMPLEMENTATION_ROADMAP.md) — Sprint-by-sprint roadmap across all 33 templates + Playwright QA gates.
- [preview.html](file:///c:/Users/DELL/OneDrive/Desktop/SmartLearn_AI/design-system/smartlearn-ai/preview.html) — Standalone static design-system showcase verified visually via Playwright MCP.
