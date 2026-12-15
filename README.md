# SainikSetu

SainikSetu is a career-transition hub designed around veterans’ service experience. The product flow is service history → civilian skill translation → career direction → skill development → employment.

## Phase 1: Foundation

The current milestone includes a responsive landing page, Django API, PostgreSQL, email/password accounts, veteran onboarding, a guided profile builder, private PDF/DOCX resume upload, local skill extraction, civilian skill descriptions, example career paths, a saved target role, and an explainable skill comparison. The comparison uses exact skill names and is advisory; it does not search live job vacancies or make hiring decisions. Resume OCR, external AI integration, learning plans, consultation and recruiter workflows remain for later phases.

## Requirements

- Docker Desktop with Compose, or Python 3.13 and Node.js 22 or later with npm.
- Copy `.env.example` to `.env` before starting Compose.

## Run with Docker

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Open <http://localhost:5173> for the web app and <http://localhost:8000/api/health/> for the API health check.

Registration is available for veterans (`/register`), recruiters (`/register/recruiter`) and consultants (`/register/consultant`). Sign-in is at `/login`, with role-specific choices; users are routed to their own dashboard. Recruiter and consultant workspaces currently provide private editable professional profiles, not job postings, candidate access, or consultation booking. Public registrations are not verified. After sign-in, incomplete veterans complete identity/profile setup; the backend then routes them to the dashboard, where the existing-resume and no-resume paths converge on one career profile. Resume files are limited to PDF/DOCX and 8 MB; scanned PDFs are stored for later OCR and extracted content never overwrites profile fields automatically.

Administrators cannot sign up publicly. Create an administrator locally with `python backend/manage.py createsuperuser`, then sign in at `/login/admin`. The administrator dashboard requires both the administrator role and Django staff access and shows aggregate account counts. Authorized staff can manage accounts through Django's `/admin/` on the backend server.

## Run locally

Backend, from the repository root:

```powershell
Copy-Item .env.local.example .env.local
# Edit .env.local with your PostgreSQL connection settings.
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
python backend/manage.py migrate
python backend/manage.py runserver
```

Frontend, from `frontend/`:

```powershell
npm ci
npm run dev
```

The frontend development server forwards `/api` requests to the local backend on port 8000. Keep both servers running; this also allows a browser on the same network to use the frontend's network address. In PowerShell, use `npm.cmd` if script execution is disabled. After changing the Vite configuration, restart the frontend server.

Create the PostgreSQL database named in `.env.local` before running migrations. The file is ignored by Git and is loaded automatically by the backend; existing environment variables take precedence. Alternatively, set `DATABASE_URL` (URL-encode special characters in its credentials). If no database settings are supplied, Django uses SQLite. Docker Compose uses its separate `.env` file and PostgreSQL container.

## Checks

```powershell
cd backend; python -m pytest; python manage.py check
cd ../frontend; npm.cmd test; npm.cmd run typecheck; npm.cmd run lint; npm.cmd run build
```

See [docs/architecture.md](docs/architecture.md), [docs/database.md](docs/database.md), [docs/api.md](docs/api.md), [docs/security.md](docs/security.md), and [docs/deployment.md](docs/deployment.md).
