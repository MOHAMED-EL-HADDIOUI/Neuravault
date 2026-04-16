# AGENTS.md

This file provides guidance to agents when working with code in this repository.

## Non-Obvious Build Commands

### Frontend
```bash
cd neuravault/frontend
npm install --legacy-peer-deps  # Required due to React 19 peer deps
npm run test path/to/test.ts --run  # Single test file
```

### Backend
```bash
cd neuravault/backend
pytest asyncio_mode = auto  # Already configured in pytest.ini
ruff check app/  # Linter for Python
pip install python-magic  # Required for file type detection
```

## Non-Obvious Patterns

### Embedding Service (Dual SDK Support)
The embedding service (`app/services/embedding.py`) auto-detects and supports **both** Google SDKs:
- Legacy: `google-generativeai`
- New: `google.genai`

Either package works; the service detects which is installed. **Do not add both to requirements.txt.**

### Embedding Dimensions (768)
All embeddings use **768 dimensions** (`text-embedding-004`). This is configured in `EMBEDDING_DIMENSION`. Mismatch causes pgvector index errors.

### pgvector Search
- Uses cosine similarity with `<=>` operator
- Results filtered at **0.5 similarity threshold** minimum
- HNSW index configured in `init.sql`

### Chunking Parameters
Sentence-aware sliding window: **512 tokens**, **50% overlap** (configured in `chunking.py`).

### JWT Authentication
Token stored in **HttpOnly cookies** (not localStorage). API client uses `credentials: 'include'` for all requests. Use `getAuthHeaders()` from `lib/api.ts`.

### Celery Workers
Document ingestion runs async via Celery. Ensure Redis is running or embeddings fail silently.

## Architecture Notes

- `neuravault/` subdirectory contains all app code
- 20 API routers in `app/api/v1/` (auth, vaults, documents, search, chat, graph, tags, etc.)
- JWT auth with role-based vault access via `require_vault_access()` in `deps.py`

## Security Hardening (Implemented)

### Authentication Security
- JWT tokens stored in **HttpOnly cookies** (XSS resistant)
- CSRF tokens for state-changing operations
- Rate limiting on auth endpoints (5 attempts/5 min)
- Secure cookie settings (SameSite, Secure flag in production)

### SSRF Protection
- URL validation in `app/core/security.py` prevents requests to:
  - Private IP ranges (10.x, 172.16.x, 192.168.x)
  - Localhost and link-local addresses
  - Cloud metadata endpoints (169.254.169.254)
- Used in `ingestion.py`, `webclip.py`, and `documents.py`

### SQL Injection Prevention
- All search queries use parameterized SQL in `search.py`
- Whitelist validation for source_type filters
- Date format validation for date filters

### Prompt Injection Protection
- User input sanitized in `app/core/security.py`
- Prompt injection patterns detected and redacted in `prompts.py`
- Clear instruction separation in RAG prompts

### Security Headers
- `SecurityHeadersMiddleware` in `app/core/security_headers.py` adds:
  - X-Frame-Options: DENY
  - X-Content-Type-Options: nosniff
  - Content-Security-Policy
  - Referrer-Policy
  - Permissions-Policy
  - HSTS (production only)

### File Upload Security
- MIME type validation using `python-magic` (magic bytes)
- File size limits (50MB max)
- Safe filename generation (hash-based)
- Path traversal prevention

### Configuration Hardening
- DEBUG mode cannot be True in production (`config.py`)
- JWT secret minimum length enforced (32 chars)
- Environment-specific CORS origins

### Exception Handling
- Global exception handler prevents information disclosure
- Debug mode only shows tracebacks when `DEBUG=True`
- Production returns generic error messages
