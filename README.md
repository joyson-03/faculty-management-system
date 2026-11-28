# Faculty Management System

A web application for managing faculty, students, timetables, course allocation, publications, engagements, results, feedback and leave in a college or university.

This is a ground-up rebuild of an earlier Django-templates + MySQL project. The features are kept; the architecture, security and deployment story are not.

| | Original | This version |
|---|---|---|
| Frontend | Server-rendered HTML strings | React 18 single-page app (Vite) |
| Backend | Django views building HTML + raw SQL | Django 5 + Django REST Framework, documented OpenAPI API |
| Database | MySQL, `root`/`root` hard-coded | PostgreSQL via `DATABASE_URL` (SQLite fallback for quick local runs) |
| Auth | Plain-text passwords, `admin`/`admin` hard-coded, one global `uname` shared by all users | JWT access + rotating refresh tokens (blacklisted on logout), hashed passwords, real user accounts |
| Access control | Pages open to anyone who knew the URL | Four roles (Admin, HOD, Faculty, Student) enforced per endpoint and per record |
| Deployment | `run.bat` + dev server | Docker Compose, gunicorn, nginx, GitHub Actions CI, images on GHCR |

## Security issues in the original, and how they are fixed

| Problem | Fix |
|---|---|
| SQL built by string concatenation (SQL injection) | Django ORM everywhere; search/filter go through DRF filters |
| Passwords stored in plain text and shown in the "View Faculty" table | Django password hashing; passwords are write-only and never returned; strength validators (min 10 chars, no common passwords) |
| Hard-coded `admin`/`admin`, DB `root`/`root`, `SECRET_KEY`, `DEBUG=True` | All configuration from environment variables; the app refuses to start in production without `DJANGO_SECRET_KEY` |
| Global `uname` variable shared between concurrent users | Identity comes from each request's JWT |
| `DownloadAction?name=...` read any path under `static/files` (path traversal) | Files are stored under random names; downloads are by record ID and only after an authorisation check |
| HTML assembled from user data without escaping (XSS) | React escapes output by default; the API only returns JSON |
| Uploaded files kept under their original names, any type | Extension allow-list, size limit (`MAX_UPLOAD_MB`), random storage names, no public media URL |
| No rate limiting on login | Throttled login and password-change endpoints |

## Features

- **Faculty and students**: create, edit, delete; login accounts are created together with the profile.
- **Departments, courses, course allocation** (faculty and course must share a department).
- **Timetable** with clash detection: a lecturer or a room cannot be double-booked.
- **Publications, engagements, mark sheets**: file upload and authorised download.
- **Leave requests**: submit, approve or reject with a note, withdraw while pending, overlap check.
- **Feedback**: students rate teaching once per faculty and course; admins and HODs get per-faculty averages (`/api/feedback/summary/`).
- **Notifications**: timetable changes and leave decisions, with unread count.
- **Role-aware dashboard** with the next lectures.
- **Django admin** at `/admin/` for superusers; **Swagger UI** at `/api/docs/`.

### Who can do what

| | Admin | HOD | Faculty | Student |
|---|:-:|:-:|:-:|:-:|
| Manage departments, faculty, students | yes | no | edit own profile | no |
| Manage courses and allocations | yes | own department | no | no |
| Schedules, publications, engagements, mark sheets | all | own department | own records | read (schedules and results limited to their department and year) |
| Leave requests | review everything | review own department (not their own) | submit and withdraw own | no |
| Feedback | read all | read own department | read about themselves | submit |

## Quick start with Docker

```bash
cp .env.example .env
# edit .env: set DJANGO_SECRET_KEY and POSTGRES_PASSWORD
docker compose up -d --build
docker compose exec backend python manage.py createsuperuser
```

Open <http://localhost:8080>. Sign in with the superuser you just created (superusers are always the Admin role) and add departments, faculty and students from the UI.

Want sample data first? The seed command only runs with `DJANGO_DEBUG=true` (or `--force`), so for a throw-away demo:

```bash
docker compose exec -e DJANGO_DEBUG=true backend python manage.py seed_demo --password 'Choose-A-Demo-Pass1'
```

Accounts created: `admin`, `hod.cse`, `suresh`, `john`, `anita`, `alice`, `kumar`. Do not use seed data in production.

## Local development

```bash
# API (SQLite, no Docker needed)
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
export DJANGO_DEBUG=true
python manage.py migrate
python manage.py seed_demo --password 'Choose-A-Demo-Pass1'
python manage.py runserver            # http://localhost:8000

# UI (new terminal)
cd frontend
npm install
npm run dev                           # http://localhost:5173, proxies /api to :8000
```

Tests:

```bash
cd backend && python -m pytest        # 35 tests: auth, permissions, uploads, clashes, leave workflow
cd frontend && npm run build
```

## Deploying from GitHub

1. Create an empty repository on GitHub, then:
   ```bash
   git init && git add . && git commit -m "Initial commit"
   git branch -M main
   git remote add origin https://github.com/<you>/<repo>.git
   git push -u origin main
   ```
2. **CI** (`.github/workflows/ci.yml`) runs on every push and pull request: migration check, backend tests against PostgreSQL, frontend build, and a Docker build of both images.
3. **Images** (`.github/workflows/publish.yml`) are pushed to GitHub Container Registry on pushes to `main` and on `v*` tags, as `ghcr.io/<you>/<repo>-backend` and `ghcr.io/<you>/<repo>-frontend`. No extra secrets are needed; it uses `GITHUB_TOKEN`.
4. **Run it anywhere Docker runs** (a VPS, a college server): copy `docker-compose.yml` and `.env` to the machine and run `docker compose up -d --build`, or change the `build:` entries to the published `image:` names and use `docker compose pull`.
5. **Going live over HTTPS**: put a TLS-terminating proxy (Caddy, Traefik, Cloudflare, or a host-level nginx) in front of the `frontend` container, then set in `.env`:
   `DJANGO_ALLOWED_HOSTS=your.domain`, `DJANGO_CSRF_TRUSTED_ORIGINS=https://your.domain`, `DJANGO_SECURE_SSL=true`.

GitHub Pages cannot host this app, because it needs a running API and a database.

Back up the `pgdata` and `media` volumes regularly.

## Configuration

| Variable | Purpose | Default |
|---|---|---|
| `DJANGO_SECRET_KEY` | Signing key (required unless `DJANGO_DEBUG=true`) | none |
| `DJANGO_DEBUG` | Development mode | `false` |
| `DATABASE_URL` | e.g. `postgres://user:pass@host:5432/db` | SQLite file |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated host names | `localhost,127.0.0.1,backend` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` / `CORS_ALLOWED_ORIGINS` | Trusted origins | empty / `http://localhost:5173` |
| `DJANGO_SECURE_SSL` | HTTPS redirect, HSTS, secure cookies | `false` |
| `DJANGO_TIME_ZONE` | Timetable time zone | `Asia/Kolkata` |
| `JWT_ACCESS_MINUTES` / `JWT_REFRESH_DAYS` | Token lifetimes | `15` / `7` |
| `MAX_UPLOAD_MB` | Upload size limit | `10` |
| `LOGIN_THROTTLE_RATE` | Login attempts per client | `10/min` |

## Project layout

```
backend/    Django project (config/) and apps: accounts, directory, academics, workflow
frontend/   React app: src/resources.jsx declares every screen; components/ResourcePage.jsx renders them
.github/    CI, image publishing, Dependabot
docker-compose.yml, .env.example
```

Adding another list-and-edit screen on the frontend is one entry in `frontend/src/resources.jsx` (columns, form fields, who may create/edit/delete) plus a viewset on the backend.

## Known limitations and next steps

- JWTs are kept in `localStorage`, which is simple but exposed to XSS if one is ever introduced. For stricter setups move the refresh token to an `HttpOnly` cookie.
- Uploads are checked by extension and size, not scanned for malware. Add a scanner (e.g. ClamAV) if untrusted users upload.
- Notifications are in-app only. Email/SMS can hook into `workflow/services.py`.
- Faculty attendance tracking and PDF/Excel report export (in the original requirements list) are not built yet.
- Deleting a faculty member deletes their schedules, publications and other records.

## License

MIT
