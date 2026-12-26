# 🎓 SmartLearn AI
### An Intelligent AI-Powered Learning & Academic Assistance Platform

**SmartLearn AI** is an integrated educational platform that combines Data Science, Machine Learning, Deep Learning, Generative AI, and Agentic AI to create a smarter and more personalized learning experience.

The platform helps students understand their academic performance, identify weak areas, recognize handwritten text, generate educational content, and create personalized study plans with AI assistance.

---

## 🚀 Project Overview

SmartLearn AI brings six major components together in one Django-based application:

| Component | Description |
|---|---|
| 📊 Exploratory Data Analysis | Analyze student performance datasets and discover meaningful patterns. |
| 🤖 Machine Learning | Predict academic performance and identify students at risk. |
| 🧠 Deep Learning | Recognize handwritten words using a CRNN-based model. |
| ✨ Generative AI | Generate notes, MCQs, explanations, summaries, and educational responses. |
| 🌐 Django Web Application | Provide authentication, role-based dashboards, and integrated features. |
| 🧑‍💻 Agentic AI | Use AI-powered tools to analyze performance and generate personalized study plans. |

## ✨ Key Features

### 📊 Academic Analytics
- Explore student performance datasets.
- Visualize academic trends and patterns.
- Identify factors associated with student performance.

### 🤖 Machine Learning
- Academic grade prediction using Random Forest.
- At-risk student classification.
- Data-driven academic insights.

### 🧠 Handwriting Recognition
- CRNN-based handwriting word recognition.
- Image upload and prediction.
- Recognition history and result management.

**Model Evaluation Results (Held-Out Test Set)**

| Metric | Result |
|---|---:|
| Character Error Rate (CER) | 10.50% |
| Word Error Rate (WER) | 26.76% |
| Exact Word Accuracy | 73.27% |

*Model evaluation results are based on the project's IAM handwriting dataset test set.*

### ✨ Generative AI
Powered by Google's Gemini API.

- AI educational chatbot.
- Automatic note generation.
- MCQ generation.
- Topic explanations.
- Content summarization.
- Chat history management.

### 🧑‍💻 Agentic AI
An AI-powered study assistant capable of using dedicated educational tools.

- Academic performance analysis.
- Machine Learning risk analysis.
- Weak-topic identification.
- Personalized study-plan creation.
- Learning resource recommendations.
- Study progress tracking.

The agent uses a bounded tool-calling workflow with controlled permissions.

### 🔐 Authentication & User Management
- Custom user authentication.
- Student and teacher roles.
- Role-based access control.
- Protected dashboards.
- User approval workflow.

---

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Backend | Python, Django |
| Frontend | HTML5, Tailwind CSS v4, Vanilla JavaScript, Three.js WebGL, Chart.js |
| Database | SQLite (development) |
| Machine Learning | Scikit-learn, Pandas, NumPy |
| Deep Learning | PyTorch, CRNN |
| Generative AI | Google Gemini API |
| Data Visualization | Matplotlib, Seaborn |
| Model Storage | Joblib, PyTorch Checkpoints |
| Testing | Django Test Framework |
| Version Control | Git, GitHub |

---

## 🏗️ Project Architecture

```text
SmartLearn_AI/
│
├── accounts/             # Authentication and user roles
├── academics/            # Academic records and ML integration
├── handwriting/          # Deep learning handwriting recognition
├── genai_assistant/      # Generative AI features
├── study_agent/           # Agentic AI and study planning
├── core/                  # Main application functionality
│
├── ml_models/             # Trained ML models and metadata
├── dl_models/             # CRNN model and configuration
├── templates/             # Django HTML templates
├── static/                # Static assets
├── notebooks/             # EDA and ML experimentation
│
├── manage.py
├── requirements.txt
└── README.md
```

*The directory structure above is a high-level overview; individual supporting files and directories may vary.*

---

## ⚙️ Installation & Setup

### 1. Clone the Repository

```bash
git clone https://github.com/Riyan-Abdullah/SmartLearn-AI.git
```

### 2. Navigate to the Project

```bash
cd SmartLearn-AI
```

### 3. Create a Virtual Environment

**Windows:**

```powershell
python -m venv venv
venv\Scripts\activate
```

**Linux / macOS:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Python & Frontend Dependencies

```bash
pip install -r requirements-dev.txt
```

*(For minimal runtime/deployment dependencies only, use `pip install -r requirements.txt`.)*

If modifying styles, rebuild Tailwind CSS:

```bash
npm install
npm run build:css
```

### 5. Configure Environment Variables

Copy `.env.example` to `.env` in the project root and set your own keys:

```env
DJANGO_SECRET_KEY=your-django-secret-key
DJANGO_DEBUG=True
GEMINI_API_KEY=your-gemini-api-key
```

Use the actual variable names expected by your Django settings and Gemini configuration.

**Important:** Never commit your `.env` file or expose API keys publicly.

### 6. Apply Database Migrations

```bash
python manage.py migrate
```

### 7. Create an Admin Account

```bash
python manage.py createsuperuser
```

### 8. Run the Development Server

```bash
python manage.py runserver
```

Open the application:

```text
http://127.0.0.1:8000/
```

---

## 🧪 Testing & Verification

The integrated project has undergone cross-component regression testing.

| Verification | Result |
|---|---:|
| Total Automated Tests | 67 Passed |
| Test Failures | 0 |
| Django System Checks | 0 Issues |
| Database Migrations | Verified |
| ML Model Loading | Verified |
| CRNN Model Loading | Verified |
| Gemini Integration | Smoke Tested |
| Agentic AI Tool Execution | Verified |

---

## 📚 Datasets & Research

The project uses educational datasets for experimentation and model development.

- **UCI Student Performance Dataset** — Used for exploratory data analysis and academic performance prediction.
- **IAM Handwriting Database** — Used for handwriting recognition model training and evaluation.

The IAM handwriting dataset is distributed under CC BY-NC 4.0. Refer to its original dataset terms and cite its creators when using it.

---

## 🔒 Security & Configuration

- Keep API keys and credentials in environment variables.
- Use Django authentication and role-based permissions.
- Keep production `DEBUG=False`.
- Configure allowed hosts and trusted origins before deployment.
- Do not upload private user data or database files to GitHub.

---

## 🛣️ Project Status

**Core development: Completed**

The six integrated components have been implemented and tested. Deployment configuration and final portfolio presentation are separate tasks.

---

## 👨‍💻 Developer

**Riyan Abdullah**

AI & Data Science Student | Full Stack Developer | AI/ML Enthusiast

- GitHub: [Riyan-Abdullah](https://github.com/Riyan-Abdullah)
- Project Repository: [SmartLearn AI](https://github.com/Riyan-Abdullah/SmartLearn-AI)

---

## ⭐ Support

If you find this project interesting, consider giving it a ⭐ on GitHub!

*Built with Python, Django, Machine Learning, Deep Learning, and Generative AI.*
