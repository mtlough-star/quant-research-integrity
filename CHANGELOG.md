# Changelog (private candidate)

## 0.1.2
- Reject nonregular/symlink metadata files; bound metadata reads to 16 MiB,
  detect common file replacement/modification races, and report controlled errors.
- Reject malformed timezone offset minutes instead of silently normalizing them.
- Bound artifact hashing to the opening file size plus one byte and ensure
  descriptor cleanup on errors.
- Add release hardening regressions and an end-to-end synthetic CLI walkthrough.
- Draft manually dispatched CI matrix for Linux and both macOS architectures,
  with pinned action commits and no persisted checkout credentials.
- Metadata paths must now name regular files (not final symlinks).
- Owner-side Intel macOS verification passed; add MIT license and package
  licensing metadata for private repository staging.
- No changes to v1 JSON schemas.

## 0.1.1
- Add library-level readiness checks requiring separate retained SHA-256 pins
  for the protocol, manifest, dataset registry and exposure history.
- Missing pins return UNVERIFIED; modified pins return FAIL.
- Correct an empty explicitly supplied current inventory to a known mismatch,
  rather than treating it as malformed input.
- Six new regression tests, including history/registry substitution.
- Clarify descriptive proposed name and release controls.
- Breaking readiness behavior: scripts supplying only protocol and manifest
  pins must add the new registry/history digest flags to reach PASS.
- No changes to the v1 on-disk JSON schemas.

## 0.1.0
Initial private implementation: protocol, manifest, exposure, evidence,
readiness CLI, synthetic fixtures, source package and offline wheel.
