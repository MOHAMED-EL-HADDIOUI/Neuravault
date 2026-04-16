# CLAUDE.md
This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Neuravault is an AI-powered personal knowledge management platform using Gemini Embedding 2 for semantic search across documents, notes, and web content.

## Commands

### Docker (all services - recommended)
```bash
cd neuravault
docker-compose up -d
docker-compose down
```

### Backend (Python 3.12)
```bash
cd neuravault/backend
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# Celery workers (separate terminals)
celery -A app.workers.celery_app worker --loglevel=info
celery -A app.workers.celery_app beat --loglevel=info
```

**Note on Gemini SDK**: The embedding service (`app/services/embedding.py`) supports both the legacy `google-generativeai` SDK and the new `google.genai` SDK. It auto-detects which is installed and uses the appropriate API.

### Frontend (Node.js 20+)
```bash
cd neuravault/frontend
npm install --legacy-peer-deps
npm run dev          # Development server
npm run build        # Production build
npm run lint         # ESLint
npm run test         # Vitest (watch mode)
npm run test -- --run  # Run tests once
```

### Tests
```bash
# Backend
cd neuravault/backend
python -m pytest tests/ -v
python -m pytest tests/test_main.py -v           # Single test file
python -m pytest -k "test_name_pattern" -v      # Run tests matching pattern

# Frontend
cd neuravault/frontend
npm run test -- --run
npm run test -- path/to/test.ts --run           # Single test file
npm run test -- --grep "test name" --run        # Run tests matching pattern
```

### Linting
```bash
# Backend
cd neuravault/backend
ruff check app/

# Frontend
cd neuravault/frontend && npm run lint
```

### Migrations
```bash
cd neuravault/backend
alembic revision --autogenerate -m "message"
alembic upgrade head
```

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

### Directory Structure
```
neuravault/
├── backend/app/
│   ├── api/v1/          # 20 routers: auth, vaults, documents, search, chat, graph, tags, contradictions, timeline, notifications, collaboration, annotations, team, subscriptions, gmail, webclip
│   ├── core/            # Config (.env loading), database (SQLAlchemy), rate_limit
│   ├── models/          # SQLAlchemy: user, vault, document, chunk, tag, knowledge_edge, chat, annotation, vault_member, document_tag
│   ├── services/        # Business logic: embedding, llm, ingestion, search, reader, graph, tagging, contradiction, topic_evolution, notification, email_template
│   │   └── embedding.py # Supports both legacy and new Google GenAI SDKs
│   ├── templates/       # Jinja2 email templates (weekly_digest.html, monthly_digest.html)
│   └── workers/         # Celery tasks + beat scheduler
├── frontend/src/
│   ├── app/             # Next.js pages: login, signup, dashboard, vault/[id]/[search|chat|graph|documents|document/[id]|tags|settings]
│   ├── components/      # React: SemanticSearchBar, DocumentCard, KnowledgeGraph, ChatInterface, RelatedDocsSidebar, TagCloud, TimelineView, DocumentViewer
│   ├── lib/             # API client (fetch-based, Bearer token auth)
│   ├── hooks/           # Custom React hooks
│   └── types/           # TypeScript types
├── docker-compose.yml   # Local development
├── docker-compose.prod.yml
├── init.sql             # PostgreSQL/pgvector initialization (HNSW index config)
├── Caddyfile            # Reverse proxy config
└── docs/                # Docusaurus documentation site
```

## Data Flow

1. **Ingestion**: Document upload → text extraction → chunking (512 tokens, 50% overlap)
2. **Embedding**: Chunks embedded via Gemini `text-embedding-004` (768 dimensions)
3. **Storage**: Vectors in pgvector, metadata in PostgreSQL
4. **Search**: Query embedded, cosine similarity ranking via pgvector
5. **RAG Chat**: Retrieved chunks passed to Gemini Pro with citations

## Key Implementation Details

- 15 API routers registered in `app/main.py` (including webclip router)
- 768-dimensional embeddings using `text-embedding-004` model
- pgvector cosine similarity search (`<=>` operator) with HNSW index
- JWT authentication with Bearer token
- Rate limiting middleware applied globally via `RateLimitMiddleware`
- Celery workers for async document processing and scheduled digests
- Dual Gemini SDK support (legacy `google-generativeai` and new `google.genai`)

## Environment Variables

Required in `.env`:
- `GOOGLE_API_KEY` - Gemini API key
- `DATABASE_URL` - PostgreSQL connection
- `REDIS_URL` - Redis connection
- `JWT_SECRET` - JWT signing secret
- `OPENAI_API_KEY` - OpenAI key (Whisper for audio transcription)
- `STRIPE_SECRET_KEY` - Stripe key (subscriptions)

Optional:
- `S3_ENDPOINT`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `S3_BUCKET` - MinIO/S3 file storage
- `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` - Gmail OAuth integration
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `SMTP_FROM` - Email digest delivery

## Documentation

- Full architecture spec: `NEURAVAULT.md`
- Agent coding guidelines: `AGENTS.md`
