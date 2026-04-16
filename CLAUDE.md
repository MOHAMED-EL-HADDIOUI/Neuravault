# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Neuravault is an AI-powered personal knowledge management platform using Gemini Embedding 2 for semantic search across documents, notes, and web content.

## Commands

### Docker (all services - recommended)

```bash
docker-compose up -d      # Start all services
docker-compose down        # Stop all services
docker-compose logs -f backend          # View backend logs
docker-compose logs -f celery-worker    # View Celery worker logs
docker-compose ps          # Check service status
docker-compose exec backend alembic upgrade head  # Run migrations in container
```

**Services**: API at `http://localhost:8000`, Frontend at `http://localhost:3000`, Flower at `http://localhost:5555`

### Backend (Python 3.12)

```bash
cd neuravault/backend
pip install -r requirements.txt
pip install python-magic    # Required for MIME type detection in file uploads
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# Celery workers (separate terminals)
celery -A app.workers.celery_app worker --loglevel=info
celery -A app.workers.celery_app beat --loglevel=info
```

### Frontend (Node.js 20+)

```bash
cd neuravault/frontend
npm install --legacy-peer-deps    # Required due to React 19 peer deps
npm run dev      # Development server
npm run build    # Production build
npm run lint     # ESLint
npm run test     # Vitest (watch mode)
npm run test -- --run    # Run tests once
```

### Chrome Extension

```bash
# Development
1. Open Chrome and navigate to chrome://extensions/
2. Enable "Developer mode"
3. Click "Load unpacked"
4. Select the neuravault/chrome-extension directory

# After making changes
1. Go to chrome://extensions/
2. Click refresh icon on Neuravault extension
3. Reload any open tabs to update content scripts
```

### Tests

```bash
# Backend (run from neuravault/backend directory)
python -m pytest tests/ -v                   # All tests
python -m pytest tests/test_main.py -v       # Single test file
python -m pytest -k "test_name_pattern" -v   # Tests matching pattern

# Frontend (run from neuravault/frontend directory)
npm run test -- --run                         # All tests once
npm run test -- path/to/test.ts --run         # Single test file
npm run test -- --grep "pattern" --run        # Tests matching pattern
```

### Linting

```bash
# Backend
cd neuravault/backend && ruff check app/

# Frontend
cd neuravault/frontend && npm run lint
```

### Migrations

```bash
cd neuravault/backend
alembic revision --autogenerate -m "message"   # Create new migration
alembic upgrade head                            # Apply all pending migrations
alembic downgrade -1                            # Rollback one revision
alembic current                                 # Show current revision
alembic history                                 # Show migration history
```

**Important**: Always run `alembic upgrade head` after pulling new code to ensure the database schema is current.

## Architecture

### Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | Next.js 15, React 19, Tailwind CSS, Zustand, TanStack Query |
| Backend | FastAPI, Python 3.12, SQLAlchemy 2.0 |
| Database | PostgreSQL 16 + pgvector (768-dim vectors, HNSW index) |
| AI | Gemini Embedding 2 (`text-embedding-004`), Gemini Pro |
| Task Queue | Celery + Redis + Flower |
| Reverse Proxy | Caddy |
| Monitoring | Prometheus + Grafana, Loki for logs |

### Docker Services

The `docker-compose.yml` includes all services:
- **postgres**: pgvector/pgvector:pg16 (port 5432)
- **redis**: Redis 7.2 (port 6379)
- **minio**: S3-compatible storage (ports 9000, 9001)
- **backend**: FastAPI (port 8000)
- **celery-worker**: Async task processing
- **celery-beat**: Scheduled task scheduler
- **celery-flower**: Celery monitoring UI (port 5555)
- **frontend**: Next.js (port 3000)

### Directory Structure

**Note**: All application code is under the `neuravault/` subdirectory.

```
neuravault/
├── backend/app/
│   ├── api/v1/       # 16 routers: auth, vaults, documents, search, chat, graph, tags, contradictions, timeline, notifications, collaboration, annotations, team, subscriptions, gmail, webclip
│   ├── core/         # Config (.env loading), database (SQLAlchemy), rate_limit, security_headers
│   ├── models/       # SQLAlchemy: user, vault, document, chunk, tag, knowledge_edge, chat, annotation, vault_member, document_tag
│   ├── services/     # embedding, llm, ingestion, search, reader, graph, tagging, contradiction, topic_evolution, notification, email_template
│   │   └── embedding.py  # Supports both legacy and new Google GenAI SDKs
│   ├── templates/    # Jinja2 email templates (weekly/monthly digest)
│   └── workers/      # Celery tasks + beat scheduler
├── frontend/src/
│   ├── app/          # Next.js pages: login, signup, dashboard, vault/[id]/[search|chat|graph|documents|document/[id]|tags|settings]
│   ├── components/   # SemanticSearchBar, DocumentCard, KnowledgeGraph, ChatInterface, RelatedDocsSidebar, TagCloud, TimelineView, DocumentViewer
│   ├── lib/          # API client with Bearer token auth
│   ├── hooks/        # Custom React hooks
│   └── types/        # TypeScript types
├── chrome-extension/ # Browser extension for web clipping
│   ├── manifest.json # Manifest v3
│   ├── popup.html    # Extension popup UI
│   ├── popup.js      # Popup logic
│   ├── background.js # Service worker
│   ├── content.js    # Content script for page interaction
│   └── icons/        # Extension icons (16, 32, 48, 128px)
├── docker-compose.yml      # Local development
├── docker-compose.prod.yml # Production deployment
├── init.sql                # PostgreSQL/pgvector initialization (HNSW index config)
└── Caddyfile               # Reverse proxy + SSL config
```

## Data Flow

1. **Ingestion**: Document upload → text extraction → chunking (512 tokens, 50% overlap)
2. **Embedding**: Chunks embedded via Gemini `text-embedding-004` (768 dimensions)
3. **Storage**: Vectors in pgvector, metadata in PostgreSQL
4. **Search**: Query embedded, cosine similarity (`<=>` operator) ranking via pgvector, minimum threshold 0.5
5. **RAG Chat**: Retrieved chunks passed to Gemini Pro with citations

## Key Implementation Details

- **16 API routers** registered in `app/main.py`: auth, vaults, documents, search, chat, graph, tags, contradictions, timeline, notifications, collaboration, annotations, team, subscriptions, gmail, webclip
- **768-dimensional embeddings** using `text-embedding-004` model
- **pgvector cosine similarity search** (`<=>` operator) with HNSW index
- **JWT authentication** stored in HttpOnly cookies (XSS resistant) + CSRF tokens for state-changing operations
- **Rate limiting** middleware applied globally via `RateLimitMiddleware`
- **Celery workers** for async document processing and scheduled digests
- **Dual Gemini SDK support**: `app/services/embedding.py` auto-detects legacy `google-generativeai` or new `google.genai`; install only one
- **Chrome extension** for web clipping uses Manifest v3 with service worker, content scripts, and context menus

### Authentication Pattern

JWT tokens are stored in **HttpOnly cookies** (not localStorage) for XSS resistance. CSRF tokens are read from a non-HttpOnly cookie and sent as `X-CSRF-Token` header for state-changing operations:

```typescript
// Frontend: getAuthHeaders() from lib/api.ts
const headers = getAuthHeaders('POST'); // Adds X-CSRF-Token for mutating requests
fetch(url, { method: 'POST', headers, credentials: 'include' });
```

### Security Hardening (Implemented)

- **SSRF protection**: `app/core/security.py` blocks private IP ranges, localhost, and cloud metadata endpoints
- **SQL injection**: All search queries use parameterized SQL; source_type filters use a whitelist
- **Prompt injection**: User input sanitized in `app/core/security.py`; patterns detected and redacted in `prompts.py`
- **File uploads**: MIME type validation via `python-magic` (magic bytes), 50MB max, hash-based safe filenames
- **Security headers**: `SecurityHeadersMiddleware` adds X-Frame-Options, X-Content-Type-Options, CSP, Referrer-Policy, Permissions-Policy, HSTS (prod only)
- **Exception handling**: Global handler suppresses stack traces in production

### Key Database Models

Located in `backend/app/models/`:
- **User** — accounts with plan (free/pro/team)
- **Vault** — knowledge bases with owner
- **Document** — ingested content (PDF, URL, audio, etc.)
- **Chunk** — text segments with 768-dim embeddings stored in pgvector
- **Tag** — auto and manual document tags
- **KnowledgeEdge** — document-to-document similarity edges
- **ChatSession/ChatMessage** — RAG chat history
- **VaultMember** — team collaboration roles (owner/editor/viewer)
- **Annotation** — document highlights and notes

### Core Services

Located in `backend/app/services/`:
- **embedding.py** — Gemini Embedding 2 with retry logic and dual SDK support
- **llm.py** — Gemini Pro for RAG responses
- **search.py** — pgvector semantic search with parameterized queries
- **ingestion.py** — document processing pipeline (Celery task)
- **reader.py** — text extraction from PDF/DOCX/images
- **graph.py** — knowledge graph edge generation
- **tagging.py** — auto-tagging with k-means clustering
- **contradiction.py** — cross-document contradiction detection
- **topic_evolution.py** — timeline tracking of knowledge focus
- **notification.py** — proactive notifications and reminders

## Environment Variables

Required in `.env`:
- `GOOGLE_API_KEY` — Gemini API key
- `DATABASE_URL` — PostgreSQL connection string
- `REDIS_URL` — Redis connection string
- `JWT_SECRET` — JWT signing secret (minimum 32 characters)
- `OPENAI_API_KEY` — OpenAI key (Whisper for audio transcription)
- `STRIPE_SECRET_KEY` — Stripe key (subscriptions)

Optional:
- `S3_ENDPOINT`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `S3_BUCKET` — MinIO/S3 file storage
- `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` — Gmail OAuth integration
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `SMTP_FROM` — email digest delivery

## Documentation

- Full architecture spec: `NEURAVAULT.md`
- Agent coding guidelines and security hardening details: `AGENTS.md`

## Troubleshooting

**Database connection errors**: Ensure PostgreSQL is running and `DATABASE_URL` is correct. For Docker: `docker-compose ps` to check service status.

**Embedding API errors**: Verify `GOOGLE_API_KEY` is set and valid. Check rate limits in Google Cloud Console.

**Celery worker not processing**: Ensure Redis is running. Check worker logs: `docker-compose logs celery-worker`. Workers process async tasks like document ingestion and embedding.

**Frontend can't connect to backend**: Verify `NEXT_PUBLIC_API_URL` points to the correct backend URL (http://localhost:8000 for local dev).

**Embedding dimension mismatch**: All embeddings must use 768 dimensions (configured in `EMBEDDING_DIMENSION`). The pgvector index is built for this dimension.

**Gemini API rate limits**: Retry logic in `embedding.py` (3 retries with exponential backoff). Reduce batch sizes in `batch_embed()` calls if hitting limits.

**Migration conflicts**: Check the current revision with `alembic current` and review history with `alembic history`.

**File upload fails**: Ensure MinIO/S3 is running. Check `S3_ENDPOINT`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `S3_BUCKET` are configured.

**Email digests not sending**: Verify SMTP configuration in environment variables. Check Celery beat scheduler is running (`celery-beat` service).

**Chrome extension not working**: Ensure the API URL is correct in extension settings. For local development, the backend must be at `http://localhost:8000`. Check the background service worker console for errors (chrome://extensions → Details → Inspect views: service worker).

**Chrome extension cannot save clips**: Verify you're logged in via the extension popup. Ensure at least one vault exists. Check CORS settings allow the extension origin.