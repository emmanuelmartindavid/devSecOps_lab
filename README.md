# DevSecOps Pipeline

Pipeline CI/CD con seguridad integrada (DevSecOps) para una API REST construida con **FastAPI**.

## Descripcion

Este proyecto es un laboratorio que demuestra como integrar practicas de seguridad dentro de un pipeline de CI/CD usando **GitHub Actions**. La aplicacion es una API sencilla con dos endpoints, y el pipeline ejecuta automaticamente analisis de calidad de codigo, pruebas, escaneo de seguridad y analisis de vulnerabilidades en la imagen Docker.

## Aplicacion

La API esta construida con **FastAPI** y expone los siguientes endpoints:

| Endpoint | Descripcion |
|----------|-------------|
| `GET /` | Retorna el estado del pipeline |
| `GET /health` | Health check de la aplicacion |

## Pipeline CI/CD

El pipeline se ejecuta en cada push o pull request a la rama `main` y consta de 4 etapas:

```
[Lint] -> [Test] -> [SAST] -> [Docker Build & Scan]
```

### 1. Lint (`ruff`)
Analiza el codigo en busca de errores de estilo y buenas practicas usando **Ruff**.

### 2. Test (`pytest`)
Ejecuta las pruebas unitarias con **pytest** para verificar que los endpoints funcionen correctamente.

### 3. SAST (`bandit`)
Realiza un analisis estatico de seguridad con **Bandit** para detectar vulnerabilidades en el codigo Python. Genera un reporte que se sube como artifact.

### 4. Docker Build & Scan (`trivy`)
Construye la imagen Docker usando un **multi-stage build** (para reducir el tamano y la superficie de ataque) y luego escanea la imagen con **Trivy** en busca de vulnerabilidades criticas y altas. Si encuentra alguna, el pipeline falla.

## Estructura del proyecto

```
devsecops-pipeline/
├── .github/
│   └── workflows/
│       └── devsecops-ci.yml    # Pipeline de CI/CD
├── app/
│   ├── main.py                 # API FastAPI
│   └── test_main.py            # Pruebas unitarias
├── Dockerfile                  # Imagen Docker multi-stage
├── requirements.txt            # Dependencias Python
└── README.md
```

## Herramientas utilizadas

| Herramienta | Proposito |
|-------------|-----------|
| FastAPI | Framework web para la API |
| Ruff | Linter y formateador de codigo |
| pytest | Framework de pruebas |
| Bandit | Analisis estatico de seguridad (SAST) |
| Trivy | Escaneo de vulnerabilidades en contenedores |
| Docker | Contenerizacion con multi-stage build |

## Como ejecutar localmente

```bash
# Instalar dependencias
pip install -r requirements.txt

# Ejecutar la API
uvicorn app.main:app --host 0.0.0.0 --port 8000

# Ejecutar pruebas
pytest app/test_main.py -v

# Construir imagen Docker
docker build -t devsecops-lab .

# Ejecutar contenedor
docker run -p 8000:8000 devsecops-lab
```

## Seguridad

- El Dockerfile usa un **multi-stage build** para minimizar dependencias
- Se ejecuta la API con un **usuario no root** (`appuser`)
- Las dependencias estan **pinned** con versiones especificas para evitar vulnerabilidades
- El pipeline falla si se detectan vulnerabilidades CRITICAL o HIGH en la imagen Docker

## SecureOps persistence (phase 2)

Local PostgreSQL demo: set `POSTGRES_PASSWORD` and `DATABASE_URL` in your shell (URL format: `postgresql+psycopg://secureops:<url-encoded-password>@db:5432/secureops`), then run `docker compose up --build`. Compose applies Alembic migrations before starting the API. For local development without Compose, SQLite is the default; run `alembic upgrade head`. Run `pytest app/ -v` for regression and SQLite migration tests. PostgreSQL integration verification is still required.  See [roadmap](docs/roadmap.md).

## Authentication (phase 3)

Generate a random signing secret with `python -c "import secrets; print(secrets.token_hex(32))"` and set `SECUREOPS_JWT_SECRET` in your environment. Apply migrations, then run `python -m app.create_user admin --role admin` (or prefix with `docker compose exec api` for Compose). Passwords are entered interactively. POST JSON username and password to /auth/login, then send the access token as an Authorization Bearer header to /auth/me or /auth/admin. Tokens expire after 30 minutes. No public registration is enabled.

## Incident management (phase 4)

Authenticated users can list and read incidents and audit events. Admins and analysts can create incidents, assign or unassign eligible users and transition open incidents to investigating, then resolved. Only admins can reopen resolved incidents. Severity values: low, medium, high, critical. List endpoints support limit and offset; incident listing also supports status and severity filters. Audit events are written in the same transaction as changes. See /docs for request schemas. PostgreSQL concurrency validation remains pending.

## Webhook integration (phase 5)

Set SECUREOPS_WEBHOOK_SECRET to an independently generated random secret of at least 32 characters. POST JSON containing event_key, title, severity and optional description to /webhooks/alerts. Supply X-Timestamp (Unix seconds) and X-Signature (lowercase hexadecimal HMAC-SHA256 over timestamp + "." + exact request body bytes). The timestamp must be within five minutes of server time. Retries must preserve the exact body and event key, but may use a fresh timestamp and signature. Accepted events return HTTP 202; conflicting reuse returns 409. The Compose worker polls every two seconds, creates incidents transactionally and marks events failed after three processing attempts. Without Compose, run python -m app.worker separately after migrations. Use PostgreSQL for concurrent workers; SQLite is intended for single-worker local tests. External events are linked to incidents through webhook_events; user audit events are not generated for machine-originated alerts. Failed-event replay and PostgreSQL concurrency tests remain future work.

## Security hardening (phase 6)

CI audits runtime dependencies, scans repository secrets and container vulnerabilities, publishes a CycloneDX SBOM, and tests concurrent workers against a disposable PostgreSQL database. API and worker containers use read-only filesystems, limited temporary storage, dropped capabilities and no-new-privileges. Login requests are limited to 10 per minute per client IP and webhook requests to 120 per minute. Limits are process-local, use bounded memory, and reset on restart; deploy a shared gateway limiter for multiple replicas. Configure trusted proxy handling explicitly before exposing the API. The PostgreSQL integration test must only target a dedicated disposable database because it downgrades migrations to base.

## Local observability

Set GRAFANA_ADMIN_PASSWORD to a strong unique password before running `docker compose --profile monitoring up --build`. Grafana is available at http://localhost:3000 and Prometheus at http://localhost:9090. The SecureOps dashboard is provisioned automatically. `/ready` checks database connectivity; `/metrics` exposes process-local HTTP metrics and database-backed webhook counts. Request logs include generated correlation IDs without request bodies or credentials. Keep metrics and monitoring interfaces private; the Compose ports bind to loopback. Multi-replica aggregation and monitoring-stack image audits are not covered by the current API CI.
