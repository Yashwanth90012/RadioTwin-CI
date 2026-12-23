from subprocess import Popen
import sys
from time import sleep
from urllib.request import urlopen

with Popen([sys.executable, "-m", "streamlit", "run", "dashboard.py",
            "--server.port=18534", "--server.headless=true", "--server.address=127.0.0.1",
            "--browser.gatherUsageStats=false"]) as server:
    try:
        for _ in range(30):
            sleep(.5)
            if server.poll() is not None:
                raise RuntimeError("Server exited")
            try:
                with urlopen("http://127.0.0.1:18534/_stcore/health", timeout=2) as response:
                    assert response.read() == b"ok"
                print("Streamlit health OK")
                break
            except OSError:
                continue
        else:
            raise TimeoutError
    finally:
        server.terminate()
