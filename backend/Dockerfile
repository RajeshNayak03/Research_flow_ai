# Backend API + RAG engine. Build from the repo root: docker build -f backend/Dockerfile .
FROM python:3.12-slim
# CPU PyTorch by default (the CUDA wheels are ~2.5 GB more). See docker-compose.yml for the GPU note.
ARG TORCH_INDEX=https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir torch --index-url ${TORCH_INDEX}
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY ai_engine ai_engine
COPY llm_gateway llm_gateway
COPY external_apis external_apis
COPY backend backend
# /data: SQLite, Qdrant index, uploads. /models: Hugging Face cache for the ~3 GB BGE models. Both are volumes.
RUN useradd --create-home app && mkdir -p /data /models && chown app:app /data /models
USER app
ENV DATA_DIR=/data HF_HOME=/models PYTHONUNBUFFERED=1
WORKDIR /app/backend
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=60s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/v1/health/live')"
# One process only: embedded Qdrant locks its folder.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
