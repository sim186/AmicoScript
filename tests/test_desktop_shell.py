import runpy
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest


RUN = Path(__file__).resolve().parents[1] / "run.py"


@pytest.fixture
def launcher(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "path", sys.path[:])
    monkeypatch.setenv("PATH", "")
    monkeypatch.setitem(sys.modules, "config", SimpleNamespace(STORAGE_ROOT=tmp_path))
    monkeypatch.setitem(sys.modules, "runtime_pack", SimpleNamespace(activate_if_installed=lambda: None))
    monkeypatch.setitem(sys.modules, "cuda_runtime", SimpleNamespace(preload=lambda: None))
    monkeypatch.setitem(sys.modules, "ffmpeg_helper", SimpleNamespace(start_background_download=lambda _: None))
    return runpy.run_path(str(RUN))["run_windowed"].__globals__


@pytest.mark.parametrize("override, mode, expected", [
    (None, None, "window"), (None, " Browser ", "browser"),
    (None, "none", "none"), (None, "invalid", "window"), ("1", "window", "none"),
])
def test_ui_mode(monkeypatch, launcher, override, mode, expected):
    for key, value in [("AMICOSCRIPT_NO_BROWSER", override), ("AMICOSCRIPT_UI", mode)]:
        if value is None:
            monkeypatch.delenv(key, raising=False)
        else:
            monkeypatch.setenv(key, value)
    assert launcher["resolve_ui_mode"]() == expected


def test_window_retains_profile_and_stops_backend_on_close(monkeypatch, tmp_path, launcher):
    webview = SimpleNamespace(settings={}, create_window=Mock(), start=Mock())
    monkeypatch.setitem(sys.modules, "webview", webview)
    monkeypatch.setitem(sys.modules, "AppKit", None)
    server = SimpleNamespace(run=Mock(), should_exit=False)
    thread = Mock()
    monkeypatch.setitem(launcher, "make_server", lambda *_: server)
    monkeypatch.setitem(launcher, "threading", SimpleNamespace(Thread=Mock(return_value=thread)))
    monkeypatch.setitem(launcher, "wait_until_serving", Mock(return_value=True))

    url = "http://127.0.0.1:8002"
    assert launcher["run_windowed"](url, "127.0.0.1", 8002) == 0

    launcher["wait_until_serving"].assert_called_once_with(server, thread)
    assert webview.create_window.call_args.args[1] == url
    assert webview.create_window.call_args.kwargs["text_select"] is True
    assert webview.create_window.call_args.kwargs["zoomable"] is True
    assert webview.settings["ALLOW_DOWNLOADS"] is True
    assert webview.start.call_args.kwargs["private_mode"] is False
    assert webview.start.call_args.kwargs["storage_path"] == str(tmp_path / "webview")
    assert server.should_exit
    thread.join.assert_called_once_with(timeout=10)
