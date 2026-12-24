# ChangeGuard v2 reliability audit · CG-audit-01

**Release hold. Reject both policies under the tested criteria.** The repaired gate passed the specified control battery. Dependency review and owner clearance remain open. These are deterministic synthetic results from an offline software exercise. No operator data, field measurements, certification, deployment capability or NVIDIA endorsement.

## Gate finding and controls

A disposable copy of study 1 containing only a manifest, benchmark CSV and search summaries returned rejection despite missing all maps and traces. Substituting always-on metrics and zero search deltas into that incomplete copy produced a false approval (exit 0). The original archive stayed intact. The gate now requires source, map, traffic, timeline, search and replay consistency. The console also rechecks the study before displaying its decision. Independent process tests on the complete export returned 1 for both policies and 2 after removing panels, changing a watt sample or substituting search deltas.

Study 1 still rejects guarded on 23/24 panels and 166/192 search pairs, fixed on 24/24 and 192/192. These counts are separate from the new challenge. See [original report](CHANGEGUARD.md).

The new incident interface uses a separately supplied SHA-256 and exact deterministic replay. A scalar implementation independently recomputed accounting from each valid paired timeline. Labels were assigned before executing the controls. Each row below covers four seeds per control type.

| Expected | Cases | Pass 0 | Reject 1 | Withhold 2 |
|---|---:|---:|---:|---:|
| Identity or unused-cell sleep | 8 | 8 | 0 | 0 |
| Fixed starvation or delayed guarded wake | 8 | 0 | 8 | 0 |
| Missing, changed bytes, rehashed inconsistent data or no demand | 16 | 0 | 0 | 16 |

Observed false acceptance 0/8, false rejection 0/8 and invalid approval 0/16. Independent subprocesses checked both JSON decisions and exit status. These deliberately repeated controls do not estimate production error rates. The safe control changed cell states and reduced modeled energy by 1.82 Wh with identical service. Starvation caused 16 missing UE-seconds and zero finite low-SINR UE-seconds beyond baseline.

## Frozen challenge

[Protocol](AUDIT_PROTOCOL.md) and [parameters](../audit-plan.json) were frozen locally before evaluation. No tuning followed. This is a local timestamp and source hash record without external notarization. The study uses new analytical layouts and independent seed ranges, with no Prism or Paris inputs. The three site patterns each use four geometry seeds and three traffic seeds with two paired wake/capacity settings (1 s and 26 Mb/s, 5 s and 9 Mb/s). Each comparison covers 9 users and 40 one-second ticks. All 576 panels are included.

| Candidate | Sparse rejects | Dense | Gradual shifts | Bursts | Total | Mean served Δ (pp) | Mean energy Δ (Wh) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Fixed | 0/72 | 0/72 | 0/72 | 72/72 | 72/288 | −5.091 | −0.955 |
| Guarded | 72/72 | 0/72 | 0/72 | 72/72 | 144/288 | −12.192 | −0.635 |

Changes are candidate minus paired always-on, averaged with equal panel weights. Per-panel service is total delivered divided by total offered, multiplied by 100. In burst panels both lost 20.363 pp on average. Guarded also lost 28.407 pp under sparse traffic. Dense and shifting traffic yielded identical aggregate KPIs to always-on. Mean active UE-second p05 fell by 0.249 and 0.338 Mb/s respectively. Mean extra finite low-SINR exposure was 4.50 and 5.75 UE-seconds. Both had zero mean change in missing and interrupted UE-seconds. All seven limits apply separately to each pair. The finite panel grid shares seeds and supports descriptive comparisons only.

Loss limits are 2 pp served, 0.15 Mb/s p05 across active UE-seconds (linear interpolation), 3 UE-seconds of zero service, 6 UE-seconds below 0 dB, zero extra absent estimates, 8 handovers and 0.5 Wh. Service and throughput decreases count against the policy. For the other five KPIs increases count. Equality passes with 1e-10 numerical slack. A handover needs two consecutive attached ticks. Watts are summed over one-second ticks and divided by 3600. The supplementary p05 over active users' mean rates has equal user weighting and is outside the gate. A missing KPI or no traffic withholds the decision.

## Failure discovery

The endpoint was loss of more than 2 pp of served demand. Each arm consumed 24 × 16 paired evaluations or 768 simulator calls. First proposals were shared. Replays and deletion tests were outside both budgets.

| Search | Seeds with hit | Wilson 95% | Hit proposals | Mean pairs, misses charged 16 | Median pairs on hits |
|---|---:|---:|---:|---:|---:|
| Random | 11/24 (45.8%) | 27.89–64.93% | 11/384 | 11.83 | 4 |
| Guided | 24/24 (100%) | 86.20–100% | 222/384 | 5.29 | 5 |

Guided minus random discovery was +54.17 pp (paired 95% bootstrap +33.33 to +75.00), capped effort −6.54 pairs (−8.63 to −4.21). Resampling used 5,000 draws of entire seed pairs, seed 1732. Conditional median effort favored random among its successful seeds. These results are specific to an engineered quiet-window failure. The heuristic knows the relevant gap and can repeat successful offsets. Proposal hits are correlated and may repeat a failure. The earlier Prism study found both searches saturated. No general superiority follows.

All 35 first-hit traces reduced from five events to one each (175 to 35 events, 175 attempted deletions). Each retained the service violation. Removing the last event would leave no evidence. Minimality covers single deletions of whole events for this target only. The first guided example leaves UE 2 underserved during wake at seconds 20–22. Its served percentage falls from 100 to 85.0066, p05 from 15 to about 0.0065 Mb/s. Its 0.6097 Wh modeled energy reduction does not offset the breaches.

## Reproduction

Use an empty checkout on Ubuntu with Python 3.12, LLVM and DejaVu fonts. From the repository root, the following recreates the challenge. Existing output directories are protected. To repeat elsewhere append the same `--out` directory to each audit and report command. The page reads the default directory.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -m pip install -r requirements-core.txt
python ci_smoke.py
python -m pip install -r requirements.txt
python -m pip check
python -m changeguard.audit freeze
python -m changeguard.audit run
python -m changeguard.audit verify
python -m changeguard.audit controls
python -m changeguard.audit_report
python verify_audit.py
python package_audit.py --index-sha256 f60457fec19a6724eb7b127178baf59a46a05277bfc5b35ee6a06eef216e83d8
python -m streamlit run dashboard.py --server.address 127.0.0.1
```

For the legacy CLI test use the [study 1 setup](CHANGEGUARD.md) through both searches, then run `python verify_gate_cli.py` and `python verify_guard.py`. [CPU CI](../.github/workflows/cpu.yml) also regenerates Prism and tests the Streamlit server. For screenshots, use a local Playwright Chromium installation with Linux runtime libraries and run `python capture_audit.py`. No browser or NVIDIA worker is required by the challenge.

For existing evidence, run the verify command above. Compare the index against the published-in-review digest before trusting any incident. From a fresh directory extracted from evidence.zip, pass that directory to verify via `--out` from the matching source checkout. Four missing files and four trailing-byte faults are intentional. The smaller incident.zip holds the parent and reduced incident. To replay the latter from the project root use

```bash
python -m changeguard.gate --incident audit-output/incidents/guided-00-06-reduced.json \
  --sha256 724ac56c96378b64bbc0deda5d4ca92d48a7c4b9fbd12cba04ab3f71735018f8
```

Expect exit 1. A pass only qualifies that one case for offline lab review. Hashes require a trusted independent copy. Someone able to replace both inputs and pins could replace the study. The local inventory is unsigned. The gate checks replay from supplied powers, without independently measuring propagation or authenticating the stated location. A platform or numerical change can break exact replay. Preserve any mismatch and investigate before accepting a new reference.

## Release evidence

* Original preregistration SHA-256 `313936c5880860fb2bc488eebf91ca3e64ed14c4291e28f8c10b35ae9d5b958d`. Original inventory SHA-256 `415a2ff45846041ba2797be6a12701aa91f5b5070b1502ac0aaec26f3c021cf7`. A new freeze has its own timestamp.
* 1,395 valid records reproduced exactly. All 16 fault controls withheld. A separately installed clean CPU export reproduced every incident file, index, CLI CSV and summary byte for byte. The 1,411 records include reductions and controls. They are not independent network trials.
* Clean core ran 40 tests with 15 dependency or artifact skips. Clean full after demo ran 40 with 6 archive-only skips. Local full ran 40 with one schema-2 development artifact skip. No failures. Seven synthetic Parquet tests passed. All three audit states and both valid downloads were exercised in Chromium. The workflow was tested locally in stages. Hosted Actions has not run.
* All 306 protected files retained their initial SHA-256 values. The v1.0.0 commit remained `d956e2d3d00e30c322309945b5f99f7105dc3399`. No historical results were regenerated in place.
* AODT 1.6.0 client configuration with channels disabled and enabled passed separately. **CONFIG_VALIDATED / WORKER_UNAVAILABLE**. No verified worker simulation. See [integration boundary](AODT.md).
* See [release notes](AUDIT_RELEASE.md) for dependency and rights blockers. Generated evidence, test logs and screenshots stay in ignored `audit-output/`.
