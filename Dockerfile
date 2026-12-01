FROM python:3.11-alpine AS builder

WORKDIR /build
RUN apk upgrade --no-cache
COPY requirements.txt .
RUN python -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir --upgrade pip setuptools && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

FROM python:3.11-alpine
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/opt/venv/bin:$PATH"
WORKDIR /app
RUN apk upgrade --no-cache && python -m pip install --no-cache-dir --upgrade pip setuptools && rm -rf /usr/local/lib/python3.11/ensurepip
COPY --from=builder /opt/venv /opt/venv
# Remove embedded bootstrap wheels from virtualenv tooling; runtime does not create venvs.
RUN /opt/venv/bin/python -m pip install --no-cache-dir --upgrade 'setuptools>=78.1.1' && \
    find /opt/venv /usr/local/lib/python3.11 -type f -name 'setuptools-70.3.0*.whl' -print -delete && \
    /opt/venv/bin/python -c "import setuptools; print(setuptools.__version__)"
COPY app ./app
COPY migrations ./migrations
COPY alembic.ini ./alembic.ini
# Verify runtime dependencies without copying CI workspace or tool caches.
RUN python -m pip check && python -c "import fastapi, sqlalchemy, psycopg, alembic" && \
    find / -iname '*setuptools*' -print 2>/dev/null | sort
RUN addgroup -S appuser && adduser -S -G appuser appuser && chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
