# Usage

Run from source using `python3 -m quant_research_integrity` (denoted Q below),
or use the installed `quant-integrity` executable. JSON output is the default;
put `--human` before the subcommand for a readable summary. Metadata paths
 must name regular local UTF-8 JSON files up to 16 MiB; final symlinks are rejected. The freeze
command always emits JSON with the manifest included intentionally. Reports
otherwise omit artifact paths, underlying values, objectives and user IDs.

## Protocol and freeze

- `Q protocol protocol.json`: strict schema validation, returns its SHA-256 digest.
- `Q freeze ./input-root input.txt config.json`: only those files are read.
- Extract the `manifest` object from freeze JSON into a dedicated manifest file.
- Preserve the protocol and manifest digest independently in a trusted location.
- `Q verify ./input-root manifest.json --expected-digest DIGEST` checks hashes.
  Optional `--inventory inventory.json` compares a separately supplied current
  complete inventory (JSON array of relative paths) to the expected set. Without
  the optional inventory, extra files outside the explicit set are not scanned.
  A missing trusted digest cannot produce PASS even when files match.

Protocol schema version 1 uses these required keys:
`schema_version` (1), `experiment_id` (opaque ID), `objective` (text),
`hypotheses` (nonempty text array), `partitions`, `metrics`, `gates`,
`required_events` (ordered unique IDs), `required_artifacts`.
Partitions require `id, role, dataset_id, start, end`. Roles are development,
validation, confirmation, holdout. Use timezone-explicit ISO timestamps with valid numeric offsets; time
intervals are half-open. Metrics require `id, definition`; gates require
`id, metric_id, operator, threshold`, with operators lt/lte/eq/gte/gt and
finite numeric thresholds. Exact numeric equality is used; no implicit tolerance.
Artifacts require unique `id, path` (relative paths).

## Exposure and readiness

`Q exposure protocol.json registry.json --history history.json` checks
partition overlap and earlier exposure. The registry contains schema_version
and a datasets array; each entry has canonical `id` and `aliases` array.
Choose identities that represent the underlying coverage, not a file name.
Map equivalent representations to one identity. The tool cannot independently
discover aliases. Case variants or multiple identity definitions are blocked.

History contains schema_version, coverage and events. Coverage entries:
`dataset_id,start,end,complete` (boolean). A complete entry attests that all
prior exposure for that interval has been disclosed; a contiguous protected
interval must be covered by a single complete attestation. Incomplete
overlapping attestations override a complete entry. Events require
`event_id,experiment_id,dataset_id,start,end,purpose,recorded_at,provenance`
(known or unknown). This is **not** automatic access monitoring and not a
tamper-proof ledger. Missing or unresolved provenance is UNVERIFIED.

`Q ready protocol.json registry.json ./input-root manifest.json --history history.json --protocol-digest DIGEST --manifest-digest DIGEST --registry-digest DIGEST --history-digest DIGEST`
combines validation, trusted protocol, manifest, registry, history and exposure checks.
All four independent digests are required for a readiness PASS. Review the registry
and history, obtain their hashes from the exposure report or the Python digest
helper, and retain them independently alongside protocol and manifest hashes.
An absent pin is UNVERIFIED; a mismatch is FAIL. Merely calculating the expected
digest from inputs at check time does not establish trust.
An optional current inventory is also supported. Only PASS means all these
declared checks passed; it does not authorize or execute a run.

## Evidence

`Q evidence protocol.json manifest.json evidence.json ./input-root --trust receipt.json --artifact-root ./outputs`

Evidence requires schema_version, run_id, protocol_digest, manifest_digest,
events (ordered array of `id,sequence` where sequence starts at 1),
artifacts (array of `id,sha256` corresponding to protocol paths), and metrics
(array of `id,value`). All declared events, artifacts and metric IDs must match.
If artifact-root is omitted, outputs are read relative to input-root.

The independently retained trust receipt requires schema_version, run_id,
protocol_digest, manifest_digest, evidence_digest and artifacts (expected
`id,sha256` pairs). The receipt's contents must come from a trusted source;
generating it from already compromised data is meaningless. This release does
not create digital signatures or an external trusted timestamp and cannot
prove metric accuracy or that claimed events occurred. Receipt absence makes
an otherwise matching evidence run UNVERIFIED.

## Status and exit codes

0 PASS (all evaluated checks satisfied); 1 FAIL (known constraint violation);
2 UNVERIFIED (missing/ambiguous necessary evidence); 3 ERROR (invalid input or
operational error). A ready check returns nonzero for any nonpass condition.
ERROR takes precedence over FAIL; both are nonpass. Individual check outcomes
remain in the report. Only the combined ready subcommand covers all preflight
checks; PASS from protocol or freeze alone is not a readiness decision.

## Synthetic examples

Run `python3 examples/synthetic_demo.py`: seven scenarios demonstrate PASS,
FAIL and UNVERIFIED without market data. The fixtures are invented. This is
a software verification test, not a claim about trading performance.

Run `python3 examples/cli_walkthrough.py` to exercise every CLI subcommand
in a temporary synthetic workspace, including missing trust and altered inputs.
