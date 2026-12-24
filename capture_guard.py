"""Optional local Chromium integration test. Never contacts a worker."""
import os
from pathlib import Path
import sys
from subprocess import Popen
from time import sleep
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

output = Path("guard-output")
url = "http://127.0.0.1:18539"
with Popen([sys.executable,"-m","streamlit","run","dashboard.py","--server.port=18539",
            "--server.headless=true","--server.address=127.0.0.1","--browser.gatherUsageStats=false",
            "--server.fileWatcherType=none"]) as server:
    try:
        for _ in range(60):
            sleep(.25)
            if server.poll() is not None:
                raise RuntimeError("Server failed to start")
            try:
                with urlopen(url+"/_stcore/health",timeout=1) as health:
                    assert health.read()==b"ok"
                break
            except OSError:
                continue
        else:
            raise TimeoutError
        with sync_playwright() as pw:
            env = dict(os.environ)
            libs = Path(".browser-libs/usr/lib/x86_64-linux-gnu")
            if libs.exists():
                env["LD_LIBRARY_PATH"]=str(libs.resolve())
            browser = pw.chromium.launch(env=env)
            page = browser.new_page(viewport={"width":1500,"height":1240})
            page.set_default_timeout(18000)
            page.goto(url)
            page.get_by_text("ChangeGuard",exact=True).first.click()
            page.get_by_text("Acceptance limits",exact=True).wait_for()
            page.wait_for_timeout(1200)
            page.screenshot(path=output/"console.png")
            with page.expect_download() as pending:
                page.get_by_text("Download replay ZIP",exact=True).click()
            assert pending.value.path().read_bytes()==(output/"guarded/replay.zip").read_bytes()
            page.get_by_text("▶ Play counterexample",exact=True).click()
            page.get_by_text("Pause",exact=True).wait_for()
            caption = page.get_by_text("affected users:",exact=False)
            first = caption.inner_text()
            page.wait_for_timeout(1600)
            assert first!=caption.inner_text(), "Playback stalled"
            page.get_by_text("Pause",exact=True).click()
            page.get_by_text("▶ Play counterexample",exact=True).wait_for()
            page.get_by_text("Benchmark panel",exact=True).first.click()
            page.get_by_text("▶ Play panel",exact=True).wait_for()
            assert page.locator('[data-testid="stException"]').count()==0
            print("Chromium playback, pause, benchmark and ZIP verified")
            browser.close()
    finally:
        server.terminate()
