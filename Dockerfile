# CSM Copilot as served at csmcopilot.online: the React app and the JSON/chat API
# in one FastAPI process. Runs in hosted mode: visitors bring their own API key,
# sent with each chat request and never stored.

# 1. Build the web app.
FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
RUN npm run build

# 2. The Python service, serving the built app from /app/web/dist.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    CSM_COPILOT_HOSTED=1 \
    CSM_COPILOT_STATIC_DIR=/app/web/dist

WORKDIR /app

# Dependencies first, so code-only changes reuse this layer and deploys stay fast.
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY csm_copilot csm_copilot
COPY data data
COPY --from=web /web/dist web/dist

RUN useradd --create-home --uid 10001 app
USER app

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4)"

CMD ["uvicorn", "csm_copilot.api:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
