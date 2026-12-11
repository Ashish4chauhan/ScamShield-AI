# ScamShield AI

**Detect the scam. Understand the threat. Stay protected.**

ScamShield AI is a local-first cybersecurity app for reviewing suspicious messages, links, and screenshots. It combines explainable indicators with lightweight local ML models. Submitted URLs are analyzed as strings and are never visited, resolved, or fetched.

## Current implementation

- Dark, responsive Next.js dashboard with a `/welcome` product page, message, URL, and screenshot scanners, account pages, scan history, analytics, and account settings.
- FastAPI v1 API with Argon2 password hashes, signed HTTP-only session cookies, origin checks for writes, rate limits, and per-user scan isolation.
- SQLite for the default local run, PostgreSQL 17 in Compose, and Alembic migrations.
- TF-IDF plus calibrated Linear SVM message model trained from UCI SMS Spam Collection v.1.
- Random Forest and Logistic Regression URL models compared using the UCI PhiUSIIL URL dataset. Only lexical features derived from URL strings are used. Dataset domains stay disjoint across train, validation, and test splits.
- OpenCV/Tesseract screenshot OCR which feeds the existing message analysis service.
- Scan inputs are not stored. The database keeps their SHA-256 digest, findings, confidence, version, and timestamps. Screenshots are held in memory only while processing.

## Quick start (Windows PowerShell)

The repository includes model artifacts, so training is optional for first use. Use Python 3.13 (the security-fixed Pillow build requires Python 3.11 or newer). Pick a drive with several GB free for the virtual environment; this Windows setup uses `D:\scamshield-venv313` to keep packages off the crowded system drive.

```powershell
$python313 = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\python.exe'
$venv = 'D:\scamshield-venv313' # choose another spacious drive if needed
if (-not (Test-Path "$venv\Scripts\python.exe")) { & $python313 -m venv $venv }
& "$venv\Scripts\python.exe" -m pip install -r backend\requirements.txt
if (-not (Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
Set-Location backend
& "$venv\Scripts\alembic.exe" upgrade head
& "$venv\Scripts\uvicorn.exe" --env-file .env app.main:app --reload
```

In a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open `http://localhost:3000/welcome` for the product page, create an account, then scan in the workspace at `http://localhost:3000`. Configure `frontend/.env.local` from `.env.example` only if the API runs at a different address. Install Windows OCR with `winget install --id UB-Mannheim.TesseractOCR --exact`; verify with `tesseract --version`. The backend also auto-detects the standard `C:\Program Files\Tesseract-OCR\tesseract.exe` path, or you can set `TESSERACT_CMD` in the backend environment. The Docker backend image includes Tesseract.

The backend defaults to `sqlite:///./scamshield.db`. From the backend folder, use `alembic upgrade head` to create the schema. Set `DATABASE_URL` to `postgresql+psycopg://...` to use PostgreSQL. The application starts with SQLite for a fast local demo and does not modify another existing database unless you explicitly point it there and run migrations.

## Docker Compose

Copy `.env.example` to `.env`, set unique `POSTGRES_PASSWORD` and `SESSION_SECRET_KEY` values, then run:

```powershell
docker compose -f infra/docker-compose.yml up --build
```

The Compose stack exposes the frontend at `http://localhost:3000`, API at `http://localhost:8000`, and PostgreSQL only on the internal Compose network. Docker is not installed in the inspected development environment, so this stack has not been executed here.

## Tests and model training

```powershell
$venv = 'D:\scamshield-venv313'
& "$venv\Scripts\python.exe" -m pytest backend\tests ml\tests -q
cd frontend
npm run lint
$env:NEXT_PUBLIC_API_BASE_URL='http://localhost:8000'
npm run build
Set-Location ..
```

Train the message model with `& "$venv\Scripts\python.exe" ml\scripts\train_message_model.py` and the URL model with `& "$venv\Scripts\python.exe" ml\scripts\train_url_model.py` from the repository root. Both scripts write a joblib model and metrics JSON beneath `ml/artifacts/`.

Current offline evaluation reports are in `ml/artifacts/message-model-metrics.json` and `ml/artifacts/url-model-metrics.json`. These are dataset results, not live threat-detection guarantees. The message corpus is binary English SMS ham/spam; it is not a verified scam/phishing/job-offer taxonomy. The URL metrics use URL lexical features and an offline dataset; they do not establish current reputation or generalization to new campaigns.

## API

OpenAPI docs are served at `http://localhost:8000/docs`.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/health` | API and database health |
| POST | `/api/v1/auth/register` | Create an account |
| POST | `/api/v1/auth/login` | Sign in |
| POST | `/api/v1/auth/logout` | End the session |
| GET/PUT/DELETE | `/api/v1/auth/me` | Read/update/delete own account |
| PUT | `/api/v1/auth/password` | Change password |
| POST | `/api/v1/scans/message` | Analyze message |
| POST | `/api/v1/scans/url` | Statically analyze URL |
| POST | `/api/v1/scans/screenshot` | OCR and analyze an image |
| GET | `/api/v1/scans` | Paginated, filterable own scan history |
| GET/DELETE | `/api/v1/scans/{scan_id}` | Read/delete own scan |
| POST | `/api/v1/scans/{scan_id}/feedback` | Submit one verdict for own scan |
| GET | `/api/v1/analytics/overview` | Own aggregate counts |
| GET | `/api/v1/analytics/trends?days=30` | Own daily activity and high-risk counts |

Writes require an allowed `Origin` header. Browser clients must send credentials for the HTTP-only session cookie. Production deployments must set `APP_ENV=production`, a random `SESSION_SECRET_KEY`, and exact frontend origins in `ALLOWED_ORIGINS`.

## Database and retention

Tables include users, scans, and scan feedback. Scan rows are scoped by user ID. Account deletion removes associated scans and feedback. Retention can be set to 7, 30, 90, or 365 days; expired rows are purged on authenticated requests. Scans contain no raw message, URL, or extracted screenshot text. They do not yet include a separate artifact-storage table because files are never persisted.

## Risk model

The service combines a model score and explicit indicator score using the configured initial weights `0.45M + 0.35I + 0.20T`, omitting and renormalizing unavailable signals. The URL/message services currently have no threat-intelligence provider, so that component is absent rather than treated as safe. Risk is triage guidance, not a calibrated probability. Thresholds are Low 0–24, Medium 25–49, High 50–74, Critical 75–100.

## Limitations

- PostgreSQL and Docker could not be exercised on this machine; the local test and health path uses SQLite.
- Native Windows Tesseract 5.4 is installed and configured in this environment; other Windows setups can install it with the command above or set `TESSERACT_CMD`. Docker installs Tesseract for the backend image.
- No threat-intelligence API is configured.
- Full production deployment, Playwright browser coverage, email verification, and account recovery are not configured.
- The trained model scores should not be interpreted as universal or current scam prevalence.

See [docs/IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md) for exact build commands, test counts, and environment findings.

## Dataset attribution

- Almeida, T. & Gómez Hidalgo, J. (2011), [SMS Spam Collection, UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/228/sms+spam+collection). The corpus readme describes its sources, labels, attribution request, and use terms; that readme is preserved in `ml/datasets/uci_sms_spam/readme`.
- Prasad, A. & Chandra, S. (2024), [PhiUSIIL Phishing URL Dataset, UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/967/phiusil+phishing+url+dataset), CC BY 4.0.

## License

Project code: MIT. Dataset terms remain with their respective providers.
