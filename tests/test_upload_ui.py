"""Browser-driven test of the upload-laps flow (view 7, docs/UI-SPEC.md): a
real file picked, a real multipart POST, a real result rendered — and the
true cold-start path (no DB file exists yet) shows direction, not a raw
CLI-flavored 404. Skipped automatically when Playwright/Chromium or the
built SPA is absent, mirroring test_offline.py's convention.
"""

from __future__ import annotations

import socket
import threading
from pathlib import Path

import httpx
import pytest

from browser import chromium_executable

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

STATIC = Path(__file__).parents[1] / "src" / "driverdna" / "ui" / "static"
FIXTURES_DIR = Path(__file__).parent / "fixtures"
ONE_LAP = FIXTURES_DIR / "Garage_61_HKWPXX.csv"

CHROME = chromium_executable()

pytestmark = [
    pytest.mark.browser,
    pytest.mark.skipif(
        CHROME is None or not (STATIC / "index.html").exists(),
        reason="Chromium binary or built SPA not present",
    ),
]


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture()
def cold_server(tmp_path):
    """A server pointed at a DB path that does not exist yet — the true
    cold-start state, before any lap has ever been imported."""
    import uvicorn
    from fastapi.staticfiles import StaticFiles

    from driverdna.ui.api import create_app

    db_path = tmp_path / "cold.db"
    assert not db_path.exists()
    app = create_app(db_path, tmp_path / "config.toml")
    app.mount("/", StaticFiles(directory=STATIC, html=True), name="spa")

    port = _free_port()
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    uv = uvicorn.Server(config)
    thread = threading.Thread(target=uv.run, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            # /openapi.json always responds, unlike /api/cohorts which 404s
            # until a DB exists — that 404 is exactly the state under test.
            if httpx.get(f"{base}/openapi.json", timeout=1).status_code == 200:
                break
        except httpx.HTTPError:
            threading.Event().wait(0.1)
    yield base, db_path
    uv.should_exit = True
    thread.join(timeout=5)


def test_cold_start_shows_direction_not_a_raw_cli_error(cold_server):
    base, db_path = cold_server
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=str(CHROME))
        page = browser.new_page()
        page.goto(f"{base}/#/", wait_until="networkidle")
        page.wait_for_timeout(400)
        body = page.locator("body").inner_text()
        assert "no DB at" not in body, "raw CLI-flavored 404 leaked into the cold-start UI"
        assert "import laps" in body.lower()  # v2: btn label renders upper-case
        browser.close()


def test_upload_flow_end_to_end_through_the_real_browser(cold_server):
    """File picked, form filled, submitted, result rendered, and the link
    into the newly-landed cohort actually works — the full path a driver
    with zero CLI experience would take."""
    base, db_path = cold_server
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=str(CHROME))
        page = browser.new_page(viewport={"width": 960, "height": 900})

        page.goto(f"{base}/#/upload", wait_until="networkidle")
        page.set_input_files("input[type=file]", str(ONE_LAP.resolve()))
        page.fill("input[name=car]", "GR86")
        page.fill("input[name=track]", "Spa-Francorchamps")
        page.click("button:has-text('Import')")
        page.wait_for_selector("text=Import result", timeout=8000)
        page.wait_for_timeout(300)

        result_text = page.locator("body").inner_text()
        assert "imported" in result_text
        assert "corners 12/12 matched" in result_text  # A71: 2 flat-out Spa kinks dropped
        assert "view gr86 @ spa-francorchamps" in result_text.lower()  # v2: btn upper-case
        assert db_path.exists(), "the DB must exist now — the cold-start path worked"

        page.click("text=View GR86 @ Spa-Francorchamps")
        page.wait_for_selector("svg.trackmap", timeout=8000)
        assert "GR86" in page.locator("h1").first.inner_text()

        browser.close()

    # The API-level parity test already proves DB-effect equivalence with
    # the CLI (tests/test_upload_api.py); this confirms the browser path
    # that drives it renders real, correct numbers end to end.
    assert httpx.get(f"{base}/api/cohorts").json() == [
        {"driver": "owner", "car": "GR86", "track": "Spa-Francorchamps",
         "slug": "gr86-spa-francorchamps",
         # Garage-card metadata: one uploaded self lap, no references, and no
         # sync state -- this cohort arrived through the browser, not the API.
         "n_laps": 1, "n_reference_laps": 0, "last_synced_at": None}
    ]


def test_auto_detect_flow_with_blank_car_track_through_the_real_browser(cold_server, tmp_path):
    """Real user path for the newer Garage61 export shape: no car/track
    typed at all, just the file — car/track come from its filename."""
    base, db_path = cold_server
    new_style = tmp_path / (
        "Garage_61__Benjamin_Richards__Ford_Mustang_GT4__Summit_Point_Raceway__"
        "01.26.602__01KY31T54KGGQ351PDAMC7M6ER.csv"
    )
    new_style.write_bytes(ONE_LAP.read_bytes())

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=str(CHROME))
        page = browser.new_page(viewport={"width": 960, "height": 900})

        page.goto(f"{base}/#/upload", wait_until="networkidle")
        page.set_input_files("input[type=file]", str(new_style.resolve()))
        # car/track left blank on purpose.
        page.click("button:has-text('Import')")
        page.wait_for_selector("text=Import result", timeout=8000)
        page.wait_for_timeout(300)

        result_text = page.locator("body").inner_text()
        assert "Ford Mustang GT4 @ Summit Point Raceway" in result_text
        assert "auto-detected" in result_text.lower()  # .src-tag renders upper-case
        assert "view ford mustang gt4 @ summit point raceway" in result_text.lower()  # v2: btn upper-case

        page.click("text=View Ford Mustang GT4 @ Summit Point Raceway")
        page.wait_for_selector("svg.trackmap", timeout=8000)
        assert "Ford Mustang GT4" in page.locator("h1").first.inner_text()

        browser.close()


def test_duplicate_reupload_reported_not_double_counted(cold_server):
    base, _ = cold_server
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=str(CHROME))
        page = browser.new_page()
        page.goto(f"{base}/#/upload", wait_until="networkidle")

        for _ in range(2):
            page.set_input_files("input[type=file]", str(ONE_LAP.resolve()))
            page.fill("input[name=car]", "GR86")
            page.fill("input[name=track]", "Spa-Francorchamps")
            page.click("button:has-text('Import')")
            page.wait_for_selector("text=Import result", timeout=8000)
            page.wait_for_timeout(300)

        assert "duplicate" in page.locator("body").inner_text()
        browser.close()

    laps = httpx.get(f"{base}/api/laps?cohort=gr86-spa-francorchamps").json()
    assert len(laps) == 1, "a re-uploaded identical file must not double-count"
