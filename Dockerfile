# CSM Copilot web app (Streamlit), as served at csmcopilot.online.
# Runs in hosted mode: visitors bring their own API key, held only in their session.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    CSM_COPILOT_HOSTED=1

WORKDIR /app

# Dependencies first, so code-only changes reuse this layer and deploys stay fast.
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY .streamlit .streamlit
COPY csm_copilot csm_copilot
COPY data data
COPY app.py .

RUN useradd --create-home --uid 10001 app
USER app

EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=4)"

CMD ["streamlit", "run", "app.py", \
     "--server.port=8501", "--server.address=0.0.0.0", \
     "--server.headless=true", "--server.fileWatcherType=none"]
