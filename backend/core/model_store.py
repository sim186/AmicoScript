"""The speech models this app has downloaded, and deleting them to free space.

Every model the app runs is downloaded by huggingface_hub into the shared
Hugging Face cache (``~/.cache/huggingface/hub`` unless HF_HOME or
HF_HUB_CACHE says otherwise). Other programs keep their models there too, so
only the repositories this app itself downloads are listed or deleted here.

A deleted model is downloaded again the next time a transcription needs it.
"""
from __future__ import annotations

import gc
from dataclasses import asdict, dataclass

import state
from core import asr_parakeet
from core.diarization import DIARIZATION_MODEL
from core.job_status import ACTIVE

WHISPER_REPO_PREFIX = "Systran/faster-whisper-"
PYANNOTE_REPO_PREFIX = "pyannote/"


class ModelInUse(RuntimeError):
    """A queued or running job needs this model."""


class UnknownModel(LookupError):
    """Not a model this app downloads, or not on disk."""


@dataclass
class StoredModel:
    repo_id: str
    #: The id the app uses for it ("small", "parakeet-tdt-0.6b-v3"), or the
    #: repo id for supporting models such as pyannote's.
    model_id: str
    #: "transcription" or "speaker-labels".
    kind: str
    size_bytes: int
    last_used: float | None
    loaded: bool

    def to_dict(self) -> dict:
        return asdict(self)


def _classify(repo_id: str) -> tuple[str, str] | None:
    """(model_id, kind) for a repo this app downloads, else None."""
    if repo_id.startswith(WHISPER_REPO_PREFIX):
        return repo_id.removeprefix(WHISPER_REPO_PREFIX), "transcription"
    for model_id, parakeet_repo in asr_parakeet.PARAKEET_MODELS.items():
        if repo_id == parakeet_repo:
            return model_id, "transcription"
    if repo_id.startswith(PYANNOTE_REPO_PREFIX):
        return repo_id, "speaker-labels"
    return None


def _cached_repos() -> list:
    from huggingface_hub import scan_cache_dir

    try:
        info = scan_cache_dir()
    except Exception:  # no cache directory yet: nothing downloaded
        return []
    return [r for r in info.repos if r.repo_type == "model" and _classify(r.repo_id)]


def list_models() -> list[StoredModel]:
    """This app's models on disk, largest first."""
    loaded_id = state._cached_model_name
    models = []
    for repo in _cached_repos():
        model_id, kind = _classify(repo.repo_id)
        models.append(StoredModel(
            repo_id=repo.repo_id,
            model_id=model_id,
            kind=kind,
            size_bytes=repo.size_on_disk,
            last_used=repo.last_accessed,
            loaded=(
                (kind == "transcription" and model_id == loaded_id)
                or (repo.repo_id == DIARIZATION_MODEL and state._cached_diarization is not None)
            ),
        ))
    return sorted(models, key=lambda m: m.size_bytes, reverse=True)


def _needed_by_active_job(model_id: str, kind: str) -> bool:
    for job in list(state.jobs.values()):
        if job.get("status") not in ACTIVE:
            continue
        opts = job.get("options") or {}
        if kind == "transcription" and opts.get("model") == model_id:
            return True
        if kind == "speaker-labels" and opts.get("diarize"):
            return True
    return False


def delete_model(repo_id: str) -> int:
    """Delete one of this app's models from disk. Returns the bytes freed."""
    classified = _classify(repo_id)
    repo = next((r for r in _cached_repos() if r.repo_id == repo_id), None)
    if classified is None or repo is None:
        raise UnknownModel(repo_id)
    model_id, kind = classified

    if _needed_by_active_job(model_id, kind):
        raise ModelInUse(f"{model_id} is needed by a transcription that is queued or running")

    # Release the copy in memory too, so the next job loads it fresh rather
    # than running from files that are gone.
    if kind == "transcription":
        with state._model_lock:
            if state._cached_model_name == model_id:
                state._cached_model = None
                state._cached_model_name = None
                state._cached_model_key = None
    elif repo_id == DIARIZATION_MODEL:
        with state._diarization_lock:
            state._cached_diarization = None
            state._cached_diarization_key = None
    gc.collect()

    from huggingface_hub import scan_cache_dir

    hashes = [rev.commit_hash for rev in repo.revisions]
    scan_cache_dir().delete_revisions(*hashes).execute()
    return repo.size_on_disk
