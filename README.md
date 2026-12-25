# SmartLearn AI

SmartLearn AI is a scalable, university-level AI & Data Science education platform built with **Python**, **Django**, **Tailwind CSS v4**, **Vanilla JavaScript**, and **SQLite**.

> **Current Stage:** Phase 1 — Complete Project Initialization & Development Environment Setup.  
> Authentication (Phase 2) and AI/ML features (upcoming phases) are **not** implemented yet.

---

## Planned Features Roadmap

- **AI-Powered Learning** — Adaptive learning pathways and guided explanations
- **Academic Analytics** — Coursework, attendance, and subject-level trend dashboards
- **Performance Prediction** — Early-warning academic risk modeling
- **Smart Study Planning** — Personalized weekly revision schedules
- **AI Quiz Generation** — Topic-aligned practice assessments
- **Personalized Recommendations** — Targeted study suggestions based on weak areas

---

## Technology Stack

| Layer | Technology |
|-------|------------|
| Backend | Python 3.12 + Django 6.1 |
| Configuration | `python-dotenv` (`.env` environment variables) |
| Frontend | HTML5 + Tailwind CSS v4 (`@tailwindcss/cli`) + Vanilla JavaScript |
| Database | SQLite (default Django database) |
| Design Tooling | UI UX Pro Max Skill (`.agents/skills/ui-ux-pro-max/`) + 21st MCP config |
| Version Control | Git |

---

## Project Folder Structure

```text
SmartLearn_AI/
├── venv/                           # Local Python virtual environment (gitignored)
├── node_modules/                   # Local Node packages for Tailwind CSS (gitignored)
├── manage.py                       # Django CLI entry point
├── requirements.txt                # Pinned Python dependencies
├── package.json                    # npm scripts for Tailwind CSS build & watch
├── package-lock.json               # Locked npm dependency versions
├── .gitignore                      # Excludes venv, .env, db.sqlite3, node_modules
├── .env.example                    # Template for environment variables
├── README.md                       # Project setup & usage guide
│
├── smartlearn_ai/                  # Main Django project configuration
│   ├── __init__.py
│   ├── settings.py                 # Env vars, SQLite, templates, static & media paths
│   ├── urls.py                     # Root URL routing
│   ├── asgi.py
│   └── wsgi.py
│
├── core/                           # Primary Django application
│   ├── migrations/
│   ├── templates/
│   │   └── core/
│   │       └── auth_placeholder.html
│   ├── static/
│   ├── views.py                    # Home & Phase 2 auth placeholder views
│   ├── urls.py                     # App URL routes (/, /login/, /register/)
│   ├── models.py
│   ├── admin.py
│   └── apps.py
│
├── templates/                      # Shared project-level templates
│   ├── base.html
│   ├── home.html
│   └── components/
│       ├── navbar.html
│       └── footer.html
│
├── static/                         # Project-level static assets
│   ├── css/
│   │   ├── input.css               # Tailwind CSS v4 input & design tokens
│   │   └── output.css              # Compiled stylesheet (generated)
│   ├── js/
│   │   └── main.js                 # Accessible mobile menu & subtle reveal scripts
│   └── images/
│
├── media/                          # Uploaded media folder (gitignored)
│
└── .agents/                        # Antigravity workspace customizations
    ├── mcp_config.json             # 21st MCP configuration reference
    └── skills/
        └── ui-ux-pro-max/          # Installed UI UX Pro Max design skill
```

---

## Prerequisites

- **Python 3.10+** (verified with Python 3.12.10)
- **pip** (bundled with Python)
- **Node.js & npm** (for local Tailwind CSS v4 compilation)
- **Git**

---

## Setup Instructions (Windows)

### 1. Create and Activate the Virtual Environment

Create `venv` inside the project root:

```powershell
python -m venv venv
```

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

> If PowerShell blocks script activation due to execution policy, run:
>
> ```powershell
> Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
> .\venv\Scripts\Activate.ps1
> ```
>
> *(This only affects the current terminal session and does not change system-wide security settings.)*

**Windows CMD:**

```cmd
venv\Scripts\activate.bat
```

Verify you are using the virtual environment:

```powershell
python -c "import sys; print(sys.executable)"
pip --version
```

### 2. Install Python Dependencies

With `venv` activated:

```powershell
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy `.env.example` to `.env` and set a strong `DJANGO_SECRET_KEY`:

```powershell
Copy-Item .env.example .env
```

Never commit `.env` to Git.

### 4. UI UX Pro Max Skill

This workspace already includes the official **UI UX Pro Max** skill in `.agents/skills/ui-ux-pro-max/`.  
To install or update it in a fresh workspace:

```powershell
npx skills add https://github.com/nextlevelbuilder/ui-ux-pro-max-skill --skill ui-ux-pro-max -a antigravity
```

### 5. Connect Official 21st MCP

A workspace reference configuration is provided at `.agents/mcp_config.json`:

```json
{
  "mcpServers": {
    "21st": {
      "url": "https://21st.dev/api/mcp"
    }
  }
}
```

> **Important Antigravity Note:** Antigravity loads MCP servers from your **global** configuration (`~/.gemini/config/mcp_config.json`) or from plugins — not automatically from a workspace `.agents/mcp_config.json`.
>
> To activate and authenticate 21st MCP in Antigravity:
> 1. Open **Plugins** in the left sidebar → **Installed** → **MCP Servers** (or run `/mcp` in Antigravity CLI).
> 2. Add the remote HTTPS server `https://21st.dev/api/mcp` under the name `21st` (or merge the JSON block above into `~/.gemini/config/mcp_config.json`).
> 3. Click **Authenticate** next to `21st` to complete the official OAuth browser flow (or configure an API key obtained from [https://21st.dev/mcp](https://21st.dev/mcp) without committing secrets).

### 6. Tailwind CSS Setup & Build

Install Node.js development dependencies:

```powershell
npm install
```

Build the minified stylesheet once:

```powershell
npm run build:css
```

Watch templates and rebuild automatically during development:

```powershell
npm run watch:css
```

### 7. Database Migrations & System Check

With `venv` activated:

```powershell
python manage.py check
python manage.py migrate
```

---

## Running the Project Locally

Use **two terminals** inside the project root:

**Terminal 1 — Django Development Server:**

```powershell
.\venv\Scripts\Activate.ps1
python manage.py runserver
```

Visit [http://127.0.0.1:8000/](http://127.0.0.1:8000/) in your browser.

- Home: `http://127.0.0.1:8000/`
- Login Placeholder: `http://127.0.0.1:8000/login/`
- Register Placeholder: `http://127.0.0.1:8000/register/`

**Terminal 2 — Tailwind CSS Watcher:**

```powershell
npm run watch:css
```

---

## Phase Roadmap

- **Phase 1 (Complete):** Environment setup, virtual environment, Django + SQLite foundation, Tailwind CSS v4 local build, UI UX Pro Max skill, 21st MCP config, responsive landing page.
- **Phase 2 (Next):** User authentication (Student & Teacher registration, login, logout, role-based dashboards).
- **Phase 3+:** Course management, academic analytics, performance prediction, study planning, and AI-powered features.
