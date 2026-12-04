# syntax=docker/dockerfile:1

FROM node:22-slim AS frontend-build
WORKDIR /web
COPY web/package.json web/package-lock.json web/.npmrc ./
RUN --mount=type=cache,id=amicoscript-npm,target=/root/.npm npm ci
COPY web/ ./
RUN npm run build

FROM python:3.11-slim

WORKDIR /app

# ffmpeg: required by faster-whisper to decode mp3/m4a/ogg/flac
# libsndfile1: required by pyannote.audio
# libavcodec-dev, libavformat-dev, libavutil-dev: shared libs for torchcodec
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libsndfile1 \
    libavcodec-dev \
    libavformat-dev \
    libavutil-dev \
    && rm -rf /var/lib/apt/lists/*

# Install CPU-only PyTorch from the official CPU index
# to avoid pulling CUDA-linked wheels (libnppicc, libnvrtc etc.)
# torchcodec arrives as a pyannote dependency but its C extension is mocked at
# runtime in main.py (no CPU aarch64 wheel exists).
RUN --mount=type=cache,id=amicoscript-pip-cpu,target=/root/.cache/pip \
    pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu

COPY backend/requirements.txt /tmp/requirements.txt
RUN --mount=type=cache,id=amicoscript-pip-cpu,target=/root/.cache/pip \
    pip install -r /tmp/requirements.txt

# The diarization stack, installed here rather than downloaded on first use as
# the packaged app does: a container should carry everything it needs, and
# anything written to the cache directory is gone on the next `docker run`.
COPY backend/requirements-diarization.txt /tmp/requirements-diarization.txt
RUN --mount=type=cache,id=amicoscript-pip-cpu,target=/root/.cache/pip \
    pip install -r /tmp/requirements-diarization.txt

# Temp staging area for uploaded files before they are moved to STORAGE_ROOT.
RUN mkdir -p backend/uploads

# Keep each copy independent so a source edit only replaces its own layer.
# Preserve backend/ as a subdirectory so it remains importable as 'backend'.
COPY --link backend/ backend/
COPY --link --from=frontend-build /frontend/ frontend/
COPY --link scripts/ scripts/
COPY --link VERSION /app/VERSION

# Make every module inside backend/ importable by its short name (state, pipeline,
# etc.) exactly as run.py does by inserting backend/ into sys.path.
# /app is WORKDIR so 'from backend import X' also resolves via namespace package.
ENV PYTHONPATH=/app/backend

EXPOSE 8002

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8002"]
