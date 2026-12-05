import sys
import types

import pytest

import state
from core import model_store
from core.diarization import DIARIZATION_MODEL


def _repo(repo_id, size, accessed=1000.0, repo_type="model"):
    return types.SimpleNamespace(
        repo_id=repo_id,
        repo_type=repo_type,
        size_on_disk=size,
        last_accessed=accessed,
        revisions=[types.SimpleNamespace(commit_hash=f"{repo_id}@rev")],
    )


class _FakeCache:
    def __init__(self, repos):
        self.repos = repos
        self.deleted = []

    def delete_revisions(self, *hashes):
        cache = self

        class _Strategy:
            def execute(self):
                cache.deleted.extend(hashes)
                cache.repos = [r for r in cache.repos if r.revisions[0].commit_hash not in hashes]

        return _Strategy()


@pytest.fixture
def cache(monkeypatch):
    fake = _FakeCache([
        _repo("Systran/faster-whisper-small", 480_000_000),
        _repo("mlx-community/parakeet-tdt-0.6b-v3", 2_500_000_000),
        _repo(DIARIZATION_MODEL, 30_000_000),
        # Someone else's models in the shared cache: never listed or deleted.
        _repo("handy-computer/parakeet-unified-en-0.6b-gguf", 700_000_000),
        _repo("mlx-community/Llama-3-8B", 5_000_000_000),
        _repo("Systran/faster-whisper-tiny", 75_000_000, repo_type="dataset"),
    ])
    monkeypatch.setitem(sys.modules, "huggingface_hub", types.SimpleNamespace(scan_cache_dir=lambda: fake))
    monkeypatch.setattr(state, "jobs", {})
    monkeypatch.setattr(state, "_cached_model", None)
    monkeypatch.setattr(state, "_cached_model_name", None)
    monkeypatch.setattr(state, "_cached_model_key", None)
    monkeypatch.setattr(state, "_cached_diarization", None)
    return fake


def test_lists_only_this_apps_models_largest_first(cache):
    models = model_store.list_models()
    assert [(m.model_id, m.kind) for m in models] == [
        ("parakeet-tdt-0.6b-v3", "transcription"),
        ("small", "transcription"),
        (DIARIZATION_MODEL, "speaker-labels"),
    ]


def test_marks_the_model_in_memory(cache):
    state._cached_model_name = "small"
    loaded = {m.model_id: m.loaded for m in model_store.list_models()}
    assert loaded == {"parakeet-tdt-0.6b-v3": False, "small": True, DIARIZATION_MODEL: False}


def test_delete_frees_disk_and_drops_the_copy_in_memory(cache):
    state._cached_model = object()
    state._cached_model_name = "small"
    state._cached_model_key = ("small", "int8", "cpu", 0)

    freed = model_store.delete_model("Systran/faster-whisper-small")

    assert freed == 480_000_000
    assert cache.deleted == ["Systran/faster-whisper-small@rev"]
    assert state._cached_model is None and state._cached_model_name is None


def test_refuses_other_programs_models(cache):
    with pytest.raises(model_store.UnknownModel):
        model_store.delete_model("handy-computer/parakeet-unified-en-0.6b-gguf")
    with pytest.raises(model_store.UnknownModel):
        model_store.delete_model("mlx-community/Llama-3-8B")
    assert cache.deleted == []


def test_refuses_a_model_an_active_job_needs(cache):
    state.jobs["j1"] = {"status": "transcribing", "options": {"model": "small"}}
    with pytest.raises(model_store.ModelInUse):
        model_store.delete_model("Systran/faster-whisper-small")
    # A finished job does not hold the model.
    state.jobs["j1"]["status"] = "done"
    model_store.delete_model("Systran/faster-whisper-small")


def test_refuses_speaker_model_while_a_diarizing_job_is_queued(cache):
    state.jobs["j1"] = {"status": "queued", "options": {"model": "small", "diarize": True}}
    with pytest.raises(model_store.ModelInUse):
        model_store.delete_model(DIARIZATION_MODEL)


def test_routes(cache, client):
    body = client.get("/api/models/disk").json()
    assert body["total_bytes"] == 3_010_000_000
    assert len(body["models"]) == 3

    assert client.delete("/api/models/disk/mlx-community/Llama-3-8B").status_code == 404

    state.jobs["j1"] = {"status": "transcribing", "options": {"model": "parakeet-tdt-0.6b-v3"}}
    assert client.delete("/api/models/disk/mlx-community/parakeet-tdt-0.6b-v3").status_code == 409

    res = client.delete("/api/models/disk/Systran/faster-whisper-small")
    assert res.status_code == 200 and res.json()["freed_bytes"] == 480_000_000
