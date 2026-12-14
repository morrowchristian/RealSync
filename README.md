# RealSync — CRM for Home Service Businesses

RealSync is a full-stack CRM for home service businesses (plumbers, HVAC, electricians, roofers) that makes sure no estimate or lead goes cold. Leads, estimates, follow-ups, and contracts in one place, built with **Django REST Framework** and **React + Vite + TypeScript**.

## Live demo

- **App:** https://realsync.tailaef3ad.ts.net — guest demo at `/demo`, no account needed
- **Deployment:** self-hosted. The full stack runs in Docker Compose on a home server and is exposed over HTTPS through a Tailscale Funnel tunnel — no port forwarding, and no cold starts.
- **Backup deployment:** frontend https://real-sync-eta.vercel.app/, backend https://realsync-backend.onrender.com. The backend there runs on Render's free plan, so it sleeps after 15 minutes of inactivity — the first request after a pause takes a while to wake up.

## What it does

- **Leads** — Create, edit, search, filter, archive, and restore leads. Each lead has a contact card, status tracking, and a notes field.
- **Lead form** — A configurable lead-entry form with solid built-in fields and optional custom fields. An admin can choose which fields are shown and which are required from Settings.
- **Estimates** — Track estimates through sent, followed up, won, and lost.
- **Follow-ups** — Log follow-ups per lead. The dashboard shows who to contact today so nothing slips.
- **Contracts** — Create and manage contracts, with archiving and protected deletion of signed contracts.
- **Spreadsheet views** — Leads and Contracts are shown as spreadsheet-style tables; double-click a lead to open its contact card.
- **Auth & trials** — Sign up with email and password. New accounts get a 5-day trial with creation quotas (50 leads, 20 contracts, 10 custom fields). Expired trials are removed automatically.
- **Visitor demo** — A read-only demo (`/demo`) shows sample data without signing up.
- **Per-user data** — Every account only sees its own leads, estimates, follow-ups, and contracts.

## Tech stack

- **Backend:** Django 5.2, Django REST Framework, SimpleJWT, Gunicorn, WhiteNoise
- **Frontend:** React 18, Vite 6, TypeScript, Tailwind CSS v3
- **Database:** PostgreSQL in the Docker stack (Neon Postgres on the backup deployment); SQLite by default for local non-Docker runs
- **Hosting:** Self-hosted Docker Compose (Postgres, Django/Gunicorn, nginx) behind a Tailscale Funnel HTTPS tunnel; Render + Vercel backup deployment
- **Testing:** Django test suite (backend); Jest, React Testing Library, MSW (frontend)

## Project structure

```
backend/                 # Django project
  backend/               # Project config (settings, urls, wsgi)
  users/                 # Agent/user model, auth, trials, quotas
  leads/                 # Lead and FollowUp models, API, tests
  contracts/             # Contract and Estimate models, API, tests
  manage.py
  requirements.txt
frontend/                # React + Vite app
  src/api/               # Axios instance and API services
  src/components/        # Reusable UI and form components
  src/pages/             # Dashboard, Leads, Contracts, Estimates,
                         # FollowUps, Auth, Settings, Demo
  src/__tests__/         # Jest tests with MSW
  src/utils/             # Shared helpers (e.g. request retry)
docker-compose.yml       # Local Docker stack (db, backend, frontend)
docker-compose.prod.yml  # Production overrides (secrets, localhost-only ports)
nginx.prod.conf          # Production nginx: SPA + /api/ reverse proxy
.env.example             # Production environment template
```

## Setup & run

### Docker (local stack)

The fastest way to run the whole stack locally — Postgres, Django/Gunicorn, and the React frontend behind nginx:

```bash
docker compose up --build
```

Then open http://localhost:8080 (frontend) — the API is at http://localhost:8000/api/. The base `docker-compose.yml` uses local-dev-only placeholder secrets and debug mode; never use it as-is for a public deployment. For production, see [Self-hosting](#self-hosting--production-deployment) below.

### Backend

```bash
cd backend
python -m venv env
source env/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

By default the backend uses a local SQLite database (`db.sqlite3`). To use Postgres instead, set `DATABASE_URL` before running migrations. A superuser is created automatically on deploy via `ensure_superuser`; locally, use `python manage.py createsuperuser`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend talks to `http://localhost:8000/api/` by default. To point it at a different backend, set `VITE_API_URL` in a `.env` file (for example, `VITE_API_URL=https://realsync-backend.onrender.com/api/` for the deployed backend).

### Tests

```bash
# Backend (from backend/)
python manage.py test

# Frontend (from frontend/)
npm test
```

## Self-hosting / Production deployment

The live instance at https://realsync.tailaef3ad.ts.net runs the exact stack in this repo, self-hosted on a home server. Architecture:

- **Three Compose services** — `db` (Postgres 16, named volume, healthcheck), `backend` (Django + Gunicorn), `frontend` (React build served by nginx). All three use `restart: unless-stopped`.
- **Same-origin API** — nginx serves the SPA and reverse-proxies `/api/` to `backend:8000` over the Compose network (`nginx.prod.conf`), and the frontend is built with a relative `VITE_API_URL=/api/`. One public origin, no browser CORS dependency.
- **HTTPS tunnel** — [Tailscale Funnel](https://tailscale.com/kb/1223/funnel) exposes the frontend port over HTTPS with an outbound-only tunnel: no port forwarding, home IP hidden. Only the frontend is exposed; the backend and database are never reachable from the internet.
- **Locked-down ports** — `docker-compose.prod.yml` binds every host port to `127.0.0.1` only, sets `DJANGO_DEBUG=False`, and reads all secrets from a gitignored `.env`.
- **No cold starts** — the stack runs continuously, unlike the Render free-tier backup deployment.

To run it in production:

1. Create `.env` from the template and generate real secrets:

   ```bash
   cp .env.example .env
   python3 -c "import secrets; print(secrets.token_urlsafe(50))"  # DJANGO_SECRET_KEY
   python3 -c "import secrets; print(secrets.token_hex(24))"      # POSTGRES_PASSWORD (URL-safe)
   ```

   Set `ALLOWED_HOSTS=localhost,127.0.0.1,<your-public-hostname>` and `CORS_ALLOWED_ORIGINS=https://<your-public-hostname>,http://localhost:8080`. Never commit `.env` — it is gitignored.

2. Build and start the production stack:

   ```bash
   docker compose -f docker-compose.yml -f docker-compose.prod.yml up --build -d
   ```

   `docker-compose.prod.yml` uses the Compose `!override` tag to replace the base file's port mappings, which requires Docker Compose v2.24 or newer.

3. Expose the frontend over HTTPS. With Tailscale Funnel:

   ```bash
   tailscale funnel --bg http://127.0.0.1:8080
   ```

   Point the tunnel at `127.0.0.1` explicitly, and make sure `<your-public-hostname>` in `.env` matches the hostname the tunnel gives you — then recreate the backend (`docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d backend`) so Django picks it up.

4. Verify: `curl https://<your-public-hostname>/api/ping/` should return `{"message":"pong"}`, and the guest demo at `/demo` should load with sample data.

5. Create your account and (optionally) seed it with sample data so the dashboard isn't empty:

   ```bash
   docker compose -f docker-compose.yml -f docker-compose.prod.yml exec backend python manage.py createsuperuser
   docker compose -f docker-compose.yml -f docker-compose.prod.yml exec backend python manage.py seed_account --username <your-username>
   ```

   `seed_account` adds 8 sample home-service leads across all statuses, 4 estimates, 2 contracts, and 5 follow-ups with due dates relative to the day you run it. It is idempotent — re-running it does not create duplicates. All sample people are fictional.
