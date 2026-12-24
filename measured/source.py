from pathlib import Path
import json
import hashlib
import subprocess
from zipfile import ZipFile

ROOT = Path("measured-output")
PINS = json.loads(Path(__file__).with_name("sources.json").read_bytes())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data: bytes):
    return hashlib.sha256(data).hexdigest()


def fetch(root: Path):
    root.mkdir(exist_ok=True,parents=True)
    for info in PINS["energy"]["files"]+[dict(filename="mobility.zip",url=PINS["mobility"]["url"])]:
        dst = root/info["filename"]
        if not dst.exists():
            tmp = dst.with_suffix(".partial")
            subprocess.run(["curl","--proto","=https","--retry","2","-fsSL",info["url"],"-o",str(tmp)],check=True)
            tmp.rename(dst)
    print(json.dumps(verify(root),indent=2))


def members(z: ZipFile):
    files = [x for x in z.infolist() if not x.is_dir()]
    names = {Path(x.filename).name:x for x in files}
    require(len(names)==len(files),"Duplicate member name")
    return names


def verify(root: Path):
    hashes = {}
    for item in PINS["energy"]["files"]:
        raw = (root/item["filename"]).read_bytes()
        require(len(raw)==item["size"] and sha(raw)==item["sha256"] and
                "md5:"+hashlib.md5(raw,usedforsecurity=False).hexdigest()==item["checksum"],"Zenodo mismatch")
        hashes[item["filename"]] = sha(raw)
    path = root/"mobility.zip"
    hashes[path.name] = sha(path.read_bytes())
    with ZipFile(path) as z:
        files = members(z)
        require(set(files)=={r["filename"] for r in PINS["mobility"]["files"]},"Unexpected inventory")
        for row in PINS["mobility"]["files"]:
            f = files[row["filename"]]
            require(f.file_size==row["size"] and sha(z.read(f))==row["sha256"],"Member mismatch "+f.filename)
    return hashes
