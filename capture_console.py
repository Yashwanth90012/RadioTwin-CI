"""Capture the running local Streamlit UI with headless Chromium."""
from pathlib import Path
from subprocess import Popen
from time import sleep
import os
import sys
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

OUT = Path("docs/prism")
OUT.mkdir(parents=True,exist_ok=True)
PORT = 18537
url = f"http://127.0.0.1:{PORT}"


def capture(page,name):
    page.wait_for_timeout(1250)
    errors = page.locator('[data-testid="stException"],[data-testid="stAlertContainer"]').all_inner_texts()
    assert not errors,errors
    page.screenshot(path=OUT/f"{name}.png")
    print(name, page.locator('[data-testid="stMetricValue"]').all_inner_texts(),flush=True)


def exercise(page):
    page.set_default_timeout(25000)
    page.goto(url)
    page.get_by_text("Saved policy results",exact=True).wait_for()
    assert "Prism District" in page.locator("body").inner_text()
    capture(page,"overview")
    page.get_by_text("Digital Twin",exact=True).first.click()
    page.locator('[data-testid="stImage"] img').first.wait_for()
    capture(page,"digital-twin")
    page.get_by_text("Play continuously",exact=True).click()
    page.get_by_text("Sample 14",exact=True).wait_for()
    page.get_by_text("Play continuously",exact=True).click()
    page.locator('[data-testid="stMain"] [data-testid="stSelectbox"]').first.click()
    page.get_by_role("option",name="Top-down",exact=True).click()
    page.wait_for_timeout(2400)
    page.locator('[data-testid="stImage"] img').first.wait_for()
    page.get_by_text("Benchmarks",exact=True).first.click()
    page.get_by_text("Forecast calibration",exact=True).wait_for()
    capture(page,"benchmarks")
    page.locator('[data-testid="stSidebar"] [data-testid="stSelectbox"]').first.click()
    page.get_by_role("option",name="candidate",exact=True).click()
    page.get_by_text("Regression Gate",exact=True).first.click()
    page.get_by_text("Check inspector",exact=True).wait_for()
    capture(page,"regression-failure")
    page.get_by_text("Download evidence and inspect run metadata").click()
    for suffix in ["csv","json"]:
        with page.expect_download() as pending:
            page.get_by_text(f"candidate / checks.{suffix}",exact=True).click()
        assert pending.value.path().read_bytes()==Path(f"demo-output/candidate/checks.{suffix}").read_bytes()
    page.locator('[data-testid="stSidebar"] [data-testid="stSelectbox"]').first.click()
    page.get_by_role("option",name="repeat",exact=True).click()
    page.get_by_text("saved comparisons agree",exact=False).wait_for()
    page.set_viewport_size({"width":390,"height":844})
    page.wait_for_timeout(700)
    assert page.locator("body").evaluate("e => e.scrollWidth <= window.innerWidth")
    print("Verified repeat and both downloads")


with Popen([sys.executable,"-m","streamlit","run","dashboard.py",f"--server.port={PORT}",
            "--browser.gatherUsageStats=false","--server.fileWatcherType=none","--","--demo"]) as server:
    try:
        for _ in range(50):
            sleep(.3)
            if server.poll() is not None:
                raise RuntimeError("Server failed to start")
            try:
                with urlopen(url+"/_stcore/health",timeout=1) as health:
                    assert health.read()==b"ok"
                break
            except OSError:
                continue
        with sync_playwright() as pw:
            env = dict(os.environ)
            libs = Path(".browser-libs/usr/lib/x86_64-linux-gnu")
            if libs.exists():
                env["LD_LIBRARY_PATH"]=str(libs.resolve())
            browser = pw.chromium.launch(env=env)
            page = browser.new_page(viewport={"width":1520,"height":1120})
            try:
                exercise(page)
            except Exception:
                print(page.locator("body").inner_text()[:1500])
                raise
            finally:
                browser.close()
    finally:
        server.terminate()
