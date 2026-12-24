import argparse
from pathlib import Path
from .source import ROOT,fetch

parser = argparse.ArgumentParser(description="Observational validation only")
parser.add_argument("command",choices=["fetch","run"])
parser.add_argument("--root",type=Path,default=ROOT)
parser.add_argument("--out",type=Path)
args = parser.parse_args()
if args.command=="fetch":
    fetch(args.root)
else:
    from .study import run
    run(args.root,args.out or args.root/"study")
