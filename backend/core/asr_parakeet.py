"""Parakeet transcription on Apple Silicon through parakeet-mlx.

Whisper (faster-whisper / CTranslate2) has no Metal backend, so on a Mac it
runs on the CPU and decodes token by token. NVIDIA's Parakeet TDT models run on
the GPU through MLX and use a transducer decoder that skips blank frames, which
makes them many times faster for the same audio.

Everything stays on the machine: the only network access is the first
download of the weights from Hugging Face, as with the Whisper models.

The model shares ``state._cached_model`` with Whisper, so switching engines
releases the other one rather than keeping both in memory.
"""
from __future__ import annotations

import gc
import importlib.util
import platform
import sys
from typing import Any, Callable

import state

# Model ids this app accepts, mapped to their MLX weights on Hugging Face.
PARAKEET_MODELS: dict[str, str] = {
    # 25 European languages, auto-detected. Has no language option.
    "parakeet-tdt-0.6b-v3": "mlx-community/parakeet-tdt-0.6b-v3",
    # English only, slightly more accurate on English than v3.
    "parakeet-tdt-0.6b-v2": "mlx-community/parakeet-tdt-0.6b-v2",
}

# Long recordings are decoded in windows: attention memory grows with input
# length, and a window also gives a progress update. Same defaults as the
# parakeet-mlx CLI.
CHUNK_SECONDS = 120.0
OVERLAP_SECONDS = 15.0


class ParakeetUnavailable(RuntimeError):
    """This machine or install cannot run Parakeet."""


def is_parakeet_model(model_name: str) -> bool:
    return model_name in PARAKEET_MODELS


def unavailable_reason() -> str | None:
    """Why Parakeet cannot run here, or None if it can."""
    if sys.platform != "darwin" or platform.machine() != "arm64":
        return "Parakeet models need a Mac with Apple Silicon."
    if importlib.util.find_spec("parakeet_mlx") is None:
        return "Parakeet support is not installed. Install it with: pip install 'amicoscript[parakeet]'"
    return None


def get_parakeet_model(model_name: str) -> Any:
    """Return the cached Parakeet model, loading it if needed."""
    reason = unavailable_reason()
    if reason:
        raise ParakeetUnavailable(reason)

    cache_key = ("parakeet-mlx", model_name)
    with state._model_lock:
        if state._cached_model is not None and state._cached_model_key == cache_key:
            return state._cached_model

        if state._cached_model is not None:
            state._cached_model = None
            gc.collect()

        from parakeet_mlx import from_pretrained

        model = from_pretrained(PARAKEET_MODELS[model_name])
        state._cached_model = model
        state._cached_model_name = model_name
        state._cached_model_device = "mlx"
        state._cached_model_key = cache_key
        return model


def _words(tokens: list[Any]) -> list[dict]:
    """Group subword tokens into words. A token that starts with a space starts a word."""
    words: list[dict] = []
    for tok in tokens:
        text = tok.text
        if not text:
            continue
        if words and not text[0].isspace():
            words[-1]["word"] += text
            words[-1]["end"] = round(tok.end, 3)
            words[-1]["_conf"].append(tok.confidence)
            continue
        words.append({
            "word": text,
            "start": round(tok.start, 3),
            "end": round(tok.end, 3),
            "_conf": [tok.confidence],
        })
    for w in words:
        confs = w.pop("_conf")
        w["probability"] = round(min(confs), 4)
    return words


def transcribe(
    model: Any,
    audio_path: str,
    *,
    word_timestamps: bool,
    on_progress: Callable[[float], None] | None = None,
) -> tuple[list[dict], dict]:
    """Transcribe *audio_path* into segment dicts shaped like the Whisper path's.

    parakeet-mlx loads audio through ffmpeg found on PATH; the caller has to
    make sure it is there.
    """
    def _chunk_callback(position: int, total: int) -> None:
        if on_progress and total:
            on_progress(min(position / total, 1.0))

    result = model.transcribe(
        audio_path,
        chunk_duration=CHUNK_SECONDS,
        overlap_duration=OVERLAP_SECONDS,
        chunk_callback=_chunk_callback,
    )

    segments: list[dict] = []
    for sentence in result.sentences:
        text = sentence.text.strip()
        if not text:
            continue
        segments.append({
            "id": len(segments),
            "start": round(sentence.start, 3),
            "end": round(sentence.end, 3),
            "text": text,
            "speaker": "",
            "words": _words(sentence.tokens) if word_timestamps else [],
        })

    duration = segments[-1]["end"] if segments else 0.0
    # Parakeet does not report the language it heard.
    return segments, {"language": "", "duration": round(duration, 3)}
