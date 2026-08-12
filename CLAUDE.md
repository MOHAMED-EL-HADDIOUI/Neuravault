# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Neuravault is an AI-powered knowledge management platform. Users organize documents into vaults, which are semantically indexed using Gemini embeddings (768-dim vectors stored in pgvector). Features include semantic search, RAG chat, knowledge graphs, auto-tagging, contradiction detection, and web clipping.

## Commands

All application code lives under `neuravault/`. Commands must run from the correct subdirectory.

### Docker (recommended for full stack)

```bash
# From repo root — .env file must exist at root level
docker-compose up -d                    # Start core services (postgres, redis, minio, backend, celery, frontend)
docker-compose --profile dev up -d      # Also start Flower (Celery monitor)
docker-compose --profile monitoring up -d  # Also start Prometheus/Grafana/Loki
docker-compose exec backend alembic upgrade head  # Run migrations
docker-compose logs -f backend          # Tail backend logs
docker-compose down                     # Stop all
docker-compose down -v                  # Stop all + delete volumes (DESTRUCTIVE)
```

### Backend (Python 3.12)

```bash
cd neuravault/backend
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 5000

# Celery (separate terminals)
celery -A app.workers.celery_app worker --loglevel=info
celery -A app.workers.celery_app beat --loglevel=info
```

### Frontend (Node.js 20+)

```bash
cd neuravault/frontend
npm install --legacy-peer-deps    # Required — React 19 peer dep conflicts
npm run dev                       # Dev server at localhost:3000
npm run build
npm run lint
```

### Tests

```bash
# Backend (from neuravault/backend)
python -m pytest tests/ -v
python -m pytest tests/test_search.py -v                   # Single file
python -m pytest tests/test_search.py::test_semantic_search -v  # Single test
python -m pytest -k "test_name_pattern" -v                 # Pattern match
pytest --cov=app --cov-report=term-missing                 # Coverage (CI requires 60%)

# Frontend (from neuravault/frontend)
npm run test -- --run                              # All tests once (Vitest)
npm run test -- src/components/ChatInterface.test.tsx --run  # Single file
npm run test -- --grep "pattern" --run             # Pattern match
npm run test:e2e                                   # E2E tests (Playwright)
npm run test:e2e:ui                                # E2E tests with UI
npm run test:a11y                                  # Accessibility tests
```

### Linting

```bash
cd neuravault/backend && ruff check app/
cd neuravault/frontend && npm run lint
```

### Migrations

```bash
cd neuravault/backend
alembic revision --autogenerate -m "add field_name to table_name"
alembic upgrade head
alembic downgrade -1       # Rollback one
alembic current            # Show current revision
```

## Architecture

### Stack

- **Backend**: FastAPI + SQLAlchemy 2.0 (sync sessions, not async) + Celery + Redis
- **Frontend**: Next.js 15 (app router) + React 19 + Tailwind + Zustand + TanStack Query
- **Database**: PostgreSQL 16 + pgvector extension (HNSW index, 768-dim cosine similarity)
- **AI**: Gemini `text-embedding-004` for embeddings, Gemini Pro for RAG chat
- **Storage**: MinIO (S3-compatible) for file uploads
- **Chrome Extension**: Manifest v3 web clipper

### Data Flow

1. **Ingest**: Upload → text extraction (`services/reader.py`) → chunking (512 tokens, 50% overlap) → embed via Gemini → store vectors in pgvector
2. **Search**: Query → embed → cosine similarity (`<=>` operator) → rank results
3. **RAG Chat**: Search top-K chunks → pass as context to Gemini Pro → response with citations
4. **Knowledge Graph**: Pairwise document similarity above threshold (0.75) creates edges → D3.js visualization

Document processing runs asynchronously via Celery workers. Documents have status: `PENDING` → `PROCESSING` → `READY`/`FAILED`. Only query `READY` documents.

### Backend Structure (`neuravault/backend/app/`)

**Entry point**: `main.py` assembles the FastAPI app. Middleware is applied in this order (first listed = outermost):
1. SecurityHeaders → 2. CorrelationID → 3. CSRF → 4. RequestSizeLimit → 5. CostTracking → 6. RateLimit → 7. CORS

**Routers** (`api/v1/`): 20 routers mounted at `/api/v1` prefix: auth, vaults, documents, search, chat, graph, tags, contradictions, timeline, notifications, collaboration, annotations, team, subscriptions, gmail, webclip, two_factor, email_verification, tasks, search_metrics. The `metrics` router is at root `/metrics` for Prometheus.

**Auth pattern**: JWT in HttpOnly cookies (not localStorage). CSRF token from a non-HttpOnly cookie sent as `X-CSRF-Token` header for mutating requests. Auth dependency: `get_current_user` from `api/v1/auth.py`.

**Authorization**: `api/deps.py` provides `require_vault_access(db, vault_id, user_id, required_role)` which checks ownership then team membership with role levels (VIEWER < EDITOR < OWNER).

**Database**: Sync SQLAlchemy with `SessionLocal` factory. Dependency `get_db()` yields sessions. All models use UUID primary keys and `created_at`/`updated_at` timestamps. Base is `declarative_base()` from `core/database.py`.

**Models** (`models/`): User, Vault, Document, Chunk (with pgvector embedding column), Tag, KnowledgeEdge, ChatSession/ChatMessage, Annotation, VaultMember, SearchMetric. Key relationships: User→Vault→Document→Chunk (all one-to-many), Document↔Tag (many-to-many via DocumentTag).

**Embedding service** (`services/embedding.py`): Auto-detects whether the new `google.genai` SDK or legacy `google-generativeai` is installed. Uses `text-embedding-004` model. Has retry logic (tenacity), circuit breaker, cost tracking, and validation. Falls back to OpenAI embeddings if Gemini fails and `OPENAI_API_KEY` is set.

**Celery** (`workers/`): Broker is Redis. Task queues: `default`, `ingestion`, `embedding`. Beat schedules: weekly digest (Mondays 9am), monthly digest (1st 9am), knowledge graph rebuild (hourly).

**Error codes**: `core/errors.py` defines `APIError` with codes like `ERR_AUTH_001`, `ERR_VAULT_001`. Use `raise_not_found()`, `raise_forbidden()`, etc.

### Frontend Structure (`neuravault/frontend/src/`)

**Pages** (`app/`): Login, signup, dashboard, onboarding, and vault pages at `/vault/[id]/{search,chat,graph,document,document/[id],tags,team,settings,timeline,contradictions}`.

**API client** (`lib/api.ts`): Fetch-based, sends `Authorization: Bearer` header and `X-CSRF-Token` for mutations. `credentials: 'include'` for cookie auth.

**State**: Zustand store (`lib/store.ts`) for app state (current vault, user, search). TanStack Query for server data fetching/caching.

### Docker Services

**Two docker-compose files exist:**
- **Root `docker-compose.yml`** (use this): Full stack with postgres (pgvector:pg16), redis (7.2), minio, backend, celery-worker, celery-beat, frontend. Optional profiles: `dev` (adds Flower), `monitoring` (adds Prometheus, Grafana, Loki).
- **`neuravault/docker-compose.yml`** (legacy): Older configuration, avoid using.

The `.env` file at root level is required. Must set: `POSTGRES_PASSWORD`, `REDIS_PASSWORD`, `GOOGLE_API_KEY`, `JWT_SECRET`, `MINIO_ROOT_USER`, `MINIO_ROOT_PASSWORD`, `FLOWER_PASSWORD`.

### Services URLs (local dev)

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:5000 |
| API Docs (Swagger) | http://localhost:5000/docs |
| Flower (Celery) | http://localhost:5555 |
| MinIO Console | http://localhost:9001 |
| Grafana | http://localhost:3001 |

## Key Patterns

- **All embeddings are 768 dimensions**. The pgvector HNSW index is built for this. Changing `EMBEDDING_DIMENSION` requires recreating the index and re-embedding all documents.
- **Gemini SDK**: Install either `google-generativeai` (legacy) OR `google-genai` (new), not both. The embedding service auto-detects.
- **Rate limiting** is plan-based: Free (100/min), Pro (500/min), Team (2000/min).
- **Pydantic schemas** (`schemas/`) validate all API request/response bodies.
- **Health endpoints**: `GET /health` (liveness), `GET /readiness` (checks DB/Redis/Celery), `GET /health/detailed` (authenticated, includes latencies).
- **Structured logging**: JSON logs with correlation IDs via `core/logging.py`. Use `get_logger(__name__)`.
- **Circuit breakers** (`core/circuit_breaker.py`): Wrap Gemini and OpenAI calls for graceful degradation.

## Pitfalls

- Always run `alembic upgrade head` after pulling — schema changes cause runtime errors otherwise.
- Frontend `npm install` requires `--legacy-peer-deps` due to React 19 peer dependency conflicts.
- Backend commands run from `neuravault/backend`, frontend from `neuravault/frontend`. Wrong directory = import errors.
- SMTP vars (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `SMTP_FROM`) are required for password reset and email verification to work.
- Gemini API has rate limits — keep embedding batch sizes under 100 chunks.
- The `docker-compose.yml` is at repo root, but the older `neuravault/docker-compose.yml` also exists. Use the root one.
- SQLAlchemy sessions are **sync, not async**. Do not use `async def` in route handlers or `await` on database queries.
- Backend uses `google-generativeai==0.8.3` (legacy SDK). The embedding service auto-detects and supports both legacy and new `google.genai` SDK.
