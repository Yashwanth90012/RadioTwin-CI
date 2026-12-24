# RadioTwin CI v2 — ChangeGuard | Production report

**Built by Yashwanth Puligilla · local review copy · security release on hold**

The 04:55 master is 49,981,501 bytes. H.264, 1920 × 1080, 30 fps, BT.709, 48 kHz mono AAC. Local synthetic English narration with no music. The picture carries open captions. The separate SRT is for accessibility workflows and will duplicate the captions if displayed over this cut.

SHA-256 `c719c832a536aa9d54904db59e80c9cecd915484de87c213aa1bdf8561a5401f`

| Time | Recorded material |
|---|---|
| 00:00–00:45 | Original illustrative network animation, identity and architecture |
| 00:45–01:35 | Chromium Digital Twin, fresh Sionna RT CPU simulation, street and burst replay |
| 01:35–02:30 | Paired KPI review and three breached limits |
| 02:30–03:15 | Equal-budget search, event deletion, affected user and verified download |
| 03:15–04:00 | Commercial equipment telemetry, held-out predictions and O-RAN records |
| 04:00–04:40 | Three audit controls, transfer withheld, separate SDK round-trip |
| 04:40–04:55 | Lab validation, author and project URL |

The 03:55 application segment uses native Chromium 1920 × 1080 capture of the original console and a working local companion. The edit includes reading holds, accelerated interactions, cuts and zooms. The replay speed control describes simulated time. Screen time is not a runtime benchmark.

## Findings

Guarded sleep reduced modeled energy from 4.53 to 4.36 Wh. Served demand fell from 54.44% to 47.72%. Rejected traffic rose from 377.21 to 432.85 Mbit. P5 stayed at 0.50 Mb/s and handovers rose from 14 to 17. Low SINR rose from 1 to 8 user-seconds, missing estimates from 0 to 2 and interruptions from 0 to 2. **REJECT** on served demand, low SINR and missing estimates.

The separate challenge used 16 pairs per arm. Guided found the target at attempt 6. Random missed in that trial. The frozen 24/24 versus 11/24 result is specific to the engineered family. Single-event deletion preserved the violation with one of five arrivals remaining. No global minimality claim. Both evidence downloads matched the pinned digest. Independent CLI replay returned 1 and reproduced P5 and served-demand failures.

Pooled intervals covered 68.64% at unfamiliar stations. All 2,076 intervals at four unfamiliar stations lacked local calibration. Exploration of observational data cannot establish policy savings. The AODT 1.6.0 SDK validated two configurations. Worker unavailable. No GPU simulation or operator deployment was tested.

## Verification

- Full decode of 8,850 frames, frame timestamps and 295 seconds of audio. All 66 caption windows matched frame visibility. Script and SRT text matched. AAC versus master correlation exceeded 0.99998. No clipping detected. Visual checks used sampled scenes and cuts, with listening spot checks.
- Four paired outputs shared one SHA-256. CPU smoke suite passed 48 tests with one skipped for a missing schema-2 development run. Operator review verification passed. All 104 source checksums matched and 306 protected artifacts remained unchanged.
- The review branch includes companion and production scripts. Raw observations, working captures and gated assets are excluded. Keep the dataset attribution in demo-reproduction.md with the video. Final security and rights clearance and authorized lab validation remain outstanding.
