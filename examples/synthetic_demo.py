"""Executable synthetic-only demonstration. No network, trading or backtest."""
from pathlib import Path
import sys
import tempfile
# Permit direct execution from a source checkout; installed CLI doesn't need this.
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from quant_research_integrity import (validate_protocol, create_manifest, verify_manifest,
                                     check_exposure, verify_evidence, Status, check_readiness)
from quant_research_integrity.schema import digest
from quant_research_integrity.result import combine
from tests.fixtures import protocol, registry, history, exposure_event, evidence_fixture

def main():
    with tempfile.TemporaryDirectory(prefix="integrity-demo-") as tmp:
        root=Path(tmp).resolve()
        p,m,e,t=evidence_fixture(root)
        r=registry();h=history()
        pd,md=digest(p),digest(m)
        # For demonstration only. In practice retain these authentic digests separately.
        def ready(h):
            return check_readiness(p,r,h,root,m,protocol_digest=pd,manifest_digest=md,
                                   dataset_registry_digest=digest(r),history_digest=digest(h) if h else None)
        cases=[]
        cases.append(("Complete declared synthetic experiment",ready(h).status,Status.PASS))
        cases.append(("Missing history",ready(None).status,Status.UNVERIFIED))
        changed=registry(); changed["datasets"][0]["aliases"].append("extra-alias")
        cases.append(("Registry changed after pinning",check_readiness(p,changed,h,root,m,protocol_digest=pd,manifest_digest=md,dataset_registry_digest=digest(r),history_digest=digest(h)).status,Status.FAIL))
        h2=history();h2["events"]=[exposure_event()]
        cases.append(("Recorded prior holdout exposure",ready(h2).status,Status.FAIL))
        cases.append(("Evidence with retained receipt",verify_evidence(p,m,e,root,t).status,Status.PASS))
        cases.append(("Evidence without receipt",verify_evidence(p,m,e,root).status,Status.UNVERIFIED))
        (root/"input.txt").write_text("modified synthetic input")
        cases.append(("Changed frozen file",ready(h).status,Status.FAIL))
        for label,observed,expected in cases:
            print(f"{label}: {observed.value} (expected {expected.value})")
            assert observed==expected
    return 0

if __name__=="__main__":
    raise SystemExit(main())
