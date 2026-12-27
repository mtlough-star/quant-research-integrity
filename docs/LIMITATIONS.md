# Security and methodological limitations (public alpha)

- Local hashes detect mismatches against trusted expectations; without an
  independently retained digest a malicious user can alter both files and
  manifest. The software is not a signature service or immutable custody system.
- Readiness also checks independent registry and history digests; these pins
  detect changes against the retained values, not false attestations.
- Holdout checks only compare explicitly declared coverage and recorded prior
  exposure, including aliases. Unknown history/identity is UNVERIFIED. A
  dishonest completeness attestation is not detectable. A PASS does not prove
  absence of undisclosed look-ahead bias, data leakage or overfitting.
- Evidence metrics and events are reported by the caller. Integrity is not
  independent recalculation of metrics, verification of trading profitability,
  or proof a particular execution happened.
- This code cannot stop someone from bypassing it; it has no broker, market
  data, execution, strategy or compute-service integrations.
- Artifact traversal is descriptor-relative on supported POSIX systems;
  symlinks, hard links, nonregular files, unsafe paths and unsupported
  primitives fail closed. Trusted root itself is opened component-by-component
  without following symlinks; pass a physically resolved root explicitly.
  A named artifact's stat is checked before/after hashing and when reopened.
  Hashing stops at the opening file size plus one extra byte.
  This is a best-effort consistency check, not a snapshot, transaction,
  permission boundary, or protection against privileged/adversarial filesystem
  races (including mount tricks or concurrent directory moves).
- Extra files are detected only relative to a supplied current inventory;
  no recursive scan. Inventory must actually be complete for that assertion.
- The CLI accepts explicit local JSON metadata paths, limited to regular files
  with a 16 MiB per-file cap; final symlinks and nonregular files are rejected.
  Parent components of explicit metadata paths are not constrained to the artifact
  root. Reads check common replacement/size/mtime/ctime changes; they are not
  atomic or a hostile-filesystem sandbox. Use physically resolved trusted paths.
  The Python object API has no general process memory/time budget.
  Explicit freeze output includes relative paths; keep it local.
- Strict input schema, no untrusted code execution, no network or telemetry
  in core. This is not a hardened security sandbox, formal proof, independent
  pentest or professional compliance certification.
- Python 3.11+ is the target; running on each supported OS/Python version needs
  independent verification. Windows file verification fails closed when
  required descriptor operations cannot be used. See [verified platform results](TESTING.md) for actual test coverage;
  Windows and any untested platform/version remain unverified.
- No runtime third-party dependencies; build tooling is local setuptools/wheel.
  The standalone toolkit is MIT-licensed; it is an alpha release.
