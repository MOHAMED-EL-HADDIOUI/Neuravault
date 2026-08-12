# Repository Guidelines

## Project Structure & Module Organization
Application code lives under `neuravault/`. The backend is in `neuravault/backend/app` with routers in `api/v1`, shared runtime code in `core`, models in `models`, services in `services`, and Celery jobs in `workers`. Backend tests live in `neuravault/backend/tests`. The Next.js app is in `neuravault/frontend/src`, with route folders in `src/app`, UI in `src/components`, hooks in `src/hooks`, and test helpers in `src/test`. End-to-end tests live in `neuravault/frontend/e2e`. Infra files sit at the repo root: `docker-compose*.yml`, `k8s/`, `monitoring/`, `scripts/`, `docs/`, and load tests in `tests/load/`.

## Build, Test, and Development Commands
Use `docker-compose up -d` from the repo root for the full stack. For backend-only work: `cd neuravault/backend && pip install -r requirements.txt && alembic upgrade head && uvicorn app.main:app --reload --port 5000`. Start workers with `celery -A app.workers.celery_app worker --loglevel=info` and `celery -A app.workers.celery_app beat --loglevel=info`. For frontend work: `cd neuravault/frontend && npm ci --legacy-peer-deps && npm run dev`. Quality checks: `npm run lint`, `npm run build`, `npm run test -- --run`, `npm run test:e2e`, and `cd neuravault/backend && pytest`.

## Coding Style & Naming Conventions
Python uses 4-space indentation, snake_case modules, and `test_*.py` naming. Keep FastAPI concerns in the existing backend layers instead of mixing routers, models, and services. Frontend code is TypeScript with `strict` mode enabled; use the `@/` alias, PascalCase for React components such as `AppHeader.tsx`, and colocated `*.test.tsx` or `*.spec.tsx` files. Lint frontend changes with ESLint (`next/core-web-vitals`); use `ruff check neuravault/backend/app` when touching backend Python.

## Testing Guidelines
Backend tests use Pytest with coverage reporting and a local fail-under threshold of `70%` in `neuravault/backend/pytest.ini`. Frontend unit tests use Vitest and match `src/**/*.{test,spec}.{js,jsx,ts,tsx}`. Browser flows use Playwright in `neuravault/frontend/e2e`; run them for auth, dashboard, vault, or upload changes. Use `tests/load/*.js` for performance-oriented work.

## Commit & Pull Request Guidelines
History is sparse but uses short, imperative subjects and conventional prefixes when relevant, for example `chore: clean up and organize project`. Keep commits focused and scoped to one concern. PRs should include a concise summary, linked issue or task, migration or env-var notes, screenshots for UI changes, and the exact verification commands you ran.

## Security & Configuration Tips
Copy `.env.example` before running locally and never commit populated `.env` files. This repo relies on secrets such as `POSTGRES_PASSWORD`, `REDIS_PASSWORD`, `JWT_SECRET`, `GOOGLE_API_KEY`, and MinIO or monitoring credentials; Docker Compose fails fast when required values are missing.
