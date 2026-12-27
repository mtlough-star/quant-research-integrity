"""Explicit inventory freeze and verification."""
from .schema import fields, version, array, integer, sha, digest
from .paths import inventory, fingerprint, relative_path
from .result import Report, Check, Status, InvalidInput

def create_manifest(root, relative_paths):
    paths = inventory(relative_paths)
    return {"schema_version": 1, "files": [fingerprint(root, x) for x in paths]}

def parse_manifest(m):
    fields(m, ("schema_version","files")); version(m)
    rows = array(m["files"], True)
    for r in rows:
        fields(r, ("path","size","sha256"))
        relative_path(r["path"]); integer(r["size"]); sha(r["sha256"])
    if [r["path"] for r in rows] != inventory(r["path"] for r in rows):
        raise InvalidInput("UNSORTED_MANIFEST")
    return m

def verify_manifest(root, manifest, expected_digest=None, current_inventory=None):
    m = parse_manifest(manifest); d = digest(m)
    checks = []
    if expected_digest is None:
        checks.append(Check("FR-02",Status.UNVERIFIED,"TRUSTED_MANIFEST_DIGEST_ABSENT"))
    elif sha(expected_digest) != d:
        return Report((Check("FR-02",Status.FAIL,"MANIFEST_DIGEST_MISMATCH"),),{"manifest":d},"manifest")
    else: checks.append(Check("FR-02",Status.PASS,"MANIFEST_DIGEST_MATCH"))
    if current_inventory is not None:
        paths = set(inventory(array(current_inventory), allow_empty=True)); expected = {x["path"] for x in m["files"]}
        if paths != expected:
            checks.append(Check("FR-02",Status.FAIL,"INVENTORY_MISMATCH",len(paths ^ expected)))
        else: checks.append(Check("FR-02",Status.PASS,"DECLARED_INVENTORY_MATCH"))
    failures, matched, errors = 0, 0, 0
    for entry in m["files"]:
        try:
            if fingerprint(root,entry["path"]) == entry: matched += 1
            else: failures += 1
        except FileNotFoundError: failures += 1
        except (OSError, InvalidInput): errors += 1
    if failures: checks.append(Check("FR-02",Status.FAIL,"FILE_MISSING_OR_MODIFIED",failures))
    if errors: checks.append(Check("FR-02",Status.ERROR,"FILE_UNSAFE_OR_UNREADABLE",errors))
    if matched: checks.append(Check("FR-02",Status.PASS,"FILE_HASH_MATCH",matched))
    return Report(tuple(checks),{"manifest":d},"explicit_manifest_inventory_only")
