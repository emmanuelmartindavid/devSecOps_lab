FROM python:3.11-alpine AS builder
WORKDIR /build
RUN apk upgrade --no-cache
COPY requirements-runtime.txt .
RUN python -m pip install --no-cache-dir --upgrade pip && \
    python -m pip install --no-cache-dir --target=/opt/deps -r requirements-runtime.txt

FROM alpine:3.23
RUN apk add --no-cache python3 && apk upgrade --no-cache
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
# Use the same Python ABI as the builder by copying its interpreter and standard library.
COPY --from=builder /usr/local/bin/python3.11 /usr/local/bin/python3.11
COPY --from=builder /usr/local/lib/libpython3.11.so* /usr/local/lib/
COPY --from=builder /usr/local/lib/python3.11 /usr/local/lib/python3.11
RUN rm -rf /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/ensurepip
COPY --from=builder /opt/deps /opt/deps
ENV PYTHONPATH=/opt/deps PATH="/opt/deps/bin:$PATH"
RUN ln -sf /usr/local/bin/python3.11 /usr/local/bin/python && \
    ln -sf /usr/local/bin/python3.11 /usr/local/bin/python3 && \
    python -c "import fastapi, sqlalchemy, psycopg, alembic, ssl, sqlite3"
COPY app ./app
COPY migrations ./migrations
COPY alembic.ini ./alembic.ini
RUN addgroup -S appuser && adduser -S -G appuser appuser && chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
