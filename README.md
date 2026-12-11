::: {align="center"}
# 🛡️ ScamShield AI

### Detect the scam. Understand the threat. Stay protected.

**An explainable, local-first AI assistant for reviewing suspicious
messages, URLs, and screenshots.**

[Live Demo](https://scam-shield-ai-theta-five.vercel.app) · [Source
Code](https://github.com/Ashish4chauhan/ScamShield-AI) · [Demo
Video](https://www.youtube.com/watch?v=yZGJRcJ1Tsk)
:::Table of Contents
- Overview
- Why ScamShield AI?
- Core Features
- How It Works
- Technology Stack
- Architecture
- Privacy and Security
- Risk Interpretation
- Getting Started
- Docker Setup
- Testing and Model Training
- API Reference
- Project Structure
- Known Limitations
- Datasets and Attribution
- License
Overview
ScamShield AI is a cybersecurity web application that helps people
examine potentially suspicious digital content before acting on it. A
user can submit a text message, a URL, or a screenshot and receive a
risk assessment with indicators intended to explain why the content may
deserve attention.

The project combines lightweight machine-learning models with rule-based
indicators in a responsive dashboard. It is designed as a risk-triage
aid, not as a guarantee that content is safe or malicious.
Important: URLs are analyzed as text only. ScamShield AI does not
visit, resolve, or fetch submitted URLs.

Why ScamShield AI?
Scam messages and deceptive links can pressure people into sharing
personal information, clicking unfamiliar links, or paying unexpected
fees. ScamShield AI brings three common types of suspicious content into
one simple workflow:
- Review the wording of a message.
- Inspect the structure of a URL without opening it.
- Extract text from a screenshot and analyze that text.
The aim is to make warning signs easier to understand and encourage
safer decisions.
Core Features
  Feature                 What it does            Main technology
  Message Scanner     Analyzes message text   TF-IDF, calibrated
and surfaces suspicious Linear SVM
indicators.             

  URL Scanner         Examines URL-string     Lexical features,
characteristics without Random Forest, Logistic
visiting the address.   Regression

  Screenshot Scanner  Extracts text from an   OpenCV, Tesseract OCR
uploaded image and
sends it through
message analysis.       

  Security Dashboard  Provides an overview of Next.js, React
scan activity and
findings.               

  Scan History        Shows a user's previous FastAPI, SQLAlchemy
scan records and
supports filtering.     

  Analytics           Summarizes a user's     FastAPI
scan activity and
trends.                 
Account and           Supports registration,  HTTP-only session
Settings              login, account          cookies
settings, and retention
preferences.
1. Message scanning
The message scanner uses text features generated with TF-IDF and a
calibrated Linear Support Vector Machine (SVM). It is trained using the
UCI SMS Spam Collection v.1 dataset.
2. URL scanning
The URL scanner derives lexical features from the submitted URL string.
Random Forest and Logistic Regression models were compared using the UCI
PhiUSIIL URL dataset. Dataset domains are kept disjoint across training,
validation, and test splits.

The URL is never opened or fetched by the scanner. This is static
analysis of the supplied string, not a live reputation lookup.
3. Screenshot scanning
The screenshot workflow uses OpenCV and Tesseract OCR to extract visible
text. The extracted text is passed to the existing message-analysis
service. Screenshots are held in memory only while they are being
processed.
How It Works
          User submits content
                   |
       +-----------+-----------+
       |           |           |
     Message       URL      Screenshot
       |           |           |
   Text model   URL feature   OpenCV +
   + indicators extraction   Tesseract OCR
       |           |           |
       |       URL models      |
       |           |           |
       +-----------+-----------+
                   |
          Risk assessment
                   |
       Findings and indicators
                   |
          Dashboard result
The service combines available model and indicator signals. If a signal
is unavailable, it is omitted and the remaining weights are
renormalized. No threat-intelligence provider is currently configured.
Technology Stack
  Layer                               Technologies
  Frontend                            Next.js 16, React, TypeScript,
Tailwind CSS

  Backend                             Python, FastAPI

  Database                            SQLite (local default), PostgreSQL
17 (Compose configuration)

  ORM and migrations                  SQLAlchemy, Alembic

  Message ML                          Scikit-learn, TF-IDF, calibrated
Linear SVM

  URL ML                              Scikit-learn, Random Forest,
Logistic Regression

  Image processing                    OpenCV, Tesseract OCR, Pillow

  Authentication and security         Argon2 password hashing, signed
HTTP-only session cookies, origin
checks, rate limiting
Deployment configuration            Vercel, Render, Docker Compose
Architecture
┌─────────────────────────────────────────────┐
│             Next.js Web Application         │
│  Welcome · Scanners · Dashboard · History   │
│             Analytics · Settings            │
└──────────────────────┬──────────────────────┘
                       │ HTTP / JSON
                       ▼
┌─────────────────────────────────────────────┐
│                 FastAPI v1                  │
│  Authentication · Scan APIs · Analytics     │
│  Validation · Risk assessment · Rate limits │
└───────────────┬─────────────────┬───────────┘
                │                 │
                ▼                 ▼
       ┌────────────────┐  ┌──────────────────┐
       │ ML / OCR Layer │  │ SQLAlchemy ORM   │
       │ Message + URL  │  │ SQLite / Postgres│
       │ Models + OCR   │  │ Users / Scans    │
       └────────────────┘  └──────────────────┘
Privacy and Security
Privacy is part of the application's design:
- Raw message text, submitted URLs, and extracted screenshot text are
  not stored in the scan database.
- The database stores a SHA-256 digest, findings, confidence, model
  version, and timestamps.
- Screenshots are processed in memory and are not saved as uploaded
  files by the scan workflow.
- Passwords are hashed using Argon2.
- Authentication uses signed HTTP-only session cookies.
- Write requests use origin checks.
- Rate limits and per-user scan isolation are implemented.
- Account deletion removes the account's associated scans and
  feedback.
These controls describe the implemented application behavior; they are
not a claim of a formal security certification or independent security
audit.
Risk Interpretation
The initial configured scoring weights are:

0.45M + 0.35I + 0.20T

Where:
- M represents the available model signal.
- I represents explicit indicators.
- T represents a threat-intelligence signal, when available.
Unavailable signals are omitted and the remaining weights are
renormalized. Since no threat-intelligence provider is configured, that
component is currently absent; it is not treated as evidence that a
URL or message is safe.
  Score Risk label

  0--24 Low
 25--49 Medium
 50--74 High
75--100 Critical
A risk score is triage guidance, not a calibrated probability. A Low
result does not prove that content is safe, and a High result is not a
definitive finding that a scam has occurred.
Getting Started
Prerequisites
- Windows 10/11 or another supported development environment.
- Node.js and npm.
- Python 3.11 or newer (Python 3.13 is used in the documented Windows
  setup).
- Tesseract OCR for screenshot scanning on a native Windows setup.
- Git.
The repository includes model artifacts, so model training is optional
for a first local run.
1. Clone the repository
git clone https://github.com/Ashish4chauhan/ScamShield-AI.git
cd ScamShield-AI
2. Create the Python environment
The following PowerShell example places the virtual environment on D:.
Change the location if that drive is unavailable or does not have enough
free space.
$python313 = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\python.exe'
$venv = 'D:\scamshield-venv313'

if (-not (Test-Path "$venv\Scripts\python.exe")) {
    & $python313 -m venv $venv
}

& "$venv\Scripts\python.exe" -m pip install -r backend\requirements.txt
If Python 3.13 is installed in a different location, update $python313
to point to that interpreter.
3. Configure and start the backend
if (-not (Test-Path backend\.env)) {
    Copy-Item backend\.env.example backend\.env
}

Set-Location backend
& 'D:\scamshield-venv313\Scripts\alembic.exe' upgrade head
& 'D:\scamshield-venv313\Scripts\uvicorn.exe' --env-file .env app.main:app --reload
The local backend defaults to SQLite. The API should be available at
http://localhost:8000; interactive API documentation is at
http://localhost:8000/docs.
4. Start the frontend
Open a second terminal from the repository root:
cd frontend
npm ci
npm run dev
Open:
- Product page: http://localhost:3000/welcome
- Application workspace: http://localhost:3000
Create an account to use the authenticated scanning features.
5. Configure screenshot OCR on Windows
Install Tesseract OCR:
winget install --id UB-Mannheim.TesseractOCR --exact
Close and reopen the terminal, then verify:
tesseract --version
The backend auto-detects the standard
C:\Program Files\Tesseract-OCR\tesseract.exe location. If Tesseract is
installed elsewhere, set TESSERACT_CMD in backend/.env.
Database configuration
The default local database URL is:
sqlite:///./scamshield.db
To use PostgreSQL, set DATABASE_URL in the backend environment to a
valid SQLAlchemy PostgreSQL URL, for example:
postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE
Do not commit real passwords, session secrets, or production environment
files to Git.
Docker Setup
The repository includes a Docker Compose configuration. Copy the
environment template, configure unique values for POSTGRES_PASSWORD
and SESSION_SECRET_KEY, then run from the repository root:
docker compose -f infra/docker-compose.yml up --build
The Compose configuration exposes the frontend at
http://localhost:3000 and the API at http://localhost:8000;
PostgreSQL is available to services on the internal Compose network.

Environment note: Docker was not installed in the inspected
development environment, so the Compose stack has not been executed or
verified on that machine.
Testing and Model Training
Run backend and ML tests
From the repository root:
& 'D:\scamshield-venv313\Scripts\python.exe' -m pytest backend\tests ml\tests -q
Run frontend checks
cd frontend
npm run lint
$env:NEXT_PUBLIC_API_BASE_URL = 'http://localhost:8000'
npm run build
Retrain the models (optional)
Run from the repository root:
& 'D:\scamshield-venv313\Scripts\python.exe' ml\scripts\train_message_model.py
& 'D:\scamshield-venv313\Scripts\python.exe' ml\scripts\train_url_model.py
The scripts write model artifacts and metrics JSON files under
ml/artifacts/.

Offline evaluation reports:
- ml/artifacts/message-model-metrics.json
- ml/artifacts/url-model-metrics.json
These reports describe evaluation on the datasets used for development.
They are not live threat-detection guarantees. The message dataset
contains binary English SMS ham/spam labels; it is not a verified scam,
phishing, or job-offer taxonomy. URL metrics are based on lexical
features and an offline dataset; they do not provide current domain
reputation or prove generalization to new campaigns.
API Reference
Base path: /api/v1

Interactive documentation: http://localhost:8000/docs
  Method                  Endpoint                      Description
  GET                   /health                     API and database health

  POST                  /auth/register              Register an account

  POST                  /auth/login                 Sign in

  POST                  /auth/logout                Sign out

  GET, PUT, DELETE  /auth/me                    Read, update, or delete
the current account

  PUT                   /auth/password              Change password

  POST                  /scans/message              Analyze message text

  POST                  /scans/url                  Analyze a URL string

  POST                  /scans/screenshot           Extract and analyze
screenshot text

  GET                   /scans                      List the current user's
scan history

  GET, DELETE         /scans/{scan_id}            Read or delete an
individual scan

  POST                  /scans/{scan_id}/feedback   Submit feedback for a
scan

  GET                   /analytics/overview         Retrieve account-level
scan totals
GET                   /analytics/trends?days=30   Retrieve daily activity
and high-risk counts
Browser clients must send credentials for the HTTP-only session cookie.
Write requests require an allowed Origin header.
Project Structure
ScamShield-AI/
├── backend/                 # FastAPI application, API routes and database
├── frontend/                # Next.js application and user interface
├── ml/
│   ├── artifacts/            # Trained models and offline evaluation reports
│   ├── datasets/             # Dataset documentation / prepared data
│   ├── scripts/              # Model training scripts
│   └── tests/                # ML tests
├── infra/                    # Docker Compose and infrastructure config
├── docs/                     # Implementation notes and status
└── README.md
Folder contents may evolve as the project is developed. See
docs/IMPLEMENTATION_STATUS.md for the implementation record, exact
build commands, test counts, and environment findings.
Known Limitations
- No threat-intelligence API or live domain-reputation provider is
  configured.
- The URL scanner performs static lexical analysis only; it does not
  visit or resolve submitted URLs.
- The message model is trained on a binary English SMS ham/spam
  dataset, not a broad, verified scam taxonomy.
- Offline model metrics do not guarantee performance on new or
  real-world campaigns.
- Risk scores are triage guidance, not calibrated probabilities.
- PostgreSQL and Docker Compose were not exercised in the inspected
  development environment; the local test and health path uses SQLite.
- Full production deployment, Playwright browser coverage, email
  verification, and account recovery are not configured.
Datasets and Attribution
1. SMS Spam Collection --- Almeida, T. & Gómez Hidalgo, J. (2011),
   UCI Machine Learning Repository.
   https://archive.ics.uci.edu/dataset/228/sms+spam+collection\
   The corpus readme describes its sources, labels, attribution
   request, and use terms. It is preserved in
   ml/datasets/uci_sms_spam/readme.
2. PhiUSIIL Phishing URL Dataset --- Prasad, A. & Chandra, S.
   (2024), UCI Machine Learning Repository, licensed under CC BY 4.0.
   https://archive.ics.uci.edu/dataset/967/phiusil+phishing+url+dataset
   
License
The project code is licensed under the MIT License. Dataset terms
and attribution requirements remain with their respective providers.
