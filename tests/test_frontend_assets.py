from pathlib import Path

from starlette.testclient import TestClient

from scripts.check_wheel import entry_asset_problems


FRONTEND = Path(__file__).resolve().parents[1] / "frontend"


def test_built_index_references_only_packaged_assets():
    index = FRONTEND / "index.html"
    assert index.is_file(), "Run `npm --prefix web run build` before this test."
    assets = {path.relative_to(FRONTEND).as_posix() for path in FRONTEND.rglob("*") if path.is_file()}
    assert entry_asset_problems(index.read_text(encoding="utf-8"), assets) == []


def test_generated_shell_revalidates_but_asset_responses_do_not(api_app):
    # The index must revalidate after a release changes its hashed asset paths.
    client = TestClient(api_app)
    shell = client.get("/")
    assert shell.status_code == 200
    assert shell.headers["cache-control"] == "no-cache"
    asset = next((FRONTEND / "assets").glob("*.js"))
    js = client.get(f"/assets/{asset.name}")
    assert js.status_code == 200
    assert js.headers.get("cache-control") != "no-cache"
