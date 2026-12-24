# Three-minute operator review

Start with the [README setup](../README.md) complete. Launch Streamlit on localhost. The demo is offline after setup. Keep the research release on hold.

| Time | Action and narration |
|---|---|
| 0:00–0:25 | Open **Operator review**. Point out the release hold, the synthetic rejection and the station evidence warning. These are independent decisions. |
| 0:25–0:55 | Read the hypothetical KPI comparison. Served traffic falls from 100% to 85.01%, exceeding the 2 percentage point allowance. Fifth-percentile throughput falls by 14.99 Mb/s against 0.15 allowed. Download the incident JSON. |
| 0:55–1:25 | Open **Reliability Audit**, choose **REJECT**, **reduced**, then **guided-00-06-reduced**. Highlight UE 2 at seconds 20–22. Explain that one remaining arrival still triggers a failure. Switch to **INSUFFICIENT EVIDENCE** to show the changed-byte control. The gate refuses a verdict. |
| 1:25–1:55 | Open **Measured traces**, choose **energy** and move the report slider. Show one measured equipment total, the fitted value, its band and a prediction miss. These are observations from shared meters. This view compares the earlier regression models. |
| 1:55–2:30 | Return to **Operator review** and select **Unfamiliar stations**. The separate aggregate model covers 68.64% with a 42.30 Wh band. The wider 86.74 Wh band covers 96.77% overall but only 87.09% at the weakest station. All four stations lack calibration history. Switch to **Later observations** to show the 20 unsupported loads. |
| 2:30–3:00 | Scroll to the hypothetical all-on comparison. Explain that matching a volume cannot establish equipment equivalence. No cell savings follow. Download the calibration report. Close with the next experiment, an authorized matched-equipment study with fresh stations and direct state telemetry. |

For a terminal replay from the source root, run `python release_evidence.py`. Verification succeeds when the stored synthetic rejection reproduces. The standalone policy gate returns exit 1 for the same breach. See the [incident command](AUDIT.md).
