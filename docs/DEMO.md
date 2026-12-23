# Reproduce Prism District

Follow the [quick start](../README.md) in an empty checkout. If needed on Ubuntu, install `python3.12-venv`, `llvm` and `fonts-dejavu-core`. The CPU demo command is `python demo.py`. No legacy bootstrap, urban dataset or saved model is needed.

## Inputs and outputs

- `synthetic.py` builds a 36 m street lattice with 60 occupied lots and four open lots, plus setbacks and rooftop structures. The ground extends beyond the receiver grid. A local pseudorandom generator varies building dimensions. All coordinates are fictional metres.
- Geometry and ray seeds are 125 for training and 904 for evaluation. The layouts share street structure and transmitter positions. These are two variants of one procedural family. The model seed is 42. The two XML scenes and NPZ maps are generated locally in `demo-output/`.
- The Sionna RT solver uses an LLVM CPU backend, 300,000 samples per transmitter, maximum depth three, 3.5 GHz and 20 MHz. Three isotropic vertically polarized transmitters illuminate a 200 m square receiver plane at 1.5 m. Cell centers run from −98 to +98 m at 4 m spacing.
- The model estimates next-sample SINR below 0 dB or missing, using four RSS and SINR measurements through the current sample and current neighbor observations. Training uses only the training map. The independent repeat refits the same model configuration on the same map. All policies are evaluated on the second map.
- Each run records a schema-2 manifest with dataset and code hashes, seeds, package versions, run and baseline IDs, configuration, thresholds, metrics and check digests. The three experiment directories contain CSV, JSON and replay files. Use only trusted local artifacts.
- The scene XML and generated radio-map NPZ files matched byte for byte across two local installations in the release audit. Different CPUs, package versions and sampling implementations can change floating-point outputs. Timings and timestamps naturally vary.

## Console tour

**Overview** shows tower positions, counts and gate history. At 0.5× load with row scans the saved baseline has 295 grid cells with at least two healthy towers. Overlap covers the entire 50 × 50 grid. Each policy panel spans 50 lines, two directions and 45 samples.

![Synthetic experiment overview](prism/overview.png)

**Digital Twin** switches between oblique and top-down orthographic views. Inspect bare terrain at zero opacity. The translucent grid projects receiver-plane power through roofs. The white line and ring show scan and sample positions. An upward ray intersection is only an overhead diagnostic. Use the scan slider, direction toggle and playback controls to see the five policy choices.

**Benchmarks** compares strongest RSS, hysteresis, reactive rescue, sticky retention and predictive control. The dashed frontier uses handovers and P5 finite SINR. Color shows low-SINR counts, with missing samples reported separately. Reliability points show nonempty probability bins. The diagonal indicates perfect calibration.

![Real benchmark dashboard for the fictional layout](prism/benchmarks.png)

For each tower, SINR divides its received watts by thermal noise at 293 K plus the sum of other towers' watts scaled by 1, 0.5 or 0.25. A positive noise floor at full simultaneous interference permits at most one healthy tower at the 0 dB threshold. The partial-load cases do not model scheduling.

**Regression Gate** compares 5 policies × 3 loads × 2 scan axes. Each check is a panel, with a failure if any configured tolerance is exceeded. The baseline self-check validates consistency. Repeat passed 30/30. Candidate failed 4/30, all predictive P5 SINR losses at partial load. Select a failure and expand the evidence panel to download the original checks. A decrease in P5 or increase in any event count is a loss. The example's `limits.json` permits 0.000001 dB P5 loss and no count increase.

## Verify and recapture

After generation, run these commands in the same environment.

```bash
python ci_smoke.py
python verify_dashboard.py
python verify_geometry.py
python verify_server.py
```

The smoke runner rejects missing, failed or skipped required tests. Archive-only tests are intentionally skipped in clean checkouts. The server health check runs on loopback and stops automatically.

Optional screenshot reproduction uses a local Chromium browser with Playwright. Install browser libraries on minimal Linux hosts if needed.

```bash
python -m pip install playwright==1.66.1
python -m playwright install chromium --only-shell
python capture_console.py
```

The script starts the synthetic console on loopback, replaces the four PNGs in `docs/prism/`, exercises playback and camera switching, checks both evidence downloads and stops the server. It explicitly selects demo mode. The old archive remains outside the public workflow. For local archival work only, `python -m streamlit run dashboard.py -- --archive` selects the separate historical run directory.
