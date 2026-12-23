# RadioTwin CI v1.0

Test changes to wireless handover policies against a saved baseline. Generate radio maps on CPU, train a next-step risk predictor and inspect exactly which metrics cross a regression threshold.

**Prism District is fictional.** The public demo builds both layouts from original, seeded geometry. It requires no geographic dataset, archived model or GPU.

![Prism District, a fictional three-tower simulation with a synthetic grid scan](docs/prism/digital-twin.png)

[Demo guide](docs/DEMO.md) · [Attribution](docs/ATTRIBUTION.md) · [Source inventory](docs/RELEASE.txt)

## Quick start

Tested with Python 3.12 on Ubuntu 24.04 under WSL. Install LLVM and DejaVu fonts if missing. Start in a fresh checkout.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -m pip install -r requirements.txt
python -m pip check
python ci_smoke.py
python demo.py
python -m streamlit run dashboard.py -- --demo
```

Open [localhost:8501](http://127.0.0.1:8501). Select **Regression Gate**, then **candidate** to inspect a failing change or **repeat** to inspect an independent retraining pass. The demo expects the negative control to fail. It leaves all output in a new, ignored `demo-output/` directory and refuses to overwrite it. To regenerate, use a fresh checkout.

## What the demo measures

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

## Archived research, separate from the demo

Source — RadioTwin CI experiment 1, private frozen report and benchmark CSVs. The Munich diagnostic recorded Brier loss of 0.0887 versus 0.1382 for persistence with the original classifier. Training and validation shared geometry. In the subsequent frozen Paris Étoile evaluation, half-load row scans showed predictive versus sticky P5 SINR of 1.68 versus 1.10 dB, with 213 versus 193 handovers and 14 versus 5 immediate reversals. At full interference their decisions agreed. Forecast improvements did not establish better overall control.

Those simulations used [Sionna RT](https://nvlabs.github.io/sionna/rt/api/radio_map_solvers.html) example scenes based on © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The archive, models, scene assets and historical screenshots are excluded. The commands above reproduce only the fictional demo.

## Scope

Synthetic scans may pass through buildings. Interference scaling is a proxy for traffic load. There is no scheduler, handover execution delay, validated route or field measurement. Batch timing excludes feature preparation and control. See the [guide](docs/DEMO.md) for units, seeds and verification.

[Apache-2.0](LICENSE) is proposed for original code only, pending owner approval. RadioTwin CI is independent and is not affiliated with, sponsored by or endorsed by NVIDIA, the Sionna project or the OpenStreetMap Foundation. No deployment or standards certification is claimed.
