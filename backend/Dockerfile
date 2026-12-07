# Backend image for the scale profile: the API and the queue workers use this same
# image and differ only in the command they run (see docker-compose.scale.yml).
#
# Build from the repository root:
#   docker build -f backend/Dockerfile -t adaptiverag-backend:scale .

FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Run as a normal user, not root.
RUN useradd --create-home --uid 10001 appuser

# /srv/backend plays the role of the backend/ folder: the app resolves its
# storage paths relative to it (storage/..., data/...).
WORKDIR /srv/backend

# Packages first, so editing app code does not reinstall them.
COPY backend/requirements/container.txt /tmp/container.txt
RUN pip install -r /tmp/container.txt && rm /tmp/container.txt

COPY backend/app ./app
# The seed script expects to sit next to the backend/ folder (see its sys.path setup).
COPY scripts/seed_admin_user.py /srv/scripts/seed_admin_user.py

# Folders the app writes to or expects. Compose mounts volumes over some of them.
RUN mkdir -p storage/sqlite storage/media storage/chroma_financial_db storage/debug_logs data/rag_data \
    && chown -R appuser:appuser /srv

USER appuser

EXPOSE 8000

# Default command runs the API. Workers override it with: python -m app.scaling.worker
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]