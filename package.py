import os
import sys
import shutil
import importlib.util as _importlib_util
import PyInstaller.__main__


def _add_data_arg(src: str, dest: str) -> str:
    """Return a PyInstaller --add-data argument with the correct separator.

    PyInstaller expects --add-data=SRC:DEST on POSIX and --add-data=SRC;DEST
    on Windows.
    """
    return f"--add-data={src}{os.pathsep}{dest}"

MACOS_USAGE_DESCRIPTIONS = {
    # Shown in the macOS permission dialogs. Both are required for meeting
    # auto-capture: the microphone for the user's own voice, the audio-capture
    # one for the remote participants (a Core Audio process tap).
    'NSMicrophoneUsageDescription':
        'AmicoScript records your microphone during a call so your side of the '
        'meeting appears in the transcript. Recording only happens while you '
        'have Meeting auto-capture switched on.',
    'NSAudioCaptureUsageDescription':
        "AmicoScript records this computer's audio during a call so the other "
        'participants appear in the transcript. Everything is transcribed '
        'locally and nothing is uploaded.',
}


def _patch_macos_info_plist(app_path: str) -> None:
    """Add the audio usage descriptions to the built .app's Info.plist.

    Loud on failure rather than silent: without these keys the app builds,
    runs, and records nothing but silence, which is the exact failure this is
    here to prevent.
    """
    import plistlib

    plist_path = os.path.join(app_path, 'Contents', 'Info.plist')
    try:
        with open(plist_path, 'rb') as fh:
            plist = plistlib.load(fh)
        plist.update(MACOS_USAGE_DESCRIPTIONS)
        with open(plist_path, 'wb') as fh:
            plistlib.dump(plist, fh)
        print('Added microphone/audio-capture usage descriptions to Info.plist.')
    except Exception as exc:
        print(f'WARNING: could not patch {plist_path} ({exc}). Meeting '
              'auto-capture will record silence on macOS until the '
              'NSAudioCaptureUsageDescription key is present.')


def build():
    """Build the one bundle. There is no CPU/GPU split any more.

    There used to be two: a CPU build and a GPU build that differed only in
    whether the CUDA torch wheels and the nvidia CUDA libraries were collected
    into it. That put the choice on the user at download time, in a filename,
    before they could know the answer — and doubled every platform in the
    release matrix.

    Now nothing torch-shaped is bundled at all. The build records what it would
    have installed in runtime_manifest.json, and backend/runtime_pack.py fetches
    the CPU or CUDA set on the first job that needs it, choosing by what the
    driver on that machine actually reports.
    """
    app_name = "AmicoScript"

    # Detect OS
    is_windows = sys.platform.startswith('win')
    is_macos = sys.platform == 'darwin'

    # Define paths
    root = os.path.dirname(os.path.abspath(__file__))
    dist = os.path.join(root, "dist")
    build_dir = os.path.join(root, "build")

    # frontend/ is Vite build output, not committed source, so
    # it does not exist until `npm --prefix web run build` (the asset build)
    # has run. Bundling a missing/stale frontend/ would still produce a
    # PyInstaller build — it would just serve a blank page — so this fails
    # loudly rather than silently, matching the manifest check below.
    frontend_index = os.path.join(root, "frontend", "index.html")
    if not os.path.exists(frontend_index):
        raise SystemExit(
            "frontend/index.html is missing. Run the asset build first:\n"
            "  npm --prefix web ci && npm --prefix web run build"
        )

    # Clean up previous builds
    for d in [dist, build_dir]:
        if os.path.exists(d):
            print(f"Cleaning {d}...")
            shutil.rmtree(d)
            
    # PyInstaller arguments
    args = [
        'run.py',                          # Entry point
        f'--name={app_name}',              # Output name
        '--onedir',                        # Better for large apps (faster launch/debug)
        '--paths=backend',                 # Make backend modules importable during analysis/runtime
        _add_data_arg('frontend', 'frontend'),   # Include frontend files
        _add_data_arg('scripts', 'scripts'),     # Include scripts (e.g. meeting_watcher/setup.bat)
        _add_data_arg('VERSION', '.'),           # Include VERSION at bundle root
        _add_data_arg('CHANGELOG.md', '.'),      # Include changelog
        '--hidden-import=main',            # backend/main.py imported dynamically in run.py
        '--hidden-import=ffmpeg_helper',   # backend/ffmpeg_helper.py imported dynamically in run.py
        '--hidden-import=cuda_runtime',    # backend/cuda_runtime.py — preloads CUDA libs
        '--hidden-import=runtime_pack',    # backend/runtime_pack.py — imported from run.py
        '--hidden-import=gpu_probe',       # backend/gpu_probe.py — imported lazily by both
        '--hidden-import=sse_starlette.sse',
    ]

    # The downloaded runtime's inventory. Absent when the manifest has not been
    # generated, which produces a bundle that transcribes but cannot diarize —
    # so it is loud rather than silent.
    manifest = os.path.join(root, 'runtime_manifest.json')
    if os.path.exists(manifest):
        args.append(_add_data_arg('runtime_manifest.json', '.'))
    else:
        print('WARNING: runtime_manifest.json is missing — this build will not be '
              'able to download PyTorch, so speaker diarization will be '
              'unavailable in it. Run '
              '"python scripts/generate_runtime_manifest.py" first.')

    # Exclude known heavy/optional modules so PyInstaller doesn't accidentally
    # pull them into the bundle when building from a minimal venv.
    excludes = [
        'torchcodec',
        'tensorboard',
        'torch.utils.tensorboard',
        'uvicorn.streaming',
    ]

    # The diarization stack, kept out on purpose rather than by accident.
    #
    # These are downloaded at runtime (backend/runtime_pack.py), and that only
    # works if they are genuinely absent here: PyInstaller puts a bundled module
    # in the PYZ archive, and its FrozenImporter sits ahead of every path-based
    # finder on sys.meta_path, so a bundled torch wins over a downloaded one no
    # matter what sys.path says. A build machine that happens to have torch
    # installed — a dev laptop, or CI after running the test suite — would
    # otherwise produce a two-gigabyte bundle that ignores the download it just
    # performed.
    excludes += [
        'torch',
        'torchaudio',
        'torchvision',
        'pyannote',
        'pyannote.audio',
        'pytorch_lightning',
        'lightning',
        'lightning_fabric',
        'torchmetrics',
        'speechbrain',
        'asteroid_filterbanks',
        'nvidia',
    ]
    for ex in excludes:
        args.append(f"--exclude-module={ex}")

    # Only collect package data for optional heavy packages if they are
    # actually installed in the build environment (keeps minimal venv builds
    # quiet and small).  Mirror the logic used in package_interactive.py so
    # minimal venv builds remain minimal.
    try:
        if _importlib_util.find_spec('faster_whisper') is not None:
            args.append('--hidden-import=faster_whisper')
            args.append('--collect-data=faster_whisper')
        if _importlib_util.find_spec('huggingface_hub') is not None:
            # Imported inside functions (backend/core/model_store.py), which
            # PyInstaller's static analysis does not follow
            args.append('--hidden-import=huggingface_hub')
        # Native desktop shell. Without pywebview the bundle still builds and
        # runs, it just falls back to opening a system browser tab (run.py).
        if _importlib_util.find_spec('webview') is not None:
            # collect-all: pywebview ships JS shims under webview/js/ and,
            # on Windows, the WebView2 interop DLLs under webview/lib/.
            args.append('--collect-all=webview')
            if is_macos:
                # The Cocoa backend reaches pyobjc frameworks lazily; static
                # analysis doesn't see them.
                for mod in ('objc', 'Foundation', 'AppKit', 'WebKit', 'Quartz'):
                    args.append(f'--hidden-import={mod}')
            elif is_windows:
                # EdgeChromium backend goes through pythonnet -> clr_loader.
                for pkg in ('clr_loader', 'pythonnet'):
                    if _importlib_util.find_spec(pkg) is not None:
                        args.append(f'--collect-all={pkg}')
                args.append('--hidden-import=clr')
        else:
            print('WARNING: pywebview not installed — the build will open the UI '
                  'in a system browser instead of a native window. Run '
                  '"pip install -r requirements-pyinstaller.txt" first.')
        # Embedded meeting watcher. watcher.py picks its platform backend with a
        # dynamic importlib call, which PyInstaller's static analysis cannot
        # see, so the package has to be collected explicitly. The backends' own
        # dependencies are per-OS and optional: a build without them still ships
        # a watcher that heartbeats and reports why it cannot capture.
        watcher_deps_ok = True
        if is_windows:
            watcher_deps_ok = _importlib_util.find_spec('pyaudiowpatch') is not None
        if watcher_deps_ok:
            args.append('--paths=scripts/meeting_watcher')
            args.append('--hidden-import=watcher')
            args.append('--collect-submodules=watcher_platform')
        if is_windows and watcher_deps_ok:
            args.append('--hidden-import=pyaudiowpatch')
            if _importlib_util.find_spec('pycaw') is not None:
                args.append('--collect-submodules=pycaw')
            if _importlib_util.find_spec('comtypes') is not None:
                # Submodules, not just the package: pycaw reaches into
                # comtypes.client / comtypes.automation lazily at runtime, which
                # PyInstaller's static analysis doesn't see.
                args.append('--collect-submodules=comtypes')
            if _importlib_util.find_spec('winotify') is not None:
                args.append('--collect-all=winotify')
            # Tray icon: the embedded watcher's only always-visible recording
            # indicator once the browser tab is closed. Windows-only — see
            # watcher_platform.tray_supported().
            if _importlib_util.find_spec('pystray') is not None:
                args.append('--collect-submodules=pystray')
            if _importlib_util.find_spec('PIL') is not None:
                args.append('--hidden-import=PIL.Image')
                args.append('--hidden-import=PIL.ImageDraw')
        elif is_windows:
            # Loud, because the failure is silent otherwise: the app builds and
            # runs fine, meeting auto-capture just never works. Install
            # scripts/meeting_watcher/requirements.txt before building.
            print('WARNING: pyaudiowpatch not installed — the Windows build will '
                  'NOT include the embedded meeting watcher. Run '
                  '"pip install -r scripts/meeting_watcher/requirements.txt" first.')
    except Exception:
        # Fall back to not collecting heavy package data in minimal environments
        pass

    # Platform-specific UI flags
    if is_macos:
        # Create a macOS .app bundle. Provide a bundle identifier and optional icon.
        args.append('--windowed')
        # Set a bundle identifier (change to your reverse-domain identifier if desired)
        args.append('--osx-bundle-identifier=org.amico.AmicoScript')
        # Choose an .icns icon. Prefer images/AmicoScript.icns, otherwise pick any .icns in images/.
        icon_default = os.path.join(root, 'images', 'AmicoScript.icns')
        if os.path.exists(icon_default):
            icon_path = icon_default
        else:
            images_dir = os.path.join(root, 'images')
            icon_candidates = []
            if os.path.isdir(images_dir):
                for fn in os.listdir(images_dir):
                    if fn.lower().endswith('.icns'):
                        icon_candidates.append(os.path.join(images_dir, fn))
            icon_path = icon_candidates[0] if icon_candidates else None
        if icon_path:
            args.append(f'--icon={icon_path}')
    elif is_windows:
        # On Windows, avoid a console window and embed an .ico icon
        args.append('--noconsole')
        # Prefer images/AmicoScript.ico or the first .ico found in images/
        icon_default = os.path.join(root, 'images', 'AmicoScript.ico')
        if os.path.exists(icon_default):
            icon_path = icon_default
        else:
            images_dir = os.path.join(root, 'images')
            icon_candidates = []
            if os.path.isdir(images_dir):
                for fn in os.listdir(images_dir):
                    if fn.lower().endswith('.ico'):
                        icon_candidates.append(os.path.join(images_dir, fn))
            icon_path = icon_candidates[0] if icon_candidates else None
        if icon_path:
            args.append(f'--icon={icon_path}')

    if is_windows:
        version_file_path = None
        try:
            root_version = os.path.join(root, 'VERSION')
            if os.path.exists(root_version):
                ver_text = open(root_version, 'r', encoding='utf-8').read().strip()
            else:
                ver_text = '0.0.0'
            ver_nums = ver_text.split('.')
            while len(ver_nums) < 3:
                ver_nums.append('0')
            filevers = tuple(int(x) if x.isdigit() else 0 for x in (ver_nums + ['0'])[:4])

            build_meta_dir = os.path.join(root, 'buildmeta')
            os.makedirs(build_meta_dir, exist_ok=True)
            version_file_path = os.path.join(build_meta_dir, 'version_info.txt')
            with open(version_file_path, 'w', encoding='utf-8') as vf:
                vf.write('''# UTF-8
VSVersionInfo(
    ffi=FixedFileInfo(
        filevers=%s,
        prodvers=%s,
        mask=0x3f,
        flags=0x0,
        OS=0x40004,
        fileType=0x1,
        subtype=0x0,
        date=(0, 0)
    ),
    kids=[
        StringFileInfo(
            [
                StringTable(
                    '040904B0',
                    [
                        StringStruct('CompanyName', ''),
                        StringStruct('FileDescription', '%s'),
                        StringStruct('FileVersion', '%s'),
                        StringStruct('InternalName', '%s'),
                        StringStruct('LegalCopyright', ''),
                        StringStruct('OriginalFilename', '%s'),
                        StringStruct('ProductName', '%s'),
                        StringStruct('ProductVersion', '%s')
                    ]
                )
            ]
        ),
        VarFileInfo([VarStruct('Translation', [1033, 1200])])
    ]
)
''' % (str(filevers), str(filevers), app_name, ver_text, app_name, f'{app_name}.exe', app_name, ver_text))
            args.append('--version-file=%s' % version_file_path)
        except Exception:
            pass


    print("Starting build with PyInstaller...")
    PyInstaller.__main__.run(args)
    
    print("\nDraft build complete!")
    if is_macos:
        app_path = os.path.join(dist, 'AmicoScript.app')
        print(f"Output available in: {app_path}")

        # Meeting capture needs two TCC usage descriptions in the bundle, and
        # without them macOS never even prompts — it hands the app a working,
        # permanently silent audio tap instead. PyInstaller only accepts
        # info_plist from a .spec and this builds from CLI args, so patch the
        # generated plist here.
        _patch_macos_info_plist(app_path)

        # Ensure executables inside the .app are executable (fixes Finder 'prohibitory' icon)
        contents_mac_os = os.path.join(app_path, 'Contents', 'MacOS')
        if os.path.isdir(contents_mac_os):
            for fname in os.listdir(contents_mac_os):
                fpath = os.path.join(contents_mac_os, fname)
                try:
                    # make file executable
                    os.chmod(fpath, os.stat(fpath).st_mode | 0o111)
                except Exception:
                    pass
        # also mark ffmpeg or other bundled binaries if placed in Contents/MacOS
        # (PyInstaller may put binaries in Resources or MacOS depending on spec)
        resources_dir = os.path.join(app_path, 'Contents', 'Resources')
        if os.path.isdir(resources_dir):
            for root_dir, dirs, files in os.walk(resources_dir):
                for fn in files:
                    if fn.lower().startswith('ffmpeg') or fn.endswith('.so') or fn.endswith('.dylib'):
                        fpath = os.path.join(root_dir, fn)
                        try:
                            os.chmod(fpath, os.stat(fpath).st_mode | 0o111)
                        except Exception:
                            pass
    else:
        print(f"Output available in: {dist}/AmicoScript")
    print("\nNote: You may need to manually bundle ffmpeg binaries in the dist folder if not in system path.")

if __name__ == "__main__":
    if '--gpu' in sys.argv:
        print('Note: --gpu no longer does anything. There is one build, and it '
              'picks the CPU or CUDA runtime at first use from what the machine '
              'reports. See docs/runtime-pack.md.')
    build()
