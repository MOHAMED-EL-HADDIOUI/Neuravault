# Neuravault

AI-powered personal knowledge management platform using **Gemini Embedding 2** for semantic search across your documents, notes, and web content.

## Features

- **Semantic Search** — Natural language queries powered by Gemini Embedding 2 with pgvector similarity search
- **RAG Chat** — Chat with your knowledge base, backed by real document chunks with citations
- **Multi-format Ingestion** — PDF, DOCX, TXT, MD, URLs, YouTube videos, audio files, and more
- **Knowledge Graph** — Visual map of connected concepts across your documents
- **Auto-tagging** — AI-powered document classification with topic clustering
- **Proactive AI** — Contradiction detection, topic evolution tracking, and email digests
- **Team Collaboration** — Shared vaults, annotations, and real-time collaboration
- **Stripe Subscriptions** — Free, Pro, and Team plans with rate limiting

## Architecture

```
neuravault/
├── backend/          # FastAPI + PostgreSQL/pgvector
│   └── app/
│       ├── api/v1/  # 14 routers, 61 endpoints
│       ├── core/    # Database, rate limiting, config
│       ├── models/  # 10 SQLAlchemy models
│       ├── services/# 12 business logic services
│       └── workers/ # Celery tasks + beat scheduler
├── frontend/         # Next.js 15 + React 19 + Tailwind CSS
│   └── src/
│       ├── app/     # Pages (landing, auth, dashboard, vault)
│       └── components/  # Search, graph, chat, documents
├── docker-compose.yml    # Local development
├── docker-compose.prod.yml  # Production deployment
└── init.sql         # PostgreSQL/pgvector tuning
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 15, React 19, Tailwind CSS, Zustand, TanStack Query |
| Backend | FastAPI, Python 3.12, SQLAlchemy 2.0 |
| Database | PostgreSQL 16 + pgvector (HNSW index) |
| AI | Gemini Embedding 2 (768-dim), Gemini Pro |
| Task Queue | Celery + Redis + Flower |
| Search | pgvector cosine similarity |
| Payments | Stripe |
| Proxy | Caddy (SSL + headers) |

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Node.js 20+
- Python 3.12+
- Google Gemini API key

### 1. Clone & Configure

```bash
git clone https://github.com/yourusername/neuravault.git
cd neuravault

cp .env.example .env
# Edit .env with your API keys:
#   GOOGLE_API_KEY=your_gemini_api_key
#   JWT_SECRET=your_jwt_secret
```

### 2. Run with Docker (Recommended)

```bash
docker-compose up -d
```

Services: API at `http://localhost:8000`, Frontend at `http://localhost:3000`, Flower at `http://localhost:5555`

### 3. Run Locally

**Backend:**
```bash
cd backend
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# In separate terminals:
celery -A app.workers.celery_app worker --loglevel=info
celery -A app.workers.celery_app beat --loglevel=info
```

**Frontend:**
```bash
cd frontend
npm install --legacy-peer-deps
npm run dev
```

### 4. Run Tests

```bash
cd backend
python -m pytest tests/ -v
```

## API

- `POST /api/v1/auth/register` — User registration
- `POST /api/v1/auth/login` — JWT login
- `GET/POST /api/v1/vaults` — Vault CRUD
- `POST /api/v1/documents/upload` — File upload
- `GET /api/v1/search?q=...` — Semantic search
- `POST /api/v1/chat/stream` — RAG streaming chat
- `GET /api/v1/graph` — Knowledge graph
- `GET /api/v1/tags` — Auto-tags
- `POST /api/v1/subscriptions/create-checkout` — Stripe checkout

Full API docs: `http://localhost:8000/docs`

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `GOOGLE_API_KEY` | Gemini API key | Yes |
| `DATABASE_URL` | PostgreSQL connection string | Yes |
| `REDIS_URL` | Redis connection string | Yes |
| `JWT_SECRET` | JWT signing secret | Yes |
| `OPENAI_API_KEY` | OpenAI key (Whisper) | No |
| `STRIPE_SECRET_KEY` | Stripe API key | No |

## Development

- **Backend tests:** `cd backend && python -m pytest tests/`
- **Backend lint:** `ruff check backend/app/`
- **Frontend build:** `cd frontend && npm run build`
- **Migrations:** `cd backend && alembic revision --autogenerate -m "message"`

## License

MIT
