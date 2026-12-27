"""Pin all four declared readiness inputs; this is not execution permission."""
from .protocol import validate_protocol
from .manifest import verify_manifest
from .exposure import check_exposure
from .schema import digest, sha
from .result import Check, Report, Status, combine

def _pin(label, check_id, data, expected):
    key = label.lower()
    if expected is not None:
        sha(expected)
    if data is None:
        return Report((Check(check_id, Status.UNVERIFIED, f"{label}_ABSENT"),))
    d = digest(data)
    if expected is None:
        check = Check(check_id, Status.UNVERIFIED, f"TRUSTED_{label}_DIGEST_ABSENT")
    elif expected != d:
        check = Check(check_id, Status.FAIL, f"{label}_DIGEST_MISMATCH")
    else:
        check = Check(check_id, Status.PASS, f"{label}_DIGEST_MATCH")
    return Report((check,), {key: d})

def check_readiness(protocol, registry, history, root, manifest, *,
                    protocol_digest=None, manifest_digest=None,
                    dataset_registry_digest=None, history_digest=None,
                    current_inventory=None):
    """Evaluate declared checks and independent pins for all four inputs.

    History completeness remains an attestation. These inputs are not a
    snapshot of external reality; a PASS cannot approve or launch a run.
    """
    return combine(
        validate_protocol(protocol),
        _pin("PROTOCOL", "PR-02", protocol, protocol_digest),
        _pin("DATASET_REGISTRY", "HG-04", registry, dataset_registry_digest),
        _pin("HISTORY", "HG-04", history, history_digest),
        verify_manifest(root, manifest, manifest_digest, current_inventory),
        check_exposure(protocol, history, registry),
        scope="local_readiness_checks_not_execution_authority",
    )
