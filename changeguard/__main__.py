import argparse
import json
from pathlib import Path
from .study import ROOT,freeze,benchmark
from .search import search
from .replay import replay


def main():
    p = argparse.ArgumentParser(description="Offline ChangeGuard")
    p.add_argument("action",choices=("freeze","benchmark","search","replay"))
    p.add_argument("--out",type=Path,default=ROOT)
    p.add_argument("--policy",choices=("fixed","guarded"),default="guarded")
    p.add_argument("--bundle",type=Path)
    a = p.parse_args()
    if a.action=="freeze":
        freeze(a.out)
    elif a.action=="benchmark":
        benchmark(a.out)
    elif a.action=="search":
        search(a.out,a.policy)
    else:
        print(json.dumps(replay(a.bundle or a.out/a.policy/"replay.zip")))


if __name__=="__main__":
    main()
