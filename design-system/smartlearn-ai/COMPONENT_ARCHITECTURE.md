# SmartLearn AI — Django Component Architecture

> **Architecture Goal:** Reuse clean, dependency-free **Django template partials** + Tailwind CSS v4 utilities + Vanilla JS so all 33 templates share one cohesive academic SaaS interface. Zero React / Next.js.

---

## 1. Proposed Partial Tree (`templates/components/`)

Existing partials (keep & refine):
- `templates/components/navbar.html` — Public top bar (sticky, glass surface, responsive drawer)
- `templates/components/footer.html` — Public footer with accessible link groups & attribution
- `templates/components/messages.html` — Django flash alerts (`success`, `error`, `warning`, `info`)

New reusable partials to add during implementation:
- `templates/components/page_header.html` — Consistent workspace page header (breadcrumb/eyebrow, title, description, right-aligned CTA slot).
- `templates/components/kpi_card.html` — Standardized metric card (label, value with `tabular-nums`, semantic pill/caption, optional SVG icon badge, honest empty fallback).
- `templates/components/status_badge.html` — Unified tinted pill badge (`success`, `info`, `teal`, `warning`, `danger`, `neutral`) with dot/icon + crisp label.
- `templates/components/empty_state.html` — Dashed-border empty state with icon box, headline, explanation, and optional primary action link.
- `templates/components/form_field.html` — Accessible Django form field wrapper (label, required indicator, widget, helper text, field-level `role="alert"` error message).
- `templates/components/pagination_or_meta.html` — Optional compact table footer metadata (`Showing X records`).
- `templates/components/disclaimer_banner.html` — Consistent subtle note for ML estimates, CRNN OCR scope, and Gemini AI guidance.

---

## 2. Django Include Contracts (Examples)

### KPI Card (`kpi_card.html`)
```django
{% include "components/kpi_card.html" with
  label="Estimated Final Grade"
  value=prediction.grade.predicted_grade
  unit="/ 20"
  meta="ML Estimate · Good (14–16)"
  tone="brand"
  icon="chart"
%}
```
- When `value` is `None`/empty, render an honest muted state (`No estimate yet`), never `0` or fabricated numbers.

### Status Badge (`status_badge.html`)
```django
{% include "components/status_badge.html" with text="At Risk" tone="danger" dot=True %}
{% include "components/status_badge.html" with text="Completed" tone="success" dot=True %}
{% include "components/status_badge.html" with text="Roman Urdu" tone="teal" %}
```

### Empty State (`empty_state.html`)
```django
{% include "components/empty_state.html" with
  title="No study plan yet"
  description="Launch the Study Planner Agent to build a realistic roadmap from your academic record."
  cta_label="Create Study Plan"
  cta_url="study_agent:hub"
  icon="calendar"
%}
```

### Form Field (`form_field.html`)
```django
{% include "components/form_field.html" with field=form.goal hint="Example: Prepare for Calculus midterms in 7 days." %}
```
- Renders `<label for="{{ field.id_for_label }}">`, injects `aria-invalid="true"` and `aria-describedby` when `field.errors` exists.

---

## 3. Navigation & Sidebar Architecture (`dashboard_base.html`)

Organize the Navy-900 sidebar into **3 clear, truthful groups** (fixing the stale "Soon" links currently in `student_dashboard.html`):

1. **Workspace**
   - Dashboard (`accounts:dashboard`)
   - My Records / Academic Records (`academics:student_records` / `academics:teacher_records`)
   - Handwriting Recognition / Submissions (`handwriting:list` / `handwriting:teacher_list`)
2. **AI & Study Planning**
   - AI Study Tools Hub (`genai:hub`) — Notes, MCQs, Explainer, Summarizer, Chat
   - Study Planner Agent (`study_agent:hub`) — Live Phase 6 agentic tool-caller
3. **Account**
   - My Profile (`accounts:profile`)
   - Public Home (`core:home`)

Footer: User avatar/initials, full name, role badge, CSRF-protected POST **Sign Out** button.

---

## 4. Vanilla JS Interaction Modules (`static/js/main.js`)

Keep JS dependency-free, modular, and reduced-motion aware:
1. `initMobileMenu()` *(existing)* — Public navbar drawer + Escape focus return.
2. `initNavbarScrollState()` *(existing)* — Scroll elevation polish.
3. `initScrollReveal()` *(existing)* — Subtle entrance animations.
4. `initPasswordToggles()` *(existing)* — Accessible show/hide password.
5. `initDashboardSidebar()` *(existing)* — Mobile slide-over sidebar drawer.
6. `initSubmitLocks()` *(new during implementation)* — Disables form submit buttons with inline SVG spinner on valid submit for Gemini AI / Agentic Planner / CRNN uploads (prevents double-POSTs).
7. `initImageUploadPreview()` *(new during implementation)* — Drag-and-drop / file-select preview polish for Handwriting OCR & Profile avatar uploads.
8. `initCharCounters()` *(new during implementation)* — Live accessible character counter on AI prompt/summarizer textareas.

---

## 5. Chart Styling Rules (Lightweight SVG / Chart.js Only If Added Later)

- **Zero heavy JS charting frameworks required** for KPI bars or simple period-grade progression (`G1 → G2 → G3 est.`): clean accessible inline SVG or CSS progress/bullet bars keep bundle size tiny.
- **Line/Area Chart** (when 4+ historical records exist): Primary `#2563EB` (`2.5px` solid), Benchmark `#1E3A5F` (`2px` dashed `6 4`), fill opacity `12%–18%`.
- **Progress / Bullet Bar** (study plan completion, attendance %): Rounded full track `#E2E8F0`, fill `#2563EB` (or `#047857` ≥ 80%, `#B45309` < 75%), target marker tick `#0F172A`, paired with numeric text label directly alongside.
- **Mandatory Fallback:** Always render exact numeric values in visible text or an HTML `<table>` so screen readers and color-blind users get complete information.
