# ChangeGuard · replay the demonstration

Use the existing local Ubuntu WSL research checkout and its archived inputs. The dashboard remains on security hold. Keep it on loopback. The film uses the original dashboard and a separate Streamlit companion for paired CPU runs, search, equipment plots and SDK checks. The companion calls the project's existing models. It writes new runs under rc-output/film/prism-* and leaves historical thresholds and studies alone.

## Reproduce the results

In each WSL terminal, start here.

```bash
cd ~/projects/RadioTwin-CI
source .venv/bin/activate
export PYTHONPATH=.:rc-output/film/work PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
```

On a fresh checkout run `mkdir -p rc-output/film/work && cp -n docs/changeguard-demo/tools/* rc-output/film/work/` to install the [companion sources](tools/). The original evidence archives are local. Retain the local Prism, audit-output, measured-output and rc-output/aggregate evidence and the Sionna RT CPU environment. The archive contains no datasets, SDK resources, model weights or browser binaries. For data setup see README.md, docs/MEASURED.md and docs/AUDIT.md in the repository. No Paris evaluation is needed.

```bash
python ci_smoke.py
python verify_review.py
python rc-output/film/work/engine.py
sha256sum rc-output/film/prism-*/paired.json
```

Expected paired digest in the recorded environment is `883d7288dc2ebadb068139f88117d50bb9bebed4edc8b58f378c9fe4d43b860e`. Floating-point backends can differ. Investigate mismatches before claiming identical results.

Run these in separate terminals, skipping an already running local instance.

```bash
python -m streamlit run dashboard.py --server.address=127.0.0.1 --server.port=8501 --server.headless=true
python -m streamlit run rc-output/film/work/live_demo.py --server.address=127.0.0.1 --server.port=18595 --server.headless=true
```

1. **00:45** In Digital Twin at http://127.0.0.1:8501 play the synthetic grid scan. In New simulation at http://127.0.0.1:18595 keep Always on, select Guarded sleep, enable Inject traffic burst and run. Geometry 2101, traffic 401, ten street users, 48 one-second steps. The burst adds 10 Mb/s per user from seconds 24 through 29. Open Street replay, play at 2× and jump to Burst onset.
2. **01:35** Open KPI comparison. Inspect service, modeled energy, quality and gate violations. Loss is computed before rounding. Low finite SINR and missing estimates use separate user-second counts.
3. **02:30** Open Failure discovery and select Search and reduce. It recomputes trial zero of the pinned challenge and checks against the archive. The 24-trial totals come from archived evidence. Download verified JSON, open Reduced replay and replay the incident. In the original console use Reliability Audit to download the same reduced incident. Verify against an independently retained digest. The command below should return 1 for the reproduced rejection. A successful evidence check does not mean the policy passed.
4. **03:15** In Measured traces move the time slider, inspect Energy validation in the companion, then select mobility and linear in the dashboard and expand Model comparison and provenance.
5. **04:00** Select PASS, REJECT and INSUFFICIENT EVIDENCE in Reliability Audit. Inspect unfamiliar stations in Operator review. SDK verification in the companion requires the existing separate ~/.venvs/aodt-client environment and authorized local reference configuration. It runs verify_aodt.py only. No worker, GIS conversion or GPU validation occurs.

```bash
python -m changeguard.gate --incident audit-output/incidents/guided-00-06-reduced.json \
  --sha256 724ac56c96378b64bbc0deda5d4ca92d48a7c4b9fbd12cba04ab3f71735018f8
echo "$?"
```

## Capture and production

Stop the companion first. With the project environment above, Playwright Chromium, local browser libraries and both archived data branches available, run the following from the root. The capture driver starts loopback servers on 18594 and 18595 and closes them on exit. Use a new take name each time.

```bash
python rc-output/film/work/native.py "take-$(date +%s)"
```

To rebuild in a **fresh working copy** use native as the take name. Never overwrite the recorded take. Browser timing varies. Check the cuts and legibility against the new capture. The film uses CDP frames, cursor emphasis, speed changes, reading holds, crop moves and hard cuts. It does not benchmark elapsed runtime.

The production environment is separate from the project. Use Ubuntu Sans variable and DejaVu Sans Mono fonts. Install production-requirements.txt in an isolated environment called env inside work. Use [Kokoro ONNX model files v1.0](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) locally. Place kokoro-v1.0.int8.onnx as model.onnx and voices-v1.0.bin as voices.bin. Verify the two hashes below. The local [Kokoro model](https://huggingface.co/hexgrad/Kokoro-82M) uses stock af_heart and af_bella styles at 75% and 25%. No custom voice clone or music is used.

```bash
cd rc-output/film/work
mkdir -p ../deliver
sha256sum -c voice-inputs.sha256
env/bin/python voice.py
env/bin/python audio_edit.py
env/bin/python retake.py
env/bin/python brand.py
env/bin/python render.py
env/bin/python edit.py preview
env/bin/python edit.py
env/bin/python mux.py
```

## Measurement credits

- Peter Lehoczký et al., [commercial RAN data, Zenodo, Dataset_01](https://doi.org/10.5281/zenodo.17815388), [study description](https://doi.org/10.1038/s41597-026-07723-0). The console groups shared meters once per equipment interval and displays derived observations, predictions and exploratory intervals.
- Merim Dzaferagic and Marco Ruffini, [O-RAN traces, Mendeley Data v1](https://doi.org/10.17632/khxgr6m8wz.1). Filtered reports, held-out captures and next-index prediction errors are shown. The index is not an absolute dB measurement.

Both sources are credited under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Keep these credits with any authorized screening. No source provider, operator or NVIDIA endorsement is implied. No historical observation identifies the effect of deploying the candidate.
