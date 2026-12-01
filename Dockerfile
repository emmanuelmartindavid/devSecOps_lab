FROM python:3.11-alpine AS builder

WORKDIR /build
RUN apk upgrade --no-cache
COPY requirements.txt .
RUN python -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir --upgrade pip setuptools && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

FROM python:3.11-alpine
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/opt/venv/bin:$PATH"
WORKDIR /app
RUN apk upgrade --no-cache && python -m pip install --no-cache-dir --upgrade setuptools && rm -rf /usr/local/lib/python3.11/ensurepip
COPY --from=builder /opt/venv /opt/venv
COPY . .
RUN addgroup -S appuser && adduser -S -G appuser appuser && chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
