# Architecture

The browser app calls a versioned FastAPI service. JWT bearer tokens identify users. SQLAlchemy models persist users, resumes, and applications; every user-owned query includes the current user ID. PostgreSQL is used by Compose, while SQLite makes isolated tests easy. Resume analyses run through OpenAI when configured, with deterministic and explicitly labeled demo results when it is not.

```mermaid
flowchart LR
  Browser[React + TypeScript] -->|HTTPS /api/v1| API[FastAPI]
  API --> DB[(PostgreSQL)]
  API --> AI[OpenAI API optional]
```
