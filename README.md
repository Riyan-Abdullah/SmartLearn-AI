<div align="center">

![SmartLearn AI 3D Hero Banner](docs/readme_assets/hero-banner.png)

<h1>SmartLearn AI</h1>

<p><strong>Full-Stack Dark 3D EdTech Platform — EDA, Classical ML, PyTorch CRNN, Google Gemini &amp; 6-Tool Agentic Study Planning</strong></p>

<br/>

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-6.1-092E20?style=for-the-badge&logo=django&logoColor=white)](https://www.djangoproject.com/)
[![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Scikit-Learn](https://img.shields.io/badge/Scikit--learn-ML%20Pipelines-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-CRNN%20%2B%20CTC-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)](https://pytorch.org/)
[![Google Gemini](https://img.shields.io/badge/Google%20Gemini-gemini--2.5--flash-8B5CF6?style=for-the-badge&logo=googlegemini&logoColor=white)](https://ai.google.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-v4%20CLI-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![Three.js](https://img.shields.io/badge/Three.js-WebGL%203D-000000?style=for-the-badge&logo=threedotjs&logoColor=white)](https://threejs.org/)
[![Chart.js](https://img.shields.io/badge/Chart.js-Progress%20Graphs-FF6384?style=for-the-badge&logo=chartdotjs&logoColor=white)](https://www.chartjs.org/)

</div>

---

## Table of Contents

- [Core Features](#core-features)
- [Live App Showcase](#live-app-showcase)
- [System Architecture](#system-architecture)
- [6-Tool Agentic AI Workflow](#6-tool-agentic-ai-workflow)
- [Verified Model Results & Visuals](#verified-model-results--visuals)
- [Quick Start & Setup Guide](#quick-start--setup-guide)
- [Project Structure](#project-structure)
- [Documentation & Notebooks](#documentation--notebooks)
- [Dataset Sources & Limitations](#dataset-sources--limitations)
- [Credits](#credits)

<div align="center">

![Divider](docs/readme_assets/section-divider.svg)

</div>

## Core Features

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>1. Exploratory Data Analysis (EDA)</h3>
      <p>Full statistical audit of the public UCI Student Performance datasets (<code>student-mat.csv</code>: <code>395</code> rows, <code>student-por.csv</code>: <code>649</code> rows) in <code>notebooks/SmartLearn_AI_EDA.ipynb</code> with grade distributions, study-time trends, outlier checks, and correlation heatmaps saved under <code>reports/figures/</code>.</p>
    </td>
    <td width="50%" valign="top">
      <h3>2. Machine Learning Predictions</h3>
      <p>Trained scikit-learn pipelines on UCI Math features (<code>studytime</code>, <code>failures</code>, <code>absences</code>, <code>G1</code>, <code>G2</code>): <strong>Random Forest Regressor</strong> (<code>R² = 0.8664</code>) &amp; <strong>Random Forest Classifier</strong> (<code>88.46%</code> At-Risk Recall, <code>0.979</code> ROC-AUC) integrated live into Student &amp; Teacher dashboards.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>3. Deep Learning Handwriting CRNN</h3>
      <p>GPU-trained PyTorch <strong>CNN + BiLSTM + CTC Loss</strong> word recognizer trained on writer-independent <strong>IAM Handwriting 3.0</strong> splits (<code>66,872</code> train / <code>18,624</code> val / <code>10,958</code> untouched test words), achieving <strong>10.50% CER</strong> and <strong>73.27% Exact Word Accuracy</strong>.</p>
    </td>
    <td width="50%" valign="top">
      <h3>4. Generative AI Study Studio</h3>
      <p>Powered by <code>google-genai</code> (<code>gemini-2.5-flash</code>) across 5 educational tools: <strong>AI Notes Generator</strong>, <strong>AI MCQ Generator</strong>, <strong>AI Topic Explainer</strong> (English &amp; Roman Urdu), <strong>AI Summarizer</strong>, and contextual multi-turn <strong>Educational Chatbot</strong> with sanitized Markdown &amp; persistent history.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>5. 6-Tool Agentic AI Study Planner</h3>
      <p>Autonomous bounded Gemini function-calling agent invoking 6 server-authorized tools (<code>get_academic_performance</code>, <code>assess_ml_risk</code>, <code>identify_weak_topics</code>, <code>create_study_plan</code>, <code>recommend_resources</code>, <code>get_progress_summary</code>) inside atomic DB transactions with full execution trace logs.</p>
    </td>
    <td width="50%" valign="top">
      <h3>6. Midnight Purple 3D Django SaaS</h3>
      <p>Dedicated <strong>Student</strong>, <strong>Approved Teacher</strong>, and <strong>Admin Control Center</strong> portals featuring interactive <strong>Three.js</strong> 3D WebGL experiences (cursor-tracking hero robot + per-page 3D emblems &amp; ambient scenes), <strong>Chart.js</strong> student progress graphs, direct password recovery, and strict RBAC.</p>
    </td>
  </tr>
</table>

<div align="center">

![Divider](docs/readme_assets/section-divider.svg)

</div>

## Live App Showcase

<table>
  <tr>
    <td width="50%" align="center">
      <strong>Public Landing Page (Navbar + 3D Robot Stage)</strong><br/>
      <img src="docs/readme_assets/screen-landing-3d.png" alt="SmartLearn AI Landing Page with Floating Navbar and 3D Robot"/>
    </td>
    <td width="50%" align="center">
      <strong>Student Dashboard &amp; Chart.js Progress Graph</strong><br/>
      <img src="docs/readme_assets/screen-student-dashboard.png" alt="Student Dashboard with ML Prediction KPIs and Interactive Progress Graph"/>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <strong>Teacher Command Dashboard &amp; Cohort Analytics</strong><br/>
      <img src="docs/readme_assets/screen-teacher-dashboard.png" alt="Teacher Dashboard with Cohort Risk Overview and Record Management"/>
    </td>
    <td width="50%" align="center">
      <strong>Admin Control Center &amp; Teacher Approval Queue</strong><br/>
      <img src="docs/readme_assets/screen-admin-dashboard.png" alt="Admin Dashboard with Platform Metrics and Teacher Approval Queue"/>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <strong>Generative AI Learning Studio (5 Study Tools)</strong><br/>
      <img src="docs/readme_assets/screen-genai-studio.png" alt="Generative AI Studio Hub with 3D Torus Knot Emblem"/>
    </td>
    <td width="50%" align="center">
      <strong>6-Tool Agentic AI Study Planner &amp; 3D Engine</strong><br/>
      <img src="docs/readme_assets/screen-agent-workspace.png" alt="Agentic AI Study Planner Workspace with 3D Orbital Engine"/>
    </td>
  </tr>
</table>

<div align="center">

![Divider](docs/readme_assets/section-divider.svg)

</div>

## System Architecture

```mermaid
flowchart TB
    Browser["Browser Client (Tailwind CSS v4, Three.js WebGL 3D, Chart.js, Vanilla JS)"]
    Django["Django 6.1 Backend (CustomUser RBAC, CSRF, Session Auth)"]

    subgraph Apps["Modular SmartLearn AI Applications"]
        Core["core (3D Landing Page)"]
        Acc["accounts (Student, Teacher & Admin Dashboards, Profile, Auth)"]
        Acad["academics (AcademicRecord CRUD & Scoped ML Inference)"]
        HW["handwriting (PyTorch CRNN Upload & Lazy Cached OCR)"]
        GenAI["genai_assistant (5 Gemini Study Tools & Persistent Chat)"]
        Agent["study_agent (6-Tool Function-Calling Loop & Atomic Plans)"]
    end

    DB[("SQLite Database (db.sqlite3)")]
    MLArt[("ML Pipelines (ml_models/*.joblib)")]
    DLArt[("CRNN Checkpoint (dl_models/handwriting_crnn_best.pth)")]
    Gemini["Google Gemini API (gemini-2.5-flash via .env GEMINI_API_KEY)"]

    Browser <-->|HTTP / Form / Multipart / JSON| Django
    Django --> Apps
    Core & Acc & Acad & HW & GenAI & Agent <--> DB
    Acad -->|Strict 5-Feature Input| MLArt
    HW -->|Inference Only torch.no_grad| DLArt
    GenAI <--> Gemini
    Agent -->|Reuses Provider & Reads ML/Records| GenAI & Acad & MLArt
```

<div align="center">

![Divider](docs/readme_assets/section-divider.svg)

</div>

## 6-Tool Agentic AI Workflow

<div align="center">

![SmartLearn AI 6-Tool Gemini Agent Pipeline](docs/readme_assets/agent-workflow.svg)

</div>

Unlike ordinary single-prompt chatbots, `study_agent` executes a **bounded server-side Gemini function-calling loop** (`AGENT_MAX_STEPS = 8`):

1. **Server Authorization First**: Student identity and teacher assignment authorization (`AcademicRecord`) are resolved exclusively from `request.user` on the Django server — LLM-supplied `student_id` tampering is ignored.
2. **Real Model Integration**: The agent reads real `AcademicRecord` data, invokes the production `.joblib` ML risk & G3 regression service, detects weak signals, generates a validated daily schedule, and commits `StudyPlan` + `StudyTask` rows inside `@transaction.atomic`.
3. **Human Ownership Boundary**: The Progress Tracker tool is strictly read-only (`mark_completed` requires explicit authenticated `POST` action by the owning student).

<div align="center">

![Divider](docs/readme_assets/section-divider.svg)

</div>

## Verified Model Results & Visuals

### Classical Machine Learning (`notebooks/SmartLearn_AI_ML.ipynb`, UCI Math `n = 395`, `80/20` Split)

| Task | Model Candidate | Key Evaluation Metrics (Held-Out Test Set) | Selection Decision |
| :--- | :--- | :--- | :--- |
| **Regression (`G3`, 0–20)** | **Random Forest Regressor** | **MAE `1.0666`** · **RMSE `1.6554`** · **R² `0.8664`** · CV MAE `0.9908` | **Selected** (`final_grade_model.joblib`) — best MAE, RMSE & R² over Gradient Boosting (`R² 0.8554`) and Linear (`R² 0.7822`) |
| **Classification (`G3 < 10`)** | **Random Forest Classifier** | **At-Risk Recall `88.46%`** · **Accuracy `91.14%`** · **F1 `0.8679`** · **ROC-AUC `0.9790`** | **Selected** (`at_risk_model.joblib`) — highest Recall (`88.46%`) vs Gradient Boosting (`84.62%`) and Logistic Regression (`84.62%`) |

*Note: Custom SmartLearn fields (`attendance_percentage`, `assignment_score`, `study_hours_per_week`) are stored for analytics and dashboard visualization and are never passed to the UCI-trained ML models.*

### Deep Learning CRNN (`notebooks/SmartLearn_AI_CRNN_GPU_Colab.ipynb`, IAM Handwriting 3.0)

- **Writer-Independent Splits**: `66,872` training words (`460` writers) · `18,624` validation words (`99` writers) · `10,958` untouched test words (no writer overlap).
- **Architecture**: Grayscale `64px`-height normalized CNN feature extractor → Bidirectional LSTM sequence encoder → linear projection → CTC Loss (`torch.nn.CTCLoss`), trained on CUDA T4 GPU (`10` epochs, best validation epoch `9`, `4,721.14s`).
- **Untouched Held-Out Test Performance**: **CER `10.50%` (`0.1050`)** · **WER `26.76%` (`0.2676`)** · **Exact Word Accuracy `73.27%` (`0.7327`)** · **Test Loss `0.3581`**.

<table>
  <tr>
    <td width="50%" align="center">
      <strong>ML Regression: Actual vs. Predicted G3</strong><br/>
      <img src="reports/figures/08_regression_actual_vs_predicted.png" alt="UCI Random Forest Regression Actual vs Predicted G3"/>
    </td>
    <td width="50%" align="center">
      <strong>ML Classification Confusion Matrix</strong><br/>
      <img src="reports/figures/09_classification_confusion_matrix.png" alt="At-Risk Classification Confusion Matrix"/>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <strong>CRNN Training &amp; Validation Loss Curves</strong><br/>
      <img src="reports/dl_figures/04_crnn_loss_curves.png" alt="PyTorch CRNN Training and Validation CTC Loss Curves"/>
    </td>
    <td width="50%" align="center">
      <strong>IAM Word Accuracy by Word Length</strong><br/>
      <img src="reports/dl_figures/test_accuracy_by_word_length.png" alt="Handwriting CRNN Exact Word Accuracy by Word Length"/>
    </td>
  </tr>
</table>

<div align="center">

![Divider](docs/readme_assets/section-divider.svg)

</div>

## Quick Start & Setup Guide

### 1. Clone the Repository

```bash
git clone https://github.com/Riyan-Abdullah/SmartLearn-AI.git
cd SmartLearn-AI
```

### 2. Create and Activate Virtual Environment

**Windows (PowerShell):**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Python & Frontend Dependencies

```powershell
pip install -r requirements-dev.txt
```

*(For minimal production runtime dependencies only, use `pip install -r requirements.txt`.)*

If you modify Tailwind templates or `static/css/input.css`, rebuild the production stylesheet:

```powershell
npm install
npm run build:css
```

### 4. Configure Environment Variables

Copy `.env.example` to `.env` (already excluded by `.gitignore`; **never commit `.env`**):

```env
DJANGO_SECRET_KEY=replace-this-with-a-secure-random-secret-key
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
AI_PROVIDER=gemini
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-2.5-flash
```

### 5. Apply Migrations, Create Admin & Run Tests

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py test accounts core academics handwriting genai_assistant study_agent -v 1
```

### 6. Start Development Server

```powershell
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser.

> **Verification Snapshot:** All **67 / 67** automated Django tests across all 6 apps pass (`0` failures), `manage.py check` reports `0` issues, `makemigrations --check --dry-run` confirms zero pending migrations, and Playwright verified responsive Desktop & Mobile rendering with zero console errors.

<div align="center">

![Divider](docs/readme_assets/section-divider.svg)

</div>

## Project Structure

```text
SmartLearn_AI/
├── smartlearn_ai/          # Django 6.1 settings, root URLs, WSGI/ASGI
├── core/                   # Landing page view and app config
├── accounts/               # CustomUser (Student/Teacher), Admin Dashboard, Auth, Profile & RBAC
├── academics/              # AcademicRecord CRUD, Teacher Delete, ML inference service
├── handwriting/            # HandwritingSubmission upload, validation & CRNN service wrapper
├── genai_assistant/        # Notes, MCQs, Explainer, Summarizer, Chatbot & nh3 sanitization
├── study_agent/            # 6-Tool Gemini agent runner, StudyPlan/StudyTask models & trace views
├── deep_learning/          # Modular PyTorch CRNN model, dataset loader, decoder & inference scripts
├── ml_models/              # Saved Random Forest .joblib pipelines & model_metadata.json
├── dl_models/              # CRNN model config, vocabulary.json, preprocessing & evaluation metadata
├── notebooks/              # EDA, Classical ML, DL Exploration & GPU Colab CRNN training notebooks
├── docs/                   # Phase documentation, dataset attributions & docs/readme_assets/
├── reports/                # Generated EDA/ML figures & DL evaluation plots
├── static/                 # Tailwind CSS v4 (input.css/output.css), Three.js, Chart.js, 3D & UI JS
├── templates/              # Midnight Purple dark templates (base, dashboard_base, 6 app UIs)
├── requirements.txt        # Minimal production runtime requirements
├── requirements-dev.txt    # Complete local development & Jupyter/research dependencies
├── .env.example            # Safe environment template
└── manage.py               # Django management CLI
```

<div align="center">

![Divider](docs/readme_assets/section-divider.svg)

</div>

## Documentation & Notebooks

- **Docs**: [Dataset Source](docs/DATASET_SOURCE.md) · [EDA Documentation](docs/EDA_DOCUMENTATION.md) · [ML Documentation](docs/ML_DOCUMENTATION.md) · [Handwriting Dataset & License](docs/HANDWRITING_DATASET.md) · [CRNN Model Architecture](docs/HANDWRITING_MODEL_ARCHITECTURE.md) · [GPU Training Summary](docs/HANDWRITING_GPU_TRAINING.md) · [Handwriting Integration](docs/HANDWRITING_INTEGRATION.md)
- **Notebooks**: [EDA Notebook](notebooks/SmartLearn_AI_EDA.ipynb) · [ML Comparison Notebook](notebooks/SmartLearn_AI_ML.ipynb) · [DL Data Exploration](notebooks/SmartLearn_AI_DL_Data_Exploration.ipynb) · [DL Training (Local)](notebooks/SmartLearn_AI_DL_Training.ipynb) · [CRNN GPU Colab Training](notebooks/SmartLearn_AI_CRNN_GPU_Colab.ipynb)

<div align="center">

![Divider](docs/readme_assets/section-divider.svg)

</div>

## Dataset Sources & Limitations

- **UCI Student Performance (`data/raw/`)**: Public dataset (`395` Math / `649` Portuguese records) by Paulo Cortez & Alice Silva. Because the UCI Math sample is small and region-specific, dashboard ML predictions are clearly marked as **ML Estimates**, not guaranteed final grades.
- **IAM Handwriting Database 3.0**: Word-level handwritten images distributed under **CC BY-NC 4.0** (Marti & Bunke, 2002). Raw/processed IAM image archives and the `38.41 MB` `.pth` weights checkpoint are intentionally excluded via `.gitignore` for license and repository size hygiene; download IAM words separately under IAM terms to retrain or run local OCR checkpoints.
- **Handwriting OCR Scope**: Recognizes single handwritten English word images (`≤ 5 MB`); OCR transcribes visible ink only and never grades academic correctness.
- **Gemini API Dependency**: Live GenAI tools and the 6-tool autonomous Study Planner require internet connectivity and a valid `GEMINI_API_KEY` in `.env` and gracefully surface clear error messages on rate limits or timeouts.

<div align="center">

![SmartLearn AI Footer](docs/readme_assets/footer-banner.svg)

</div>

---

## Credits

Developed by **Riyan Abdullah** — AI & Data Science Final Examination Project  
GitHub: [@Riyan-Abdullah](https://github.com/Riyan-Abdullah) · Repository: [SmartLearn-AI](https://github.com/Riyan-Abdullah/SmartLearn-AI)
