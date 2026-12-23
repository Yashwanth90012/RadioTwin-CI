# Source-release review

**Scope** · The proposed release is limited to [this inventory](RELEASE.txt). This is an engineering review of the installed packages and their notices. Owner approval and any necessary rights review remain outstanding.

## Code and dependency boundary

[Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0) is proposed for original project code only. LICENSE contains the unmodified standard text. Before publication confirm authorship, contributor rights, ownership and the terms for documentation and screenshot reuse. Do not describe unapproved material as licensed. No third-party code, virtual environment, executable, wheel, font file, browser binary, scene or dataset is included. Requirements name packages for independent installation.

The audit inspected the fresh Python environment's distribution metadata and available license files. Key direct packages and optional tools follow.

| Installed package | Evidence and redistribution considerations |
|---|---|
| [Sionna RT](https://github.com/NVlabs/sionna-rt/blob/main/LICENSE) 2.2.1, [Streamlit](https://github.com/streamlit/streamlit/blob/develop/LICENSE) 1.69.0, optional [Playwright Python](https://github.com/microsoft/playwright-python/blob/main/LICENSE) 1.66.1 | Apache-2.0. Sionna wheel includes its NVIDIA license notice. Streamlit declares Apache-2.0 in metadata. No license file was found in its dist-info directory, so the upstream license was also checked. For redistribution include the license, retain applicable notices and NOTICE content, and mark modified files. No trademark grant. |
| Mitsuba 3.9.1, Dr.Jit 1.5.0, scikit-learn 1.10.0, joblib 1.6.0, threadpoolctl 3.8.0, Altair 6.4.0, pandas 3.1.2, SciPy 1.18.1 | BSD three-clause primary notices in installed licenses. Preserve copyright, terms and disclaimers in source or binary documentation and avoid endorsement claims. Additional bundled notices remain separate. |
| NumPy 2.5.5 | Metadata lists BSD-3-Clause, 0BSD, MIT, Zlib and CC0-1.0. Retain applicable component notices and inspect native-library terms before any wheel redistribution. |
| Pillow 13.0.0, Matplotlib 3.11.2 | MIT-CMU and Matplotlib's own license respectively. Preserve their notices, permission terms and applicable modification summaries if bundled. Fonts and bundled codecs need their own review. |

Transitive packages were inventoried as dependencies, without clearing a bundled runtime. Examples include MPL-2.0 certifi, Apache-2.0 PyArrow and ISC ptyprocess, whose installed license resolves its UNKNOWN metadata. Review the target build's complete native and transitive notices before distributing wheels, containers, browser components, JS bundles or installers. The current audit covers the source-only distribution.

## Public synthetic demo

Prism District is fictional. The RadioTwin CI project generates a ground slab, buildings, setbacks and rooftop structures from seeded box primitives in `synthetic.py`. The XML contains no external references to mesh files or geographic data. Both radio maps, classifier training examples, policy traces and benchmark results in the demo come from this generator. Sionna RT and Mitsuba perform ray tracing and rendering.

The four PNGs under `docs/prism/` are Chromium captures of this project's running Streamlit interface. They show the original synthetic scene or computed results from it. No archive screenshots or map layers are included. No font or browser files are bundled. The proposed Apache license for project code does not itself settle separate documentation or screenshot terms.

## Historical research only

The installed Sionna RT 2.2.1 file `sionna/rt/scene.py` documents the Munich, Florence and Étoile example scenes as derived from OpenStreetMap using Blender, Blender-OSM and Mitsuba Blender. Its package license does not by itself clear those databases.

**Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/).** Keep a readable attribution and licensing link near all public scene views. See the [OSMF attribution guidelines](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines). For static media without clickable links, provide the copyright URL visibly with the image. The local Digital Twin view carries attribution below the image.

- **Included as context** — a short account of project experiment 1 and its aggregate findings, credited to the original research and its scene sources. The optional legacy research code can load Sionna example scenes from a separate installation. The public demo never requests those scenes.
- **Hold** — docs/screenshots/digital-twin.png, any further city or coverage renders, video and notebook outputs. ODbL §4.3 addresses visible notice for publicly used Produced Works. A rendered image need not automatically inherit the database license. If it comes from a Derivative Database, §§4.4–4.6 can also require share-alike and an offer of machine-readable database material or alterations. Determine whether that applies to the converted meshes or downstream radio grids and whether an upstream offer suffices. Attribution alone does not resolve that question.
- **Exclude** — scene XML, PLY, textures, extracts, converted models, generated NPZ files, model binaries, raw replay traces and historical run folders. No database redistribution is proposed. If distributed later, review ODbL §4.2 notices, §§4.4–4.6 obligations, separate content rights, conversion provenance and third-party component notices.
- **Local only** — all notebooks and checkpoints, historical report and helpers, virtual environments, authentication material, logs, audit exports, caches, browser libraries and downloaded packages. Review any future additions separately.

The published source should not automatically upload research results. Retain the private archive and keep Paris out of development and CI. The local repository has no published history. Recheck the index and any future history immediately before release.
