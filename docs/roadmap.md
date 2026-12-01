# SecureOps roadmap

SecureOps evolves the existing DevSecOps lab into a modular incident management API. All demo data must be synthetic. No paid infrastructure is required for local development.

## Baseline

Two public endpoints, two smoke tests, Ruff, pytest, Bandit and Trivy. Runtime and development dependencies are currently mixed and version ranges are not a lockfile.

## Delivery phases

0. Document scope and baseline.
1. Application factory, typed configuration, modular routes and compatibility tests.
2. PostgreSQL, SQLAlchemy and Alembic migrations.
3. Authentication and role-based authorization.
4. Incident lifecycle, audit history and validation.
5. Authenticated webhooks, idempotency and asynchronous processing.
6. Dependency locking, secret scanning, SBOM and container hardening.
7. Structured logs, metrics and readiness checks.
8. React/TypeScript dashboard.
9. Integration tests, demo and portfolio case study.

## Acceptance rules

Keep existing endpoints compatible, require CI checks before merge, document security boundaries and use synthetic fixtures. Do not claim production readiness or introduce distributed services without a demonstrated need. Authentication and persistence are intentionally deferred to later phases.
