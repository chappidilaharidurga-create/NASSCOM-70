# TRUTHGUARD AI

**Multimodal Misinformation Detection & Evidence-Based Fact Verification Platform**

TRUTHGUARD AI helps analysts and users investigate potentially misleading **text, images, videos, and audio** using modular AI/media adapters, transparent evidence retrieval, a deterministic verdict policy, full service-availability audit trails, and downloadable PDF reports.

---

## Core Truth & Safety Principles

- **Zero invented evidence:** Never fabricates citations, URLs, confidence scores, or detection outputs.
- **Four verdicts only:** `VERIFIED`, `MISLEADING`, `UNVERIFIED`, `MIXED`.
- **Explicit separation:** Model confidence (`Not provided` when unavailable), evidence strength (`STRONG` / `MODERATE` / `LIMITED` / `INSUFFICIENT`), source credibility factors, and final verdict are reported separately.
- **Honest provider states:** Every service run logs `COMPLETED`, `UNAVAILABLE`, `FAILED`, or `SKIPPED`. When a search/AI provider is not configured, the pipeline cleanly returns `UNVERIFIED`.
- **Synthetic media restraint:** Deepfake/synthetic-media indicators are never claimed unless a configured detector actually ran. Voice identity is never inferred.
- **Sample data isolation:** Live dashboard/analytics exclude `is_sample_data=true` records.

---

## Repository Structure

```text
├── backend/
│   ├── app/
│   │   ├── ai/              # Modular provider interfaces, adapters, registry
│   │   ├── api/             # FastAPI routes (auth, analysis, history, reports, profile, admin)
│   │   ├── core/            # Config, Argon2/JWT security, logging, rate limit, SSRF guard
│   │   ├── db/              # SQLAlchemy 2 session & base
│   │   ├── media/           # File signature validation, EXIF metadata, OpenCV keyframes
│   │   ├── models/          # 11 SQLAlchemy entities
│   │   ├── reports/         # ReportLab PDF report generator
│   │   ├── schemas/         # Pydantic v2 schemas
│   │   ├── services/        # Analysis orchestration pipelines
│   │   ├── tasks/           # Optional Celery/Redis worker config
│   │   ├── verification/    # Script language detection, verdict policy, engine
│   │   └── main.py
│   ├── alembic/             # Database migrations (0001_initial_schema.py)
│   ├── tests/               # pytest unit & integration tests
│   ├── .env.example
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/      # Layout shell, protected routes, reusable UI primitives
│   │   ├── context/         # AuthContext (HttpOnly cookie), ToastContext
│   │   ├── pages/           # All 12 application routes
│   │   ├── services/        # Axios API client
│   │   ├── styles/          # Tailwind + cybersecurity design tokens
│   │   ├── test/            # Vitest component tests
│   │   └── types/           # TypeScript API contracts
│   ├── .env.example
│   ├── Dockerfile
│   ├── package.json
│   └── vite.config.ts
└── docker-compose.yml
```

---

## Prerequisites

- **Python 3.11+**
- **Node.js 20+** and **npm**
- Optional: **Tesseract OCR** (`tesseract-ocr`, plus `hin` / `tel` language packs)
- Optional: **Docker Desktop** (for PostgreSQL + Redis + Celery deployment)

---

## Quick Start (Local Development)

### 1. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env to set SECRET_KEY and any optional AI/search provider keys
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

- OpenAPI docs: `http://127.0.0.1:8000/api/docs`
- Health check: `http://127.0.0.1:8000/api/health`
- Readiness & provider status: `http://127.0.0.1:8000/api/ready`

### 2. Frontend

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

- App URL: `http://localhost:5173` (proxies `/api` to `http://127.0.0.1:8000`)

### 3. Production Stack (Docker Compose)

```powershell
Copy-Item backend\.env.example backend\.env
docker compose up --build
```

Runs PostgreSQL 16, Redis 7, FastAPI backend, Celery worker, and Nginx-served React frontend (`http://localhost:8080`).

---

## Configuring Optional AI & Evidence Providers

Edit `backend/.env` (never commit `.env` or expose keys to the frontend):

| Capability | Env Vars |
|---|---|
| Claim Extraction & Evidence Stance (LLM) | `LLM_PROVIDER=openai_compatible`, `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` |
| Fact-Check / Evidence Search | `SEARCH_PROVIDER=google_factcheck` (`GOOGLE_FACTCHECK_API_KEY`) or `tavily`/`serper` (`SEARCH_API_KEY`) |
| OCR | `OCR_PROVIDER=auto` (or `tesseract`/`none`), optional `TESSERACT_CMD` |
| Vision Analyzer | `VISION_PROVIDER=openai_compatible`, `VISION_API_KEY`, `VISION_BASE_URL`, `VISION_MODEL` |
| Speech-to-Text (Whisper API) | `STT_PROVIDER=openai_whisper`, `STT_API_KEY`, `STT_BASE_URL`, `STT_MODEL` |
| Bootstrap Admin Account | `BOOTSTRAP_ADMIN_EMAIL`, `BOOTSTRAP_ADMIN_PASSWORD` |

---

## Security Highlights

- **Authentication:** Argon2id password hashing + JWT stored in `HttpOnly`, `SameSite=Lax` cookies (no tokens in `localStorage`). Optional `Bearer` header supported for API clients.
- **Upload Validation:** Server-side extension allowlist, size limits, magic-byte file signature inspection, SHA-256 hashing, randomized storage keys outside public web root, and path-traversal checks.
- **SSRF Protection:** Outbound URL fetcher blocks loopback, private, link-local, multicast, reserved, and cloud metadata IPs, validates redirects, and enforces byte/time limits.
- **Authorization:** Strict per-user ownership checks on all history, status, feedback, and report endpoints; role-based `require_admin` guard on `/api/admin/overview`.
- **Logging:** JSON structured logs with automatic secret/token redaction.

---

## Running Tests & Checks

### Backend
```powershell
cd backend
pytest
ruff check app tests
mypy app
```

### Frontend
```powershell
cd frontend
npm run typecheck
npm run test
npm run build
```

---

## API Overview

| Group | Endpoints |
|---|---|
| Health | `GET /api/health`, `GET /api/ready` |
| Auth | `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` |
| Analysis | `POST /api/analyze/text`, `POST /api/analyze/image`, `POST /api/analyze/video`, `POST /api/analyze/audio`, `GET /api/analyze/{id}/status`, `POST /api/verify/claim` |
| History & Analytics | `GET /api/history`, `GET /api/history/{id}`, `DELETE /api/history/{id}`, `GET /api/dashboard/stats`, `GET /api/analytics` |
| Reports, Profile & Admin | `POST /api/feedback`, `GET /api/reports/{id}`, `GET /api/profile`, `PATCH /api/profile`, `POST /api/profile/change-password`, `GET /api/admin/overview` |
