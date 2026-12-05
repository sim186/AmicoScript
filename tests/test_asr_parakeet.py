import sys
import types
from dataclasses import dataclass, field

import pytest

import state
from core import asr_parakeet


@dataclass
class _Tok:
    text: str
    start: float
    duration: float
    confidence: float = 1.0
    end: float = field(init=False)

    def __post_init__(self):
        self.end = self.start + self.duration


@dataclass
class _Sentence:
    text: str
    tokens: list
    start: float
    end: float


class _FakeModel:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def transcribe(self, path, **kwargs):
        self.calls.append((path, kwargs))
        cb = kwargs.get("chunk_callback")
        if cb:
            cb(50, 100)
            cb(100, 100)
        return self.result


def _result():
    toks = [_Tok(" Hel", 0.0, 0.2, 0.9), _Tok("lo", 0.2, 0.2, 0.8), _Tok(" world", 0.5, 0.3, 0.95)]
    return types.SimpleNamespace(
        text="Hello world",
        sentences=[
            _Sentence(" Hello world", toks, 0.0, 0.8),
            _Sentence("  ", [], 0.8, 0.9),
        ],
    )


@pytest.fixture(autouse=True)
def _reset_cache():
    state._cached_model = None
    state._cached_model_key = None
    yield
    state._cached_model = None
    state._cached_model_key = None


def test_transcribe_maps_sentences_to_segments_and_words():
    model = _FakeModel(_result())
    progress = []

    segments, meta = asr_parakeet.transcribe(
        model, "a.wav", word_timestamps=True, on_progress=progress.append
    )

    assert [s["text"] for s in segments] == ["Hello world"]  # blank sentence dropped
    seg = segments[0]
    assert (seg["id"], seg["start"], seg["end"], seg["speaker"]) == (0, 0.0, 0.8, "")
    assert [w["word"] for w in seg["words"]] == [" Hello", " world"]
    assert seg["words"][0]["end"] == 0.4
    assert seg["words"][0]["probability"] == 0.8  # weakest subword
    assert meta == {"language": "", "duration": 0.8}
    assert progress == [0.5, 1.0]


def test_transcribe_skips_words_when_not_requested():
    segments, _ = asr_parakeet.transcribe(_FakeModel(_result()), "a.wav", word_timestamps=False)
    assert segments[0]["words"] == []


def test_is_parakeet_model():
    assert asr_parakeet.is_parakeet_model("parakeet-tdt-0.6b-v3")
    assert not asr_parakeet.is_parakeet_model("large-v3")


def test_get_model_refuses_off_apple_silicon(monkeypatch):
    monkeypatch.setattr(asr_parakeet.sys, "platform", "linux")
    with pytest.raises(asr_parakeet.ParakeetUnavailable):
        asr_parakeet.get_parakeet_model("parakeet-tdt-0.6b-v3")


def test_get_model_caches_and_shares_whisper_slot(monkeypatch):
    loaded = []
    fake = types.SimpleNamespace(from_pretrained=lambda repo: loaded.append(repo) or object())
    monkeypatch.setitem(sys.modules, "parakeet_mlx", fake)
    monkeypatch.setattr(asr_parakeet, "unavailable_reason", lambda: None)
    state._cached_model = "a whisper model"
    state._cached_model_key = ("small", "int8", "cpu", 0)

    m1 = asr_parakeet.get_parakeet_model("parakeet-tdt-0.6b-v3")
    m2 = asr_parakeet.get_parakeet_model("parakeet-tdt-0.6b-v3")

    assert m1 is m2
    assert loaded == ["mlx-community/parakeet-tdt-0.6b-v3"]
    assert state._cached_model is m1  # whisper model released
