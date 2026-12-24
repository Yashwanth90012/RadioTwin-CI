# Measured validation · observational-1

This CPU study tests two distinct questions. How well does reported traffic explain simultaneous equipment energy? How well can a receiver's next serving-cell SINR report be predicted from received reports? Neither archive records what would happen if ChangeGuard changed the policy. There are no calibrated simulation outputs or counterfactual savings in this study. Prism, Paris, ChangeGuard policy scores and gate limits remain separate.

## Reproduce

From the root on Ubuntu with Python 3.12 and curl, create a new environment if needed. The observational pipeline does not use Sionna, NVIDIA workers or private data.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pip install -r requirements-core.txt -r requirements-console.txt
python -m pip check
python -m measured fetch
python -m measured run
python -m unittest discover -s tests -p test_measured.py -v
python verify_measured.py
python -m streamlit run dashboard.py --server.address 127.0.0.1
```

Choose **Measured traces**. Existing users can skip setup and regeneration. For an independent repeat use `python -m measured fetch --root measured-output/repeat` and `python -m measured run --root measured-output/repeat`. The runner requires a new output directory. Optional `python capture_measured.py` needs Playwright and local Chromium.

The [pinned source inventory](../measured/sources.json) contains DOIs, original filenames, sizes and hashes. The fetcher verifies published Zenodo MD5 values plus locally pinned SHA-256, and the full list of Mendeley member sizes and publisher SHA-256 digests. The Mendeley individual download endpoints returned HTTP 403 during collection. The official aggregate download succeeded. ZIP container hashes may change if the publisher repacks identical files. Cached mismatches stop processing. Restore a trusted download in a new root.

The ignored study directory contains manifest.json (schema, missingness, ranges, inputs, model feature names, versions, seed and source/output hashes), metrics.csv (all errors, intervals and coverage), energy.png, mobility.png, paired predictions in energy.parquet and mobility.parquet, and events.parquet for handover context. Local re-download and CPU recomputation reproduced all study files byte for byte. The reviewed manifest SHA-256 was `1f64477a5a8d3f6fb0415212777a76ff90e6b3d74e1dd2463e5126462010b7a3`.

## Commercial energy telemetry

Peter Lehoczký, Matúš Turcsány, Laura Krajčovičová, Filip Zatroch, Marcel Kajan and Marek Galinski (2026), [Performance Management Counters from Live 5G, 4G and 2G Radio Access Network](https://doi.org/10.5281/zenodo.17815388), Dataset_01.zip and README. See the [Scientific Data descriptor](https://doi.org/10.1038/s41597-026-07723-0) for units and metering boundaries. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Transformations include filtering, joining, aggregation, regression, charts and time splits.

Two Baseband 02 CSVs cover LTE 2100 and NR 1800. Each has 151,026 rows, 19 fields and 25 site IDs, from 2023-03-03 08:30 to 2023-10-25 09:30 UTC with gaps. Each file has 3,574 missing radio readings and 3,556 missing baseband readings. Keys were unique and the shared meter columns matched exactly across technologies. Time is sorted before splitting. No gaps are interpolated.

For each site and 15-minute timestamp, sum one radio reading per sector, then add Baseband 02 once. Repeated baseband values must agree. This covers recorded equipment and excludes any unreported energy at the site. Add both technologies' DL and UL volumes in MB. Exclude the whole site interval if a required sector counter is missing, nonfinite, negative, or a meter is zero. Of 50,343 site intervals, 1,784 were unusable, including every interval for Site 135. All 24 usable sites had stable observed sector counts. Missing entire unreported devices cannot be detected.

Every fifth usable ID in numeric order (29, 91, 138 and 199) was reserved. On remaining stations train before October 17 (24,125 intervals), calibrate October 17–19 UTC (5,760) and test from October 20 (10,379). Reserved stations are tested only from October 20 (2,076). Earlier reserved observations are unused. Input features are four simultaneous volume counters and sector count. The mean is fitted on training values only. This estimates equipment consumption with load already known.

| Test cohort | Model | MAE (Wh) | RMSE (Wh) | Bias (Wh) | 90% coverage |
|---|---|---:|---:|---:|---:|
| Later, seen stations | Mean | 26.494 | 33.736 | −0.297 | 89.6% |
| | Linear | 11.769 | 15.761 | +1.096 | 90.1% |
| | Boosted | 8.751 | 11.406 | +0.297 | 88.9% |
| Later, unseen stations | Mean | 32.599 | 38.800 | +7.181 | 89.8% |
| | Linear | 17.558 | 21.663 | +3.455 | 75.7% |
| | Boosted | 14.295 | 17.845 | +1.829 | 66.0% |

The boosted MAE bootstrap ranges were 7.31–10.41 Wh and 7.51–23.29 Wh respectively. The same ±17.65 Wh band transferred poorly. Avoid using it for decisions at unseen sites without new validation.

## Mobility telemetry

Merim Dzaferagic and Marco Ruffini (2024), [Mobility Dataset from a 7.2 O-RAN deployment](https://doi.org/10.17632/khxgr6m8wz.1), version 1, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Transformations include JSON projection, temporal ordering checks, lag features, prediction and replay.

Six paired captures include 467,799 measurement records and 1,822 handover indications. The latter is a count of actual JSON lines, below the approximate catalog description. Source and target fields were present. Matching an event by UE token, capture and timestamp is contextual only. No verified handover success, throughput, physical route or enduring subscriber identity is assumed.

The October 19–21, 2022 capture clock is inferred as Unix nanoseconds and checked for monotonicity and agreement within one minute with microsecond publish and internal measurement clocks. Serving SINR, RSRP and RSRQ were all present in the selected projection. Reported SSB values remain encoded indices. A dB conversion would require verified encoding. Other nested vendor fields are outside the model schema.

Within capture and UE token, the label is the next arriving SINR index. Both adjacent gaps must be positive and at most three seconds. This window was selected after inspecting cadence, before fitting. A one-second screen discarded most reports. The target is conditional on another report arriving promptly. It cannot assess silent periods. 406 rows were excluded by continuity and boundary checks. Training uses files 1–2 (413,450 examples), calibration uses file 3 (17,613 after dropping 1,852 examples with training IDs), testing uses files 4–6 (34,478 examples, median gap 1.021 s). The test IDs are disjoint from earlier files. These later windows share a deployment and may repeat devices. They are session proxies without proof of independent physical routes.

Features are current serving SINR, RSRP and RSRQ indices, previous SINR and elapsed time since that report. No future interval, event, ID or target is a predictor. Persistence uses current SINR. The threshold baseline predicts a training conditional mean on either side of the training median current SINR.

| Model | MAE (index) | RMSE | Bias | 90% coverage |
|---|---:|---:|---:|---:|
| Persistence | 3.634 | 6.609 | +0.023 | 94.2% |
| Threshold | 7.976 | 12.754 | +5.568 | 94.8% |
| Linear | 3.456 | 6.135 | +0.529 | 93.2% |
| Boosted | 3.499 | 6.154 | +0.411 | 93.5% |

Linear had the lowest MAE in each test capture. Its bootstrap range was 2.97–4.09 index points. Persistence had the smallest absolute bias. Three test windows are too few to establish broad superiority.

## Error and uncertainty conventions

Both tasks use ordinary least squares and histogram gradient boosting with 100 iterations, 15 leaves, learning rate 0.08, no early stopping and seed 4301. Scores pool test observations and bias means predicted minus observed. Intervals on MAE, RMSE and bias use 2,000 percentile bootstrap resamples of entire test stations or capture files. These descriptive ranges are fragile with few groups and shared time effects. The replay bands use each estimator's calibration 90th percentile absolute residual, without refitting on test labels. An out-of-band observation denotes a model miss only.

The optional [SUTD repository](https://github.com/FCCLab/sutd_5g_dataset_2023) was excluded because explicit data reuse permission could not be confirmed. No raw or derived dataset is proposed for Git. Preserve attribution and describe changes when sharing permitted derivatives. This work is independent of dataset authors, operators and NVIDIA.
