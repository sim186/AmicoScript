"""Version and release metadata endpoints."""

from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from core import asr_parakeet, model_store
from settings import get_whisper_settings, save_whisper_settings

# The one list of transcription models: the web UI reads it from /api/models.
MODELS_META = [
    {"id": "tiny", "name": "Tiny", "params": "~39M", "ram": "~1 GB", "speed": 5, "accuracy": 1, "engine": "faster-whisper", "note": "Fastest · lowest accuracy"},
    {"id": "base", "name": "Base", "params": "~74M", "ram": "~1 GB", "speed": 4, "accuracy": 2, "engine": "faster-whisper", "note": "Fast"},
    {"id": "small", "name": "Small", "params": "~244M", "ram": "~2 GB", "speed": 3, "accuracy": 3, "engine": "faster-whisper", "note": "Balanced"},
    {"id": "medium", "name": "Medium", "params": "~769M", "ram": "~5 GB", "speed": 2, "accuracy": 4, "engine": "faster-whisper", "note": "High accuracy"},
    {"id": "large-v2", "name": "Large v2", "params": "~1.5B", "ram": "~10 GB", "speed": 1, "accuracy": 5, "engine": "faster-whisper", "note": "Best accuracy"},
    {"id": "large-v3", "name": "Large v3", "params": "~1.5B", "ram": "~10 GB", "speed": 1, "accuracy": 5, "engine": "faster-whisper", "note": "Best accuracy+"},
]

# Offered only where they can run: Apple Silicon with the parakeet extra installed.
PARAKEET_MODELS_META = [
    {"id": "parakeet-tdt-0.6b-v3", "name": "Parakeet v3", "params": "~600M", "ram": "~2 GB", "speed": 5, "accuracy": 4, "engine": "parakeet-mlx", "note": "Very fast on Apple Silicon · 25 European languages"},
    {"id": "parakeet-tdt-0.6b-v2", "name": "Parakeet v2", "params": "~600M", "ram": "~2 GB", "speed": 5, "accuracy": 4, "engine": "parakeet-mlx", "note": "Very fast on Apple Silicon · English only"},
]


def available_models() -> list:
    if asr_parakeet.unavailable_reason() is None:
        return MODELS_META + PARAKEET_MODELS_META
    return MODELS_META


router = APIRouter()


@router.get("/api/version")
def get_version() -> dict:
    try:
        root = Path(__file__).resolve().parents[3]
        candidate = root / "VERSION"
        ver = candidate.read_text(encoding="utf-8").strip() if candidate.exists() else ""
    except Exception:
        ver = ""
    return {"version": ver}


@router.get("/api/models")
def get_models() -> list:
    return available_models()


@router.get("/api/models/disk")
def get_models_on_disk() -> dict:
    """The speech models this app has downloaded, with their size on disk."""
    models = [m.to_dict() for m in model_store.list_models()]
    return {"models": models, "total_bytes": sum(m["size_bytes"] for m in models)}


@router.delete("/api/models/disk/{repo_id:path}")
def delete_model_on_disk(repo_id: str) -> dict:
    """Delete a downloaded model. It is downloaded again when next needed."""
    try:
        freed = model_store.delete_model(repo_id)
    except model_store.UnknownModel:
        raise HTTPException(status_code=404, detail=f"{repo_id} is not a downloaded AmicoScript model")
    except model_store.ModelInUse as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return {"ok": True, "repo_id": repo_id, "freed_bytes": freed}


@router.get("/api/whisper/models")
def get_whisper_models() -> dict:
    ws = get_whisper_settings()
    return {"models": available_models(), "default": ws["whisper_model"]}


class WhisperModelPayload(BaseModel):
    model: str


@router.post("/api/whisper/models")
async def set_whisper_model(payload: WhisperModelPayload) -> dict:
    ws = get_whisper_settings()
    save_whisper_settings(payload.model, ws["whisper_device"], ws["whisper_compute"])
    return {"ok": True, "model": payload.model}


@router.get("/api/latest-release")
def api_latest_release(request: Request) -> dict:
    info = getattr(request.app.state, "latest_release", {}) or {}
    update = getattr(request.app.state, "update_available", False)
    local = getattr(request.app.state, "local_version", "") or ""
    if not str(local).strip():
        update = False
    return {"latest": info, "update_available": bool(update), "local_version": local}
