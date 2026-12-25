# SmartLearn AI — Page-by-Page UI Redesign Roadmap

> **Inventory:** All **33 existing HTML templates** across Phases 1–6.  
> **Safety Rule:** Redesign HTML/CSS/JS presentation ONLY — never alter Django views, models, migrations, URL names, RBAC, ML/DL artifacts, or Gemini/agent logic.

---

## Sprint 0 — Foundations & Shared Components
- Apply approved tokens from [tokens.css](file:///c:/Users/DELL/OneDrive/Desktop/SmartLearn_AI/design-system/smartlearn-ai/tokens.css) into `static/css/input.css` and compile via `npm run build:css`.
- Create reusable partials under `templates/components/` (`page_header.html`, `kpi_card.html`, `status_badge.html`, `empty_state.html`, `form_field.html`, `disclaimer_banner.html`).
- Polish `templates/base.html`, `templates/dashboard_base.html` (unified 3-group sidebar, active pills, top bar polish), `templates/components/navbar.html`, `footer.html`, `messages.html`, and `templates/403.html`.
- Extend `static/js/main.js` with submit-lock spinners, character counters, and upload previews.

**QA Gate:** Run `npm run build:css` + Playwright screenshots of `/` and `403` at `1440px` / `390px`.

---

## Sprint 1 — Public Landing & Authentication (`core`, `accounts`)
| Template | Key Redesign Improvements |
| --- | --- |
| `templates/home.html` | Stronger editorial hero hierarchy, crisp bento features grid showcasing all 6 real AI/ML/DL modules (no fake stats), clean student/teacher value split, concise "How It Works" timeline, calm Navy CTA band. |
| `templates/accounts/login.html` | Split academic auth card (brand trust panel on `lg+`, crisp form card on all screens), accessible password toggle, inline errors. |
| `templates/accounts/register.html` | Clean Student/Teacher role selector cards (preserving exact radio/select form field), clear password guidance, inline validation. |
| `templates/accounts/approval_pending.html` | Calm status card with amber pending icon badge, clear next steps, safe logout/home links. |
| `templates/accounts/profile.html` | Avatar upload preview card, two-column personal info form with locked read-only email/role badges, honest feedback states. |

**QA Gate:** Playwright checks for form focus states, password toggle, mobile menu drawer, and `accounts` test suite.

---

## Sprint 2 — Role-Based Dashboards (`accounts`)
| Template | Key Redesign Improvements |
| --- | --- |
| `templates/accounts/student_dashboard.html` | **Fix stale "Soon" sidebar block.** Refined welcome banner, 4-column `kpi_card` row (`G3 Estimate`, `At-Risk Status`, `Attendance`, `Active Study Plan %`), visual progress/bullet bars, clean live quick-action hub linking ML, Handwriting, GenAI, and Study Planner Agent. |
| `templates/accounts/teacher_dashboard.html` | Clean executive cohort summary (assigned students, at-risk count, recent records, handwriting submissions), quick-action tiles, card-nested recent activity table. |

**QA Gate:** Playwright desktop (`1440px`), tablet (`768px`), mobile (`390px`) screenshots verifying RBAC views + zero horizontal overflow.

---

## Sprint 3 — Academics & ML Insights (`academics`)
| Template | Key Redesign Improvements |
| --- | --- |
| `templates/academics/student_records.html` | Card-nested responsive table (`overflow-x-auto`), tabular grades, semantic risk badges, empty state CTA, ML disclaimer banner. |
| `templates/academics/teacher_records.html` | Search/action bar alignment, clean student roster table with quick View/Edit actions and status pills. |
| `templates/academics/record_detail.html` | Two-column layout: ML prediction spotlight card (G3 estimate, category band, risk probability bar + disclaimer) beside structured academic record metrics. |
| `templates/academics/record_form.html` | Grouped fieldset cards (Student & Period Grades · Attendance & Assignments · Study Habits & Teacher Notes) using `form_field.html`. |

**QA Gate:** Verify `academics` tests pass + Playwright check on table overflow at `390px`.

---

## Sprint 4 — Handwriting Recognition (`handwriting`)
| Template | Key Redesign Improvements |
| --- | --- |
| `templates/handwriting/student_list.html` | Clean submission grid/table with image thumbnails, status pills (`COMPLETED`, `PROCESSING`, `FAILED`), empty state. |
| `templates/handwriting/teacher_list.html` | Authorized cohort submissions card table with student badge, OCR result preview, timestamp, View button. |
| `templates/handwriting/upload.html` | Modern dashed drag-and-drop image upload zone with live preview, format/size guidance, submit spinner lock, honest OCR disclaimer. |
| `templates/handwriting/detail.html` | Side-by-side original image vs. recognized word card (clean large display typography for recognized word), model version metadata pill, safe failure banner. |

**QA Gate:** Verify `handwriting` tests pass + Playwright upload preview check.

---

## Sprint 5 — Generative AI Studio (`genai_assistant`)
| Template | Key Redesign Improvements |
| --- | --- |
| `templates/genai_assistant/hub.html` | Calm 5-tool AI workspace bento grid (Notes, MCQs, Explainer, Summarizer, Chatbot) with recent activity card. |
| `templates/genai_assistant/notes.html` | Clean input + rendered `.ai-prose` split layout with submit lock & copy-friendly card. |
| `templates/genai_assistant/mcqs.html` | Config card (topic, count, difficulty) + structured interactive-style MCQ cards with clear answer reveal/explanation hierarchy. |
| `templates/genai_assistant/explainer.html` | Prominent English / Roman Urdu toggle pill (`aria-pressed` feel), structured explanation card with `.ai-prose`. |
| `templates/genai_assistant/summarizer.html` | Wide textarea with live character counter (`initCharCounters`), concise summary output card. |
| `templates/genai_assistant/chat.html` | Calm 21st-inspired AI workspace: collapsible session list, readable message bubbles, anchored rounded prompt composer with submit spinner. |
| `templates/genai_assistant/history.html` | Filterable-looking clean card table with tool-type tinted pills, timestamps, View/Delete actions. |
| `templates/genai_assistant/detail.html` | Clean reading view (`max-w-3xl`) for saved notes/MCQs/summaries with safe CSRF POST delete button. |

**QA Gate:** Verify `genai_assistant` tests pass + Playwright check on chat composer & `.ai-prose` contrast.

---

## Sprint 6 — Agentic AI Study Planner (`study_agent`)
| Template | Key Redesign Improvements |
| --- | --- |
| `templates/study_agent/hub.html` | Guided planning composer (Goal, Subjects, Days, Hours/day, English/Roman Urdu) beside active study plan card & session history list. |
| `templates/study_agent/session_detail.html` | Clean **Agent Reasoning Trace** vertical timeline (steps 1–6 tool calls with status pills, execution ms, safe args/outputs) + final summary card. |
| `templates/study_agent/plan_detail.html` | Day-by-day roadmap cards with real completion progress bar, priority pills (`HIGH`/`MEDIUM`/`LOW`), student-only explicit status controls, verified internal SmartLearn AI resource cards. |

**QA Gate:** Verify `study_agent` tests pass + full Phase 1–6 visual regression sweep in Playwright MCP (`375px`, `768px`, `1024px`, `1440px`) + final `manage.py check` + `npm run build:css`.
