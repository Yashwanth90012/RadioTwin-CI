# RadioTwin CI · ChangeGuard v2

**Research candidate · public release on hold.** [Release report](docs/RC.md) · [Three-minute walkthrough](docs/OPERATOR_DEMO.md)

**[Watch the narrated demo · 4:55 · MP4, 50 MB](https://raw.githubusercontent.com/Yashwanth90012/RadioTwin-CI/dev/changeguard-v2/docs/changeguard-demo/RadioTwin-CI-ChangeGuard-Official-Demo.mp4)** · [Transcript](docs/changeguard-demo/narration.md) · [Subtitles](docs/changeguard-demo/subtitles.srt) · [Results](docs/changeguard-demo/final-report.md) · [Reproduction and dataset credits](docs/changeguard-demo/demo-reproduction.md)

[![ChangeGuard demonstration by Yashwanth Puligilla](docs/changeguard-demo/thumbnail.png)](docs/changeguard-demo/RadioTwin-CI-ChangeGuard-Official-Demo.mp4)

This public branch is for research review only. Security and licensing clearance remain pending. Keep the console on loopback with trusted inputs.

ChangeGuard tests proposed radio sleep policies offline. Compare a candidate with always-on service, replay a failing traffic pattern and inspect how much evidence supports a model estimate. The console has no deployment interface.

**Both sleep policies failed.** In fictional Prism District the fixed policy breached limits in 24/24 scenarios and the guarded policy in 23/24. On a separate synthetic challenge they failed 72/288 and 144/288 comparisons respectively. On measured telemetry, the aggregate energy model lacked calibration history for every unfamiliar station. These findings answer separate questions.

```mermaid
flowchart LR
  A[Zenodo meters] --> B[15-minute equipment totals]
  B --> C[Load fit and transfer checks]
  D[Mendeley O-RAN reports] --> E[Next-report validation]
  F[Prism or analytical scenarios] --> G[Paired policy replay]
  G --> H[KPI gate]
  C --> I[Read-only console]
  E --> I
  H --> I
```

## Run the operator review

From a new source checkout on Ubuntu with Python 3.12 and curl. Network access is needed for installation and public datasets. Review the [open dependency advisory](docs/RC.md) first. Use trusted files locally.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -m pip install --upgrade pip==26.3.1
python -m pip install -r requirements-core.txt -r requirements-console.txt
python -m pip check
python -m changeguard.audit freeze
python -m changeguard.audit run
python -m changeguard.audit verify
python -m changeguard.audit controls
python -m changeguard.audit_report
python -m measured fetch
python -m measured run
python bridge.py
python ci_smoke.py
python verify_review.py
python -m streamlit run dashboard.py --server.address 127.0.0.1
```

Open [localhost](http://127.0.0.1:8501) and choose **Operator review**. Existing studies are write-protected by the generation commands. To inspect an existing build, run `python release_evidence.py` and the Streamlit command. Missing or changed evidence withholds the corresponding decision.

## Evidence guide

| View | What it establishes |
|---|---|
| [Operator review](docs/RC.md) | Equipment-level estimates and uncertainty at 15-minute resolution. No intervention effect. |
| [Measured traces](docs/MEASURED.md) | Real telemetry and prediction errors. Raw inputs and derived files stay local. |
| [Reliability Audit](docs/AUDIT.md) | A synthetic counterexample, its active UEs, losses, limits and reproducible JSON. |
| [ChangeGuard](docs/CHANGEGUARD.md) | Fictional road network, traffic, energy assumptions, random and guided search. |
| [Prism demo](docs/DEMO.md) | Original geometry, benchmarks and v1 regression controls. |
| [AODT](docs/AODT.md) | Optional 1.6 configuration validation. Worker unavailable. |

For the full CPU simulation, install LLVM and DejaVu fonts, then `python -m pip install -r requirements.txt`. Run `python demo.py` and the [study 1 commands](docs/CHANGEGUARD.md) in a fresh workspace. The [CPU workflow](.github/workflows/cpu.yml) lists the verification order. Manual workflow dispatch also requests the public datasets.

## Earlier studies and attribution

## RadioTwin CI v1.0 · retained demo

Test changes to wireless handover policies against a saved baseline. Generate radio maps on CPU, train a next-step risk predictor and inspect exactly which metrics cross a regression threshold.

**Prism District is fictional.** The public demo builds both layouts from original, seeded geometry. It requires no geographic dataset, archived model or GPU.

![Prism District, a fictional three-tower simulation with a synthetic grid scan](docs/prism/digital-twin.png)

[Demo guide](docs/DEMO.md) · [Attribution](docs/ATTRIBUTION.md) · [v1.0 source inventory](docs/RELEASE.txt)

### Standalone v1 setup

Tested with Python 3.12 on Ubuntu 24.04 under WSL. Install LLVM and DejaVu fonts if missing. Start in a fresh checkout.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -m pip install --upgrade pip==26.3.1
python -m pip install -r requirements.txt
python -m pip check
python ci_smoke.py
python demo.py
python -m streamlit run dashboard.py -- --demo
```

Open [localhost:8501](http://127.0.0.1:8501). Select **Regression Gate**, then **candidate** to inspect a failing change or **repeat** to inspect an independent retraining pass. The demo expects the negative control to fail. It leaves all output in a new, ignored `demo-output/` directory and refuses to overwrite it. To regenerate, use a fresh checkout.

### What the demo measures

```mermaid
flowchart LR
  A[Seeded boxes] --> B[Sionna RT on LLVM]
  B --> C[RSS and float64 SINR]
  C --> D[Training scans and risk model]
  C --> E[Evaluation scans]
  D --> F[Five policies]
  E --> F
  F --> G[Metrics and regression gate]
  G --> H[Streamlit replay]
```

The v1.0 repeat passed 30/30 checks. Increasing the switching cost from 0.25 to 0.50 failed four fifth-percentile SINR checks. The first failure below saved 42 handovers but lost 1.034 dB of tail SINR.

![Computed baseline and candidate deltas in the synthetic demo](docs/prism/regression-failure.png)

For half-load row scans the predictive policy made 584 switches versus sticky's 562, with P5 SINR of 2.656 versus 2.392 dB. Both recorded 2 low and 80 missing samples. These are 4,500 correlated grid steps on one evaluation layout. They do not establish general controller superiority.

### Archived research, separate from the demo

Source — RadioTwin CI experiment 1, private frozen report and benchmark CSVs. The Munich diagnostic recorded Brier loss of 0.0887 versus 0.1382 for persistence with the original classifier. Training and validation shared geometry. In the subsequent frozen Paris Étoile evaluation, half-load row scans showed predictive versus sticky P5 SINR of 1.68 versus 1.10 dB, with 213 versus 193 handovers and 14 versus 5 immediate reversals. At full interference their decisions agreed. Forecast improvements did not establish better overall control.

Those simulations used [Sionna RT](https://nvlabs.github.io/sionna/rt/api/radio_map_solvers.html) example scenes based on © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The archive, models, scene assets and historical screenshots are excluded. The commands above reproduce only the fictional demo.

### v1 scope

Synthetic scans may pass through buildings. Interference scaling is a proxy for traffic load. There is no scheduler, handover execution delay, validated route or field measurement. Batch timing excludes feature preparation and control. See the [guide](docs/DEMO.md) for units, seeds and verification.

[Apache-2.0](LICENSE) is proposed for original code only, pending owner approval. RadioTwin CI is independent and is not affiliated with, sponsored by or endorsed by NVIDIA, the Sionna project or the OpenStreetMap Foundation. No deployment or standards certification is claimed.
