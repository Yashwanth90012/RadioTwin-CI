"""Exercise archived policy CLI outcomes in isolated child processes."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from changeguard.study import ROOT


def probe(root, policy, expected):
    result = subprocess.run([sys.executable,"-m","changeguard.gate","--out",str(root),"--policy",policy],
                            text=True,capture_output=True,timeout=120)
    body = json.loads(result.stdout)
    print(policy, result.returncode, body)
    if result.returncode!=expected or body["recommendation"]!=("WITHHOLD" if expected==2 else "REJECT"):
        raise RuntimeError("Unexpected study-1 decision")


for policy in ("fixed","guarded"):
    probe(ROOT,policy,1)
with TemporaryDirectory() as tmp:
    out = Path(tmp)/"copy"
    shutil.copytree(ROOT,out)
    panels = out/"panels.json"
    original = panels.read_bytes()
    panels.unlink()
    probe(out,"guarded",2)
    changed = json.loads(original)
    changed[0]["policies"]["guarded"]["timeline"][0]["watts"][0] += 1
    panels.write_text(json.dumps(changed))
    probe(out,"guarded",2)
    panels.write_bytes(original)
    attempts = out/"guarded"/"attempts.json"
    rows = json.loads(attempts.read_bytes())
    for row in rows:
        row.update(failed=[],delta=dict.fromkeys(row["delta"],0))
    attempts.write_text(json.dumps(rows))
    probe(out,"guarded",2)
