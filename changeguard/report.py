"""Summarize saved evidence without modifying the experiment."""
import json
from pathlib import Path

import pandas as pd

from .replay import read_bundle
from .study import ROOT,frozen


def report(root: Path=ROOT) -> str:
    plan = frozen(root)
    data = pd.read_csv(root/"benchmark.csv")
    metrics = ["served_pct","served_mbit","rejected_mbit","p05_mbps","p05_user_mbps",
               "interruption_ue_s","low_ue_s","missing_ue_s","handovers","energy_wh"]
    groups = data.groupby("policy")
    text = ["# ChangeGuard · offline evaluation",
            "Prism District | Sionna RT CPU | Synthetic UEs | Modeled traffic, service and energy",
            "## Equally weighted panel means",
            "| KPI | Always | Fixed | Guarded |","|---|---:|---:|---:|"]
    for metric in metrics:
        text.append("| "+metric+" | "+" | ".join(f"{groups.get_group(m)[metric].mean():.4f}"
                     for m in ("always","fixed","guarded"))+" |")
    text.append("\nP5 user is the tail across UE active-time means. P5 Mbps pools active UE-seconds.")
    text.append("## Paired sensitivity across geometry seeds")
    text.append("Mean ± sample SD of candidate minus always-on, after averaging traffic and shock variants per geometry. Descriptive only.")
    text += ["| Candidate | Served (pp) | Energy (Wh) | Failed panels |","|---|---:|---:|---:|"]
    for mode in ("fixed","guarded"):
        a,b = (groups.get_group(k).groupby("geometry")[metrics].mean() for k in ("always",mode))
        d = b-a
        row = groups.get_group(mode)
        text.append(f"| {mode} | {d.served_pct.mean():+.3f} ± {d.served_pct.std():.3f} | "
                    f"{d.energy_wh.mean():+.3f} ± {d.energy_wh.std():.3f} | {row.failed.notna().sum()}/{len(row)} |")
    text += ["## Search outcomes",
             f"Each trial has {plan['search']['budget']} paired evaluations. A pair uses two policy simulations. Reduction and verification are additional.",
             "| Candidate | Method | Hit rate | Mean pairs to hit, capped | Violating pairs | Policy simulations |",
             "|---|---|---:|---:|---:|---:|"]
    for mode in ("fixed","guarded"):
        for strategy,stats in json.loads((root/mode/"summary.json").read_bytes()).items():
            text.append(f"| {mode} | {strategy} | {stats['discovery_rate']:.0%} | "
                        f"{stats['capped_mean_pairs']:.3f} | {stats['violating_pairs']} | {stats['policy_runs']} |")
    for mode in ("guarded","fixed"):
        if not (root/mode/"replay.zip").exists():
            continue
        obj = read_bundle(root/mode/"replay.zip")
        text += [f"## {mode.title()} · reduced replay",
                 f"Target {obj['provenance']['target']}. {len(obj['original_events'])} → {len(obj['events'])} events. Single-event deletion only.",
                 "","| UE | Start (s) | Duration (s) | Demand (Mb/s) |","|---|---:|---:|---:|"]
        for e in obj["events"]:
            text.append(f"| {e['ue']} | {e['start']} | {e['duration']} | {e['mbps']} |")
        text += ["","| Breach | Candidate − always | Allowed loss |","|---|---:|---:|"]
        for k in obj["result"]["failed"]:
            text.append(f"| {k} | {obj['result']['delta'][k]:+.4f} | {plan['max_loss'][k]} |")
    return "\n".join(text)+"\n"


if __name__=="__main__":
    print(report(),end="")
