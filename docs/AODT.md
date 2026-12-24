# Aerial Omniverse Digital Twin · configuration contract

This is an optional, offline interface targeting NVIDIA AODT client **1.6.0**. See NVIDIA’s [client installation](https://docs.nvidia.com/aerial/aodt/client-installation), [simulation YAML](https://docs.nvidia.com/aerial/aodt/configuring-sim-yaml) and [Parquet schema reference](https://docs.nvidia.com/aerial/aodt/results-schemas). The integration used the external NVIDIA reference checkout at tag 1.6.0, in particular the example YAML builder and asset descriptor. No SDK binaries, external configuration files, maps, credentials or other NVIDIA resources are bundled.

| Status | Meaning | Local evidence |
|---|---|---|
| CONFIG_VALIDATED | SDK accepted YAML and the semantic round-trip checks passed | Yes, both variants |
| WORKER_UNAVAILABLE | No supported authorized worker available for this study | Yes |
| SIMULATION_VERIFIED | Reserved for an authorized execution with verified results and provenance | Never emitted by this implementation |

## Configuration only

Use the isolated SDK interpreter and an external checkout beside RadioTwin-CI. This does not install any worker or initiate an RPC. The local GTX 1650 is outside this worker test plan. CPU Sionna studies remain independent of the SDK.

```bash
SDK="$HOME/.venvs/aodt-client/bin/python"
"$SDK" verify_aodt.py
"$SDK" -m changeguard.aodt --out aodt-local/example
"$SDK" -m changeguard.aodt --channels --seed 37 --slots 24 --out aodt-local/example-channels
```

Use new destinations for every export. `--assets` selects an external example_client_assets.yml. `--scene` is a worker-side scene identifier. The reference identifier test_data/maps/tokyo is a string only. This test has neither opened that map nor established that the supplied Cartesian positions are physically usable there. **The AODT contract is not the Prism simulation.** The Mitsuba XML is not GIS or OpenUSD input.

The versioned `Backend` protocol and `AODT16` use the installed aodt_client.config classes. Both exports create two RUs and two UEs with IDs 1 and 2. Each UE has three Cartesian waypoints at 1.5 m/s. Panel frequency is 3600 MHz. The default is one batch of 12 slots, one realization per slot, seed 17. The second check uses 24 slots and seed 37. These short timelines exercise serialization and may not traverse the waypoints. The slot index is not a second.

Channel tables are absent by default. The opt-in variant requests CIR and CFR and enables Parquet export. SimConfig requires S3 configuration even to serialize. The exporter supplies inert placeholders and an invalid endpoint. Do not put actual credentials into this code or use the YAML directly for a worker. The output directory is private and ignored by Git. The exporter reloads via SimConfig.from_yaml_file, checks IDs, seeds, timeline and waypoints and compares the complete dictionaries after sorting only the unordered output-table names. It records the SDK version, validation state and configuration and asset-descriptor hashes in validation.json.

## Result adapter boundary

```bash
source .venv/bin/activate
python -m unittest discover -s tests -p test_aodt.py -v
# For a separately authorized, locally prepared shard set only
python -m changeguard.parquet aodt-local/shards --yaml-sha256 "$EXPECTED_CONFIG_DIGEST"
```

The adapter projects selected fields from five Parquet tables. It expects a controlled local export, one shard per table, and an additional project-side provenance.json. It does not connect to S3. The schema uses PyArrow fixed-size lists for triples. A different physical encoding, nullable data, empty channels or partitioned datasets may require a reviewed normalization layer. No real worker shards have been tested.

| Filename | Required projection |
|---|---|
| rus.parquet | ID, radiated_power in W, subcarrier_spacing in Hz, three-component position |
| ues.parquet | ID, radiated_power in W, batch_indices, nested route_positions and route_times in seconds |
| time_info.parquet | Unsigned time_idx, batch_idx, slot_idx and symbol_idx with unique ordered mappings |
| cfrs.parquet | Linked RU, UE and time IDs, antenna triples, paired real and imaginary samples |
| cirs.parquet | Same identity fields, paired complex samples and nonnegative per-path delays in seconds |

The sidecar is a ChangeGuard requirement. Supply sdk_version 1.6.0, a source label SYNTHETIC_FIXTURE or WORKER_UNVERIFIED, nonempty run_id and scene_id, yaml_sha256, positive meters_per_unit, three [min,max] axis pairs in bounds_m, the exact units dictionary in changeguard/parquet.py, and sha256 keyed by table stem. Use independent expected configuration hashes from a trusted run record. The adapter verifies those declarations, file hashes, Arrow types, dimensions, bounds, finite values, route times, referential integrity and antenna uniqueness. Stage positions are converted using meters_per_unit. UE z retains absolute ellipsoid height. There is no automatic alignment to street-relative height or inference of time in seconds from time_idx. Complex samples are not treated as received watts. Input claims cannot authenticate the worker or prove physical units. The synthetic test fixtures are constructed only in temporary directories and carry no measurement claim.

## Future authorized lab protocol

1. Independently provision an approved worker, compatible client and authorized licensed assets. Record hardware, versions, scene hash, map origin, coordinate transform, vertical datum and meters per unit. Create or convert a separate GIS/OpenUSD scene with verified permissions and geometry checks.
2. Review trajectory duration, placement, RF parameters and antenna calibration. Supply access through the lab's secret management and restrict storage access. Retain a signed run record with sanitized configuration hash, IDs, time base, worker logs and complete shard digests.
3. Compare documented schemas against actual shard types, partitions, clock mapping and panel conventions. Validate antenna normalization and link budgets against known controlled inputs before deriving SINR. Independently verify provenance and replay before any SIMULATION_VERIFIED designation.
4. In a disconnected lab or shadow-only testbed, measure scheduler constraints, traffic response, power transitions, coverage holes, handover interruptions and latency. Register operator-approved thresholds and independent scenarios before comparing changes. Require human review, rollback planning and a separate safety process for any future actuation.
