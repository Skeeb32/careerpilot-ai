# CareerPilot AI

A career search workspace for keeping applications, resume feedback, job fit, and interview practice in one place.

## Product

CareerPilot AI includes a responsive dashboard, application tracker, resume review, job match analysis, interview practice, and career coach. Each API is scoped to the authenticated account. AI features use OpenAI when configured and clearly label deterministic local feedback as demo mode otherwise.

## Stack

- React, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Recharts, Lucide
- FastAPI, Pydantic, SQLAlchemy, Alembic, JWT, bcrypt
- PostgreSQL in Docker; SQLite for local tests
- GitHub Actions, Docker Compose

## Run locally

```bash
cp .env.example .env
docker compose up --build
```

Frontend: http://localhost:5173 · API docs: http://localhost:8000/docs

For frontend-only development, run `cd frontend && npm install && npm run dev`. For backend, create a virtualenv, install `backend/requirements.txt`, then run `cd backend && alembic upgrade head && uvicorn app.main:app --reload`.

## Configuration

Set `DATABASE_URL`, `JWT_SECRET`, `OPENAI_API_KEY` and `OPENAI_MODEL` in `.env`. No API key is required for demo mode. Local demo mode is labeled and uses transparent heuristic feedback, not an AI response.

Email/password, Google, and Apple sign-in are available. To enable Google, set `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and register the callback URL from `.env.example` with Google. To enable Apple, set `APPLE_CLIENT_ID`, `APPLE_CLIENT_SECRET` (the Apple client-secret JWT), and register the callback URL with Apple. Keep provider secrets only in the backend environment. The sign-in screen also offers a sample-data demo workspace without an account.

## Testing

```bash
cd backend && python -m pytest
cd frontend && npm install && npm test -- --run
```

## Architecture

See [architecture](docs/architecture.md), [API notes](docs/api.md), and [deployment](docs/deployment.md). The API is versioned under `/api/v1`. PostgreSQL data is relational and user-owned records carry foreign keys. Resume text is stored as user data; uploaded bytes are size and type restricted.

## Security notes

Passwords are hashed, access tokens are signed, endpoints enforce ownership, CORS is configurable, and secrets are read from environment variables. Configure a strong JWT secret and HTTPS before production. Password reset email delivery, managed object storage, and production rate limiting require deployment-specific providers.

## License

MIT
