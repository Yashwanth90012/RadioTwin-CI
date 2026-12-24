# ChangeGuard v2 · reliability release notes

**HOLD for public release.** Local CPU verification passed. Both experimental sleep policies remain rejected. Keep all experiments offline.

## Changes for reviewers

* The archived policy gate now verifies the underlying study before making recommendations. Incomplete evidence and replay disagreements return 2. Automation must distinguish exit 2 from a valid KPI breach (1). Only 0 means eligible for lab review.
* A separate [frozen challenge](AUDIT.md) adds labeled controls, a paired rare-failure search, scalar KPI cross-checking and incident export. The Reliability Audit page replays the selected case before displaying affected active UEs. Rejected cases expose both timelines and all limits. Withheld cases supply diagnostics only.
* CPU CI adds required tests, independent CLI probes, the full challenge and dashboard checks. No NVIDIA credentials, client, worker or GPU are needed. The optional SDK path remains config-only.

## Release checks

| Check | Status | Evidence or action |
|---|---|---|
| Gate controls and replay | PASS | All 32 process outcomes correct. Reproduced 1,395 valid records. |
| Candidate acceptance | FAIL | Both policies breach service criteria. Preserve these results and test future changes on a fresh cohort. |
| Reproducible CPU study | PASS locally | Clean export and isolated Python installations. Hosted CI pending. Transitive packages are inventoried and not fully hash locked. |
| Source hygiene | PASS in scanned scope | Proposed tracked and untracked source files, four synthetic PNG metadata sets and 14 excluded notebooks/checkpoints reviewed. One detector finding was the expected synthetic geometry digest in test_demo.py. No credential values reported. Excludes history and private binary data. |
| Dependencies | FAIL | Dependency consistency passed. Advisory clearance is outstanding. |
| Distribution rights | HOLD | Owner decision required for original source, documentation and image reuse. No bundled third-party assets cleared here. |

The fresh Python environment contained 73 distributions including bootstrap pip. pip-audit 2.10.1 scanned the exact installed version list against PyPI. It reported 13 rows across two packages, seven distinct advisory IDs after deduplicating repeated pip entries. Six IDs concern the Ubuntu venv's pip 24.0. Rebuild with a reviewed updated installer and rescan. The pinned Pillow 13.0.0 returned CVE-2026-137940 with no fix listed by the scanner. The [upstream advisory](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9) concerns ImageMath integer operations. No direct use of ImageMath was found in project source. Keep image inputs trusted, review a patched release and rerun console and screenshot checks. No security waiver is implied. This Python audit excludes OS libraries, hosted actions, browser tooling and the optional AODT environment.

Review the [v1 attribution record](ATTRIBUTION.md) for existing notices. The new direct PyArrow 26.0.1 dependency declares Apache-2.0 and carries LICENSE and NOTICE. ptyprocess metadata says UNKNOWN and its installed license states ISC. Streamlit declares Apache-2.0 in metadata. The proposed source tree contains requirements, project code and original synthetic demo documentation. The v1 release inventory applies only to v1. Keep wheels, external assets, SDK files, YAML exports, workers, Parquet, OSM inputs, notebooks, credentials, archives and generated evidence outside Git. Apache-2.0 is proposed solely for original code subject to owner approval. Review terms separately before any screenshot, dependency or artifact distribution.

Local reviewer materials under `audit-output/` include `source-inventory.sha256`, `scan.log`, `licenses.txt`, `packages.txt`, `advisories.json`, `clean-core.log`, `clean.log`, `gate.log`, `tests.log`, `evidence.zip`, `incident.zip`, `bundles.sha256`, and the pass, reject and withhold PNGs. Keep evidence checksums separately. No release tag, upload or deployment was performed.
