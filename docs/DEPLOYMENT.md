# Deployment notes

## Supported production setup

Use the Docker Compose stack as a starting point, or deploy the backend, frontend, and PostgreSQL as separate services. The backend image runs the Alembic migration before Uvicorn, includes Tesseract OCR, and loads the checked-in trained model artifacts. The frontend API address is supplied at build time through `NEXT_PUBLIC_API_BASE_URL`.

For a public deployment, place a TLS reverse proxy or managed ingress in front of the web app and API. Set the frontend and API public URLs to HTTPS, and restrict API CORS to the exact frontend origin. Do not expose PostgreSQL to the public internet. Keep the Compose `postgres_data` volume persistent and configure encrypted backups and restore checks outside the application.

## Required production values

Set these values through the hosting platform's secret and environment configuration. Do not commit a populated `.env` file.

| Variable | Production value |
|---|---|
| `APP_ENV` | `production` |
| `SESSION_SECRET_KEY` | Unique cryptographically random value, at least 32 characters |
| `POSTGRES_PASSWORD` | Unique random hex password for the Compose database |
| `ALLOWED_ORIGINS` | Exact HTTPS frontend origin(s), comma-separated |
| `NEXT_PUBLIC_API_BASE_URL` | Public HTTPS API URL, baked into the frontend image |
| `DATABASE_URL` | `postgresql+psycopg://...` for a standalone backend deployment; Compose constructs this from `POSTGRES_PASSWORD` |

The backend refuses production startup with a placeholder/short session secret, a non-PostgreSQL database URL, or non-HTTPS/empty allowed origins. The session cookie is `Secure`, `HttpOnly`, and `SameSite=None` in production. The frontend must be served over HTTPS for the browser to send that cookie.

Generate safe URL-friendly secrets in PowerShell:

```powershell
$bytes = [byte[]]::new(48)
[System.Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
$env:SESSION_SECRET_KEY = [Convert]::ToHexString($bytes)

$dbBytes = [byte[]]::new(24)
[System.Security.Cryptography.RandomNumberGenerator]::Fill($dbBytes)
$env:POSTGRES_PASSWORD = [Convert]::ToHexString($dbBytes)
```

Save them in your hosting provider's secret store. For local Compose only, copy `.env.example` to `.env` and replace both placeholder values.

## Migration and release sequence

1. Build the backend and frontend images from the same source revision.
2. Provide production secrets and exact HTTPS origins. Build the frontend with its final `NEXT_PUBLIC_API_BASE_URL` because it is embedded in the static bundle.
3. Back up PostgreSQL and confirm the backup can be restored before deploying schema changes.
4. Start PostgreSQL and wait for its health check. Run `alembic upgrade head` once from the backend image before serving traffic (the provided image entrypoint does this at startup).
5. Start the API and frontend behind the TLS ingress. Confirm `/api/v1/health`, account creation, sign-in, a message scan, a static URL scan, and an OCR screenshot scan.
6. Monitor service logs, database availability, disk/backup alerts, and dependency advisories. Keep model artifacts and their metrics tied to the released source revision.

Never run `docker compose down -v` against an environment with data: it removes the named database volume.

## Current limitations

- This repository's Compose stack is a demo/deployment starting point, not a fully managed high-availability design. PostgreSQL backups, TLS ingress, monitoring, and secret storage must be provided by the operator.
- Email verification, account recovery, external threat-intelligence lookup, and a production incident response process are not implemented.
- Offline classifier scores are triage indicators and can be wrong. URL checks never fetch a destination or consult current reputation.
- Native PostgreSQL and Docker execution were unavailable in the development environment; the SQLite migration and local app were verified instead.
