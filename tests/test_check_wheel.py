import zipfile

import pytest

from scripts.check_wheel import PKG, REQUIRED, entry_asset_problems, main


@pytest.mark.parametrize("html", [
    '<script type="module" src="/assets/entry.js"></script>',
    '<LINK href=./assets/entry.js?v=4#theme rel=stylesheet>',
    '<link rel="modulepreload" href="assets/entry.js">',
    '<link rel="preload" as="script" href="assets/entry.js">',
])
def test_local_entries_require_a_packaged_file(html):
    assert entry_asset_problems(html, {"assets/entry.js"}) == []
    assert "entry.js" in entry_asset_problems(html, set())[0]


@pytest.mark.parametrize("html", [
    '<script src="https://example.org/a.js"></script>',
    '<link rel="stylesheet" href="https://example.org/a.css">',
    '<link rel="modulepreload" href="//example.org/a.js">',
    '<link rel="preload" href="//example.org/a.woff2">',
    '<script src="///example.org/a.js"></script>',
])
def test_remote_entry_assets_fail(html):
    assert "non-local asset" in entry_asset_problems(html, set())[0]


def test_legacy_entry_urls_use_the_same_file_check():
    html = '<script src="vendor/entry.js"></script>'
    assert entry_asset_problems(html, {"vendor/entry.js"}) == []
    assert "vendor/entry.js" in entry_asset_problems(html, set())[0]


def test_invalid_urls_produce_a_diagnostic():
    assert "invalid asset URL" in entry_asset_problems('<script src="//[invalid/a.js"></script>', set())[0]


@pytest.mark.parametrize("include_index", [True, False])
def test_incomplete_wheel_returns_a_diagnostic(tmp_path, capsys, include_index):
    wheel = tmp_path / "app.whl"
    index = f"{PKG}/frontend/index.html"
    with zipfile.ZipFile(wheel, "w") as archive:
        for path in REQUIRED:
            if path != index:
                archive.writestr(path, b"")
        for i in range(5):
            archive.writestr(f"{PKG}/backend/api/routes/route{i}.py", b"")
        if include_index:
            archive.writestr(index, '<script src="/assets/missing.js"></script>')
            archive.writestr(f"{PKG}/frontend/assets/missing.js/", b"")
    assert main(["check_wheel.py", str(wheel)]) == 1
    error = capsys.readouterr().err
    assert "incomplete" in error
    assert ("missing.js" if include_index else index) in error
    assert "Traceback" not in error
