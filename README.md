# SecureOps — incident response workspace

[![DevSecOps Pipeline](https://github.com/emmanuelmartindavid/devSecOps_lab/actions/workflows/devsecops-ci.yml/badge.svg?branch=main)](https://github.com/emmanuelmartindavid/devSecOps_lab/actions/workflows/devsecops-ci.yml)
[![Dashboard CI](https://github.com/emmanuelmartindavid/devSecOps_lab/actions/workflows/dashboard-ci.yml/badge.svg?branch=main)](https://github.com/emmanuelmartindavid/devSecOps_lab/actions/workflows/dashboard-ci.yml)

A portfolio lab evolving a minimal DevSecOps pipeline into an incident-management platform. It demonstrates backend engineering, secure integrations, asynchronous processing, observability and a typed frontend. Runs locally with synthetic data and no paid services.

## Architecture

```mermaid
flowchart LR
    UI[React / TypeScript] --> API[FastAPI]
    Alert[External alert] -->|Signed webhook| API
    API --> DB[(PostgreSQL)]
    Worker[Background worker] --> DB
    Prom[Prometheus] -->|Scrape metrics| API
    Grafana --> Prom
```

- FastAPI modular application, SQLAlchemy and Alembic migrations.
- PostgreSQL durable incident and webhook queues; SQLite for local tests.
- Argon2 password hashing, expiring JWTs and server-side role authorization.
- Incident lifecycle, assignment and transactional audit history.
- HMAC-authenticated webhooks, idempotency and bounded retries.
- Prometheus metrics, Grafana dashboard, structured request logs and correlation IDs.
- React/TypeScript dashboard with memory-only session tokens.

## Quick start

Install Docker with Compose and OpenSSL. Node.js is only needed for frontend development. From the repository root, in a POSIX shell:

```sh
export POSTGRES_PASSWORD=$(openssl rand -hex 32)
export SECUREOPS_JWT_SECRET=$(openssl rand -hex 32)
export SECUREOPS_WEBHOOK_SECRET=$(openssl rand -hex 32)
export GRAFANA_ADMIN_PASSWORD=$(openssl rand -hex 32)
export DATABASE_URL="postgresql+psycopg://secureops:${POSTGRES_PASSWORD}@db:5432/secureops"
docker compose --profile monitoring up --build --wait
docker compose exec api python -m app.create_user admin --role admin
```

Use a unique interactive password. Preserve the environment secrets securely if reusing the database volume; generating a new PostgreSQL password does not change an initialized database's password.

The built dashboard starts with the Compose stack; no separate Node.js process is necessary.

| Interface | Local URL |
|---|---|
| Incident workspace | http://127.0.0.1:5173 |
| OpenAPI documentation | http://127.0.0.1:8000/docs |
| Prometheus | http://127.0.0.1:9090 |
| Grafana | http://127.0.0.1:3000 |

Sign into the workspace, create a synthetic incident, assign it to an eligible user ID, transition it to investigating and resolved, and inspect its audit history. Grafana uses admin and the configured monitoring password. Stop with `docker compose --profile monitoring down`; adding `-v` destroys local data.

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health, /ready | Liveness and database readiness |
| POST | /auth/login | Obtain short-lived JWT |
| GET | /auth/me | Current user |
| GET, POST | /incidents | Browse or create incidents |
| GET | /incidents/{id} | Incident details |
| PATCH | /incidents/{id}/status | Authorized transition |
| PATCH | /incidents/{id}/assignee | Assignment |
| GET | /incidents/{id}/events | Audit history |
| POST | /webhooks/alerts | Signed machine alerts |
| GET | /metrics | Private Prometheus scrape |

Roles: viewer (read), analyst (create, assign, progress), admin (also reopen resolved incidents). The backend enforces all permissions.

## Quality and security

The GitHub Actions pipeline checks Ruff, pytest, Bandit, PostgreSQL migrations and concurrent workers, runtime dependency advisories, repository secrets, Docker build and Trivy HIGH/CRITICAL findings. It produces a CycloneDX SBOM and verifies the complete monitoring stack with disposable credentials and volumes. Dashboard CI installs from the npm lockfile, compiles TypeScript/Vite, audits npm dependencies and scans the frontend container.

For backend development: install requirements.txt in a virtual environment, run `alembic upgrade head`, and use `pytest app/ -v`. PostgreSQL integration tests require a dedicated disposable database because migrations are downgraded to base.

## Webhook contract

Send JSON with event_key, title, severity and optional description. Set X-Timestamp to Unix seconds and X-Signature to lowercase hexadecimal HMAC-SHA256 of timestamp + "." + exact request body bytes. The timestamp must be within five minutes. Identical retries return the original event ID; conflicting reuse returns 409. The worker processes events transactionally and marks persistent failures after three attempts.

## Deployment boundaries

This is a local portfolio project, not a production security service. API and worker containers are non-root with read-only filesystems, dropped capabilities and no-new-privileges. Login and webhook rate limits are per process. Keep API metrics and monitoring ports private. Use TLS, a properly configured gateway, shared rate limiting, secret management and backup procedures for real deployments. Monitoring images are not covered by the API image audit. The frontend uses an unprivileged Nginx container and a same-origin API proxy; the npm lockfile pins the frontend dependency graph. The API rate limiter sees proxy traffic as a shared client unless trusted proxy handling is configured. Python dependency locking, production deployment hardening and failed-webhook replay remain follow-up work. Never use real incident or customer data in the demo.

For synthetic fixtures and a walkthrough, see [demo guide](docs/demo.md). Browser CI runs the incident lifecycle against Chromium and publishes a screenshot artifact.

See [roadmap](docs/roadmap.md) and [frontend documentation](frontend/README.md).
