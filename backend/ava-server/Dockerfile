# Build context = repository root (see docker-compose.yml).
# Ava's server (backend/ava-server) serves her page (frontend/ava-ui) from the same folder, so both are copied into /app.
FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir pypdf
COPY backend/ava-server/ /app/
COPY frontend/ava-ui/index.html frontend/ava-ui/app.js /app/
# DATA_DIR holds usage.json / feedback.jsonl / avatar.json -> a named volume in docker-compose
ENV HOST=0.0.0.0 PORT=8000 DATA_DIR=/data
RUN mkdir -p /data && rm -f /app/Dockerfile /app/README-original-ava.txt
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health', timeout=4)"
CMD ["python", "server.py"]
