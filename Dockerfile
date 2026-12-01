FROM python:3.11-slim-bookworm AS builder

WORKDIR /build

RUN pip install --no-cache-dir --upgrade pip setuptools wheel==0.46.2 jaraco.context==6.1.0

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN pip install --no-cache-dir --upgrade pip setuptools wheel==0.46.2 jaraco.context==6.1.0

COPY --from=builder /install /usr/local

# Upgrade packaging tools after copying dependencies to avoid restoring old versions.
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/* && \
    python -m pip install --no-cache-dir --upgrade 'setuptools>=78.1.1' && \
    python -m ensurepip --version && \
    find /usr/local/lib/python3.11/ensurepip/_bundled -name 'setuptools-*.whl' -delete

COPY . .

RUN useradd --create-home appuser && \
    chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
