# Desktop shell

AmicoScript uses the operating system's webview rather than shipping a second browser. The desktop window and the browser UI use the same local Python backend.

On Linux, standalone builds open the system browser. On Windows, closing the native window also stops the embedded meeting watcher. Set `AMICOSCRIPT_UI=browser` if you want to close the tab without stopping it. Standalone zip installs require manual updates; wheel installs can use `uv tool upgrade amicoscript`.

The [Tauri roadmap](ROADMAP.md) keeps Python as a sidecar. It targets native installers, updates, a tray that stays open after the window closes, and a Linux window. Tauri does not replace code signing. See [wheel distribution](pypi-release.md) for the alternative to standalone binaries.
