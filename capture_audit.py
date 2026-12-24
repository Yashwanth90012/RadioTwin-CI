"""Optional local Chromium integration test. Never contacts a worker."""
import os
from pathlib import Path
import sys
from subprocess import Popen
from time import sleep
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

output = Path("audit-output")
url = "http://127.0.0.1:18548"
with Popen([sys.executable,"-m","streamlit","run","dashboard.py","--server.port=18548",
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
            page.get_by_text("Reliability Audit",exact=True).first.click()
            for label,slug in [("REJECT","reject"),("PASS","pass"),("INSUFFICIENT EVIDENCE","withhold")]:
                page.get_by_text(label,exact=True).first.click()
                page.get_by_text(label+"  ·",exact=False).first.wait_for()
                page.get_by_text("Download diagnostic" if slug=="withhold" else "Download incident JSON",
                                 exact=True).wait_for()
                page.get_by_text("Stop",exact=True).first.wait_for(state="hidden")
                page.wait_for_timeout(1500)
                assert page.locator('[data-testid="stException"]').count()==0
                page.screenshot(path=output/(slug+".png"))
                if slug!="withhold":
                    with page.expect_download() as pending:
                        page.get_by_text("Download incident JSON",exact=True).click()
                    assert pending.value.path().read_bytes()==(output/"incidents"/pending.value.suggested_filename).read_bytes()
                print("Verified",slug)
            browser.close()
    finally:
        server.terminate()
