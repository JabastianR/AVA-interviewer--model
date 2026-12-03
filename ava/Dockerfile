FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir pypdf
COPY . .
# DATA_DIR holds usage.json / feedback.jsonl / avatar.json -> mounted as a named volume by docker-compose
ENV HOST=0.0.0.0 PORT=8000 DATA_DIR=/data
RUN mkdir -p /data
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health', timeout=4)"
CMD ["python", "server.py"]
