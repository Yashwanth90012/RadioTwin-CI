# ChangeGuard v2 · local research release candidate

**Public release HOLD.** One dependency advisory and rights approval remain open. **Policy REJECT** for both synthetic candidates. **INSUFFICIENT EVIDENCE** for transferring the aggregate calibration to unfamiliar stations. Nothing in this study establishes real savings or an intervention effect.

## What changed

The [operator review](OPERATOR_DEMO.md) verifies the measured inputs, scored rows, fitted report, frozen challenge inventory and selected incident against local reference hashes. It recomputes the selected synthetic replay. A missing or changed input withholds the affected result. Hashes depend on trusted source pins and are not signatures. The review covers one linked incident. Run the full audit verifier for all evidence.

The [aggregate plan](../bridge-plan.json) fixes the calibration choices. Previously inspected stations and periods were reused. All results are exploratory. No tuning or selection was performed on the frozen evaluation cohort. The original [measured models](MEASURED.md), [Prism studies](CHANGEGUARD.md) and [challenge](AUDIT.md) are intact.

## Calibration boundary

Use [Zenodo Dataset 01](https://doi.org/10.5281/zenodo.17815388), Lehoczký et al., [data descriptor](https://doi.org/10.1038/s41597-026-07723-0), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes here comprise aggregation, selection, regression, evaluation and visualization. The [measured report](MEASURED.md) records full attribution and missing-data checks.

For stations with three reported sectors, sum three distinct radio readings and one Baseband 02 reading per quarter hour. Match the shared LTE/NR meters before summing. Add reported 4G/5G uplink and downlink volumes in MB. Fit nondecreasing isotonic regression to 23,157 development intervals before October 17, 2023. This estimates simultaneous consumption in Wh per 15 minutes. It cannot resolve subinterval dynamics or separate equipment contributions. Boundary clipping is diagnostic and unsupported loads withhold.

Calibrate on 5,472 intervals from October 17–19. From October 20 onward score 9,860 later observations at 19 familiar stations and 2,076 at four reserved stations. The additional equipment filter explains the smaller familiar cohort than in observational-1. Earlier reserved data remain unused. All diagnostics include withheld observations.

| Cohort | Model | MAE (Wh) | RMSE (Wh) | Bias (Wh) |
|---|---|---:|---:|---:|
| Familiar | Aggregate fit | 10.07 | 13.50 | +0.87 |
| Familiar | Illustrative all-on | 136.06 | 138.38 | −136.06 |
| Unfamiliar | Aggregate fit | 16.33 | 20.79 | +4.76 |
| Unfamiliar | Illustrative all-on | 131.05 | 134.83 | −131.05 |

Bias is estimate minus observation. The large illustrative discrepancy includes equipment and model mismatch. It cannot be interpreted as a reducible energy budget.

### Uncertainty and withholding

Each symmetric interval uses a 90th percentile absolute residual rounded up to an observed order statistic. Pooled uses all calibration rows. Worst site takes the maximum station-specific quantile. The transfer guard takes the larger of that maximum and the maximum quantile from leaving out each development station in turn, refitting on the rest. The latter added no width. These are empirical sensitivity checks, with no distribution-free transfer guarantee.

| Method | Full width (Wh) | Familiar coverage | Unfamiliar coverage | Worst unfamiliar station |
|---|---:|---:|---:|---:|
| Pooled | 42.30 | 90.28% | 68.64% | 4.62% |
| Worst site | 86.74 | 99.07% | 96.77% | 87.09% |
| Transfer guard | 86.74 | 99.07% | 96.77% | 87.09% |

Apply the equipment and interval check, require at least ten calibration stations with 96 samples each, 96 at the station in question, training-range support and at least five training stations in the 500 MB bin. These are research safeguards, not operator standards. The rule withholds 20 familiar observations and all 2,076 unfamiliar ones. Four stations are too few for confident transfer claims. Supported estimates are descriptive only.

### Simulation comparison

The [bridge](../bridge.py) runs four new, complete 900-second always-on simulations with nine balanced constant-demand users, fixed strong serving links and three cells. Traffic rates are 0.1, 1, 3 and 5 Mb/s per user. Each simulation cross-checks the all-on expression `3 × 0.25 × (105 + 42 × min(1, 8 × MB / (900 × 3 × 18)))` Wh under capacity-limited balanced service. These are existing model assumptions. No second-scale power was estimated from meters.

The simulator serves 101.25–5,062.50 MB and consumes 79.28–105.00 illustrative Wh. Comparing the fitted curve at those numeric volumes is a sensitivity exercise. There is no verified mapping between simulated service, the PM traffic definition and the measured three-radio/baseband system. All four comparisons withhold transfer. The report includes ±25% scaling of illustrative awake and service coefficients, a chosen stress range without statistical meaning. Baseband allocation, sleep power, wake power and wake delay remain uncalibrated. For future sensitivity testing retain the original 14 W, 130 W and 3 s scenario assumptions, with illustrative ranges 10.5–17.5 W, 97.5–162.5 W and 1–5 s. No intervention range was fitted or validated here.

The 40-second reduced incident and 48-second Prism panels are separate. They are never scaled to 15 minutes or rescored by the fitted model. The guarded incident lost 14.9934 percentage points of served demand against 2 allowed and 14.9935 Mb/s of active UE-second p05 against 0.15 allowed. Both sleep candidates still fail, guided discovery is specific to the engineered gap family, and measured mobility still favors linear regression over boosting on MAE. AODT remains CONFIG_VALIDATED / WORKER_UNAVAILABLE.

## Release checks

| Check | Local evidence |
|---|---|
| CPU reproduction | Isolated Python 3.12 environment, dependency checks, Prism regeneration, both studies, gate CLI, server and Streamlit checks. New clean run matched the original challenge index and every measured study file. The updated candidate source was then tested in the same export and reproduced the aggregate CSV and report byte for byte. |
| Tests | 49 discovered locally, 48 passed, one schema-2 artifact skip. Clean final suite passed 43 with six local archive skips. All seven synthetic Parquet tests passed. All 32 controls matched CLI outcomes. Valid replays 1,395, invalid cases withheld 16. |
| Integrity | 306 protected files unchanged. v1.0.0 still points to d956e2d3d00e30c322309945b5f99f7105dc3399. Calibration report SHA-256 ddc64d9a8dc06aac49f44426b8f8d9b5702a4f7d34401bfb739bda186e241ec7. |
| CI | YAML parsed locally, read-only contents permission, credential persistence disabled and upstream [checkout](https://github.com/actions/checkout/releases/tag/v7.0.1) and [setup-python](https://github.com/actions/setup-python/releases/tag/v7.1.0) release commits pinned. Hosted workflows remain unexecuted. Manual dispatch uses publisher downloads and strict reference pins. Machine-specific serialization differences may withhold verification. |
| Source | Candidate inventory covers tracked plus nonignored files. No raw measurements, caches, third-party scenes or generated studies included. A pattern scan and 27 detect-secrets detectors covered source, four PNG metadata sets and 14 local notebook/checkpoint text and metadata sets. Review findings are pinned hashes. This is a scoped scan without assurance about all history or ignored binaries. |

### Security hold

The RC bootstrap and CPU workflow use pip 26.3.1 in an isolated environment. The historical environment remains intact. pip check passed. pip-audit 2.10.1 scanned 73 installed distributions, including pip, with no suppressed findings. Prior pip entries cleared. One finding remains on Pillow 13.0.0, CVE-2026-137940. The [upstream advisory](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9) identifies 13.1.0 as patched. [PyPI](https://pypi.org/project/Pillow/) and the configured index offered 13.0.0 at review time. The scan listed no fix. No project ImageMath calls were found. Streamlit and Matplotlib both require Pillow. Removing an optional viewer would leave the dependency installed. Keep inputs trusted and the application local. Recheck upstream, install a verified fixed wheel when available, update the pin and rerun the complete workflow and scan. No risk waiver is implied.

To repeat on an isolated build, run `python -m pip list --format=freeze > packages.txt`, then from a separate scanner environment run `pip-audit --disable-pip --no-deps -r packages.txt -f json -o advisories.json`. The list includes transitive dependencies. An advisory exits nonzero. Audit scope excludes operating-system libraries, Chromium, build tools and optional NVIDIA tooling. Runtime dependencies are inventoried, without a complete hash lock.

### Rights hold

One unsigned local history author was visible for the original commit. Uncommitted v2 files have no per-file authorship history. Git cannot establish legal ownership, employment rights or contributor consent. Owner confirmation of authorship, rights, documentation, screenshot reuse and the proposed original-code license remains required.

See [source attribution](ATTRIBUTION.md) and the [measurement sources](MEASURED.md). The proposed [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0) scope is original project code only, pending approval. Preserve applicable licenses, copyright and NOTICE, modification notices and attribution if redistributing dependencies. No wheels or runtime are bundled. Installed metadata and notices were inventoried, including Apache-2.0 PyArrow, Sionna RT, Streamlit and ISC ptyprocess. Streamlit declares its license via metadata. Review native and transitive notices separately before binary distribution. Keep [OSM-derived data](https://www.openstreetmap.org/copyright), historic renders, gated NVIDIA resources, raw files, models and derived traces local. CC BY 4.0 material requires attribution, license link and indication of changes. Neither data nor images become Apache-licensed by proximity.

## Reviewer files

The [README](../README.md) gives the CPU commands. Locally, rc-output contains source.sha256, scan.log, packages.txt, licenses.txt, advisories.json, tests.log, ci.log, review.log, transfer.png, later.png and aggregate/{report.json,scores.csv}. Run `sha256sum -c rc-output/source.sha256` from the root to check the candidate. The untracked inventory is a proposal, not a Git tree or signed release. No tag, remote push or publication was performed.
