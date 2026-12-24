# ChangeGuard · offline validation study 1

**Recommendation — reject both sleep policies under the frozen plan.** This CPU experiment uses fictional Prism District scenarios, with synthetic UEs and offered traffic. It is a reproducible software test for engineers to inspect before any lab integration. No traffic, maps, power measurements, telemetry or acceptance criteria came from Jio, Airtel or any other operator.

## Reproduce

Tested on Python 3.12, Ubuntu WSL, LLVM, Sionna RT 2.2.1 and Mitsuba 3.9.1. Install LLVM and DejaVu fonts on a new Linux host. No credentials, GPU, AODT client, v1 demo run or private dataset is needed.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -m pip install -r requirements.txt
python -m pip check
python ci_smoke.py
python -m changeguard freeze
python -m changeguard benchmark
python -m changeguard search
python -m changeguard search --policy fixed
python -m changeguard replay --bundle guard-output/guarded/replay.zip
python -m changeguard replay --policy fixed
python -m changeguard.report > guard-output/report.md
python verify_evidence.py
python verify_guard.py
python -m streamlit run dashboard.py
```

In the console choose **ChangeGuard**. Switch between guarded and fixed controllers, the reduced example, the original and any of the 24 panels. Coral marks new low or missing samples or reduced delivered service relative to always-on. These are locations contributing to a panel-level loss. Playback starts two seconds before the first affected sample. Download the ZIP, benchmark CSV, search trials and exact event lists for review. Optional `python capture_guard.py` tests a real Chromium browser using the Playwright installation described in [the demo guide](DEMO.md). The screenshot stays under guard-output.

For an offline process gate, run each separately. A complete pass returns 0 for lab review only. A violation returns 1 and incomplete or inconsistent evidence returns 2. Both commands below returned 1. CI tests correct detection of these negative cases, so a successful test job is not policy approval.

```bash
python -m changeguard.gate --policy guarded
python -m changeguard.gate --policy fixed
```

The freeze command exclusively creates the output directory and records package versions, plan, UTC time, engine hashes and configuration digest. Benchmark and search refuse changed sources or limits. Use a fresh checkout for another full study, or give freeze, benchmark, search and gate a common fresh `--out` directory. The console, report and integration scripts use the default guard-output. Never edit earlier evidence to accommodate a changed policy.

## Predeclared comparison

The versioned [guard.json](../guard.json) input had SHA-256 `092e82cc145787abc9db0797ce02a3554ae34bb9269e6f10cbeb4b49ba743115` before evaluation. The same limits, traffic and seeds were used for the replay-order correction and report-only per-user percentile. No archive experiment was changed.

| Candidate loss relative to always-on | Allowed per 48 s panel |
|---|---:|
| Drop in served demand fraction | 2 percentage points |
| Drop in P5 active UE-second throughput | 0.15 Mb/s |
| Additional interrupted service | 3 UE·s |
| Additional finite low SINR | 6 UE·s |
| Additional missing estimates | 0 UE·s |
| Additional handovers | 8 |
| Additional modeled energy | 0.5 Wh |

Any excess fails a panel. Lower energy cannot compensate for a service violation. Thresholds are illustrative engineering choices. An operator must supply its own objectives and risk margins before a lab trial.

## Model contract

1. **Radio and motion.** The [Prism generator](../synthetic.py) uses four geometry seeds 2101–2104, also used as their ray seeds. At 3.5 GHz the [Sionna RT solver](https://nvlabs.github.io/sionna/rt/api/radio_map_solvers.html) computes three 50 × 50 power rasters with 300,000 samples per transmitter and depth three. We reuse these static, 4 m cell powers. Each path follows a connected lane offset 2 m from street center, with 4 m movement per one-second tick, at 1.5 m height. Exact axis-aligned building intersections, continuous linear pairwise separation of at least 1 m and sampled overhead masks are checked. No real road access, vehicle dynamics, Doppler or continuous RF interpolation is assumed.
2. **Traffic.** Cross four layouts with three traffic seeds (401, 509, 617) and two regimes. Mobility seed is traffic seed plus 100000. Ten terminals have timestamped, additive rectangular Mb/s arrivals. In shock panels all ten additionally request 10 Mb/s each from seconds 24–29, exceeding 54 Mb/s aggregate installed capacity. One-second demand expires immediately. Rejected Mbit is demand minus service. No queueing, buffering, TCP feedback or packet-latency estimate is included.
3. **Control.** All cells begin on. T1 is a coverage anchor. T2 and T3 can sleep instantly and wake after three whole ticks. Both candidate policies use the current strongest-cell demand, assuming a continuously available reference map including sleeping locations. Fixed switches at 2 Mb/s. Guarded uses the causal forecast `D(t) + 3 × max(0, D(t) − D(t−1))` per tower. It wakes for positive forecast demand and requests all cells if summed forecast exceeds 75% of one cell's capacity. Sleep needs five empty samples and at least 1 dB estimated backup SINR for every busy UE. This is a trend heuristic, independent of the v1 classifier. It cannot anticipate a new burst after silence.
4. **Service.** Each busy UE selects the best finite SINR from ON cells. Every ON and waking tower contributes full simultaneous interference even when idle. Sleeping towers contribute none. The denominator directly sums the other two powers plus thermal noise at 293 K across 20 MHz. The assumed schedulable share is 10 MHz. The per-UE full-airtime ceiling is the smaller of 18 Mb/s and 10 × log2(1 + linear SINR). Scale all requests in each cell by the reciprocal of the maximum of 1, total requested airtime and total requested rate divided by 18. Both airtime and capacity are bounded. This idealized fluid model can deliver small positive traffic at poor SINR.
5. **Accounting.** Only active samples enter low, missing and throughput counts. Low means a finite serving SINR below 0 dB. No positive serving estimate counts as missing. Interruption sums UE-seconds of zero delivery under demand. Missing and interruption coincide in this study but are computed independently. P5 UE-second pools active samples. P5 UE mean gives one observation per UE with traffic, its mean over active seconds. Only the former was gated. Handovers count consecutive valid serving changes, excluding returns from idle or missing. The illustrative cell model draws 105 W plus 42 W times allocated airtime when ON, 14 W asleep and 130 W during wake. Sum watt-seconds over towers and divide by 3600. No site overhead, measured device power, signaling stalls or real operator costs are modeled.

## Observed offline results

Each panel has equal weight. Served percentage is averaged per panel, so dividing the mean served volume by mean offered volume gives a different statistic.

| Panel mean | Always-on | Fixed | Guarded |
|---|---:|---:|---:|
| Served (%) | 78.61 | 49.72 | 70.73 |
| Served (Mbit) | 379.50 | 235.82 | 329.41 |
| Rejected (Mbit) | 184.50 | 328.18 | 234.59 |
| P5 UE mean (Mb/s) | 1.279 | 0.685 | 1.131 |
| P5 active UE-second (Mb/s) | 0.500 | 0.00087 | 0.407 |
| Low SINR (UE·s) | 10.50 | 44.75 | 17.96 |
| Missing (UE·s) | 0 | 12.13 | 1.17 |
| Interruption (UE·s) | 0 | 12.13 | 1.17 |
| Handovers | 16.38 | 25.13 | 19.83 |
| Energy (Wh) | 4.482 | 3.412 | 4.269 |
| Failed panels | Reference | 24/24 | 23/24 |

Guarded lost 7.886 ± 0.842 percentage points of service while consuming 0.213 ± 0.039 Wh less per panel than always-on. These are means and sample SDs over four geometry seeds after averaging traffic and shock variants per geometry. The street lattice is shared. This is descriptive variation rather than population inference. During shocks the baseline itself served only 57.27% on average versus 47.67% for guarded. Passing a relative comparison could still leave inadequate absolute service.

## Bounded failure search

For each candidate, both strategies receive eight paired trials, each with 12 evaluated event lists. Trials 8100–8107 rotate over the same four layouts with identical mobility within each pair. Every proposal is evaluated on both policies, giving 192 policy simulations per strategy per candidate. Both continue through the budget after finding a failure. Initial draws and every fourth draw share seeds. Uniform random proposals contain seven bounded events. The guided heuristic keeps the largest score (served percentage point loss + 5 × P5 loss + excess interruption), moves an event near another arrival and doubles its rate up to 16 Mb/s. This search score never changes acceptance thresholds.

| Candidate | Strategy | Trials with failures | Violating proposals | Mean pairs to first failure | Mean policy runs to first failure |
|---|---|---:|---:|---:|---:|
| Guarded | Random | 8/8 | 77/96 | 1.250 | 2.50 |
| Guarded | Guided | 8/8 | 89/96 | 1.125 | 2.25 |
| Fixed | Random | 8/8 | 96/96 | 1 | 2 |
| Fixed | Guided | 8/8 | 96/96 | 1 | 2 |

The median was one pair in all arms. Seven guarded trials failed on the common first proposal. The eighth took three random versus two guided proposals. Discovery saturated. This is weak evidence for a general search advantage. Mutations are correlated and violating proposal counts do not measure unique root causes.

**Guarded counterexample.** Trial 8100, layout 2101, guided proposal 9. Single-event deletion reduced seven events to three. U1 requests 2 Mb/s at second 8 for 14 seconds. U2 and U5 each request 8 Mb/s at second 43 for five seconds. The controller adds nine low-SINR UE-seconds (limit six), adds three missing UE-seconds and loses 49.95 percentage points of served demand, while reducing modeled consumption by 1.216 Wh. The fixed case reduced seven events to two. Deletion restarts after each successful removal. No single remaining event can be dropped while preserving the **named low-SINR violation** under the same trajectories and duration. Global minimality, minimality for other violations and shortest duration are not established. Twelve guarded and seventeen fixed removal tests plus replay checks were outside search budgets.

## Evidence and boundaries

- `benchmark.csv` and `panels.json` provide metrics, inputs and per-second traces. Each policy subfolder contains trial CSV, every search proposal and delta, fixed sampled power inputs per trial, summary and reduced replay ZIP.
- ZIP files contain JSON only, with original and reduced events, paths and watts, versioned inputs, controller choices, both timelines, deltas and SHA-256 inventory. Replay with matching source and dependencies requires no original map, CUDA or worker. Hashes detect corruption but do not authenticate an untrusted producer. Use a trusted checkout and controlled input sizes.
- `verify_evidence.py` replays the complete study, validates path occupancy and sampled power against maps, regenerates proposals and verifies both bundles in isolated directories. The console recomputes gate decisions from saved evidence and never sends commands to a network.
- Next steps require authorized load and power traces, scheduler and wake-state calibration, explicit latency and availability objectives, independent geographies and held-out traffic, then lab shadow comparison. [AODT configuration and result checks](AODT.md) are a separate milestone. No worker, live network or standards conformance has been verified.
