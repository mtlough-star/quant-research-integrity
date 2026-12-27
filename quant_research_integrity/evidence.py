"""Verify recorded evidence against independently retained expected digests."""
import operator
from .schema import fields, version, identifier, array, unique, integer, sha, number, digest
from .protocol import parse_protocol
from .manifest import parse_manifest, verify_manifest
from .paths import fingerprint
from .result import Check, Report, Status, combine, InvalidInput

_OP={"lt":operator.lt,"lte":operator.le,"eq":operator.eq,"gte":operator.ge,"gt":operator.gt}

def verify_evidence(protocol, manifest, evidence, root, trust=None, artifact_root=None):
    p=parse_protocol(protocol); m=parse_manifest(manifest)
    pd,md=digest(p),digest(m)
    fields(evidence,("schema_version","run_id","protocol_digest","manifest_digest","events","artifacts","metrics"))
    version(evidence); identifier(evidence["run_id"])
    sha(evidence["protocol_digest"]); sha(evidence["manifest_digest"])
    es=array(evidence["events"]); ars=array(evidence["artifacts"]); metrics=array(evidence["metrics"])
    for e in es:
        fields(e,("id","sequence")); identifier(e["id"]); integer(e["sequence"],1)
    for a in ars:
        fields(a,("id","sha256")); identifier(a["id"]); sha(a["sha256"])
    for q in metrics:
        fields(q,("id","value")); identifier(q["id"]); number(q["value"])
    checks=[]; trust_artifacts={}; trusted_manifest=None
    if trust is None:
        checks.append(Check("EV-02",Status.UNVERIFIED,"INDEPENDENT_TRUST_RECEIPT_ABSENT"))
    else:
        fields(trust,("schema_version","run_id","protocol_digest","manifest_digest","evidence_digest","artifacts")); version(trust)
        identifier(trust["run_id"])
        for k in ("protocol_digest","manifest_digest","evidence_digest"): sha(trust[k])
        for a in array(trust["artifacts"]):
            fields(a,("id","sha256")); identifier(a["id"]); sha(a["sha256"])
        unique(a["id"] for a in trust["artifacts"])
        trust_artifacts={a["id"]:a["sha256"] for a in trust["artifacts"]}
        trusted_manifest=trust["manifest_digest"]
        if (trust["run_id"]!=evidence["run_id"] or trust["protocol_digest"]!=pd or
            trusted_manifest!=md or trust["evidence_digest"]!=digest(evidence)):
            checks.append(Check("EV-02",Status.FAIL,"TRUST_RECEIPT_MISMATCH"))
        else: checks.append(Check("EV-02",Status.PASS,"TRUST_RECEIPT_MATCH"))
    if evidence["protocol_digest"]!=pd or evidence["manifest_digest"]!=md:
        checks.append(Check("EV-01",Status.FAIL,"FROZEN_INPUT_MISMATCH"))
    else: checks.append(Check("EV-01",Status.PASS,"FROZEN_INPUT_MATCH"))
    if [e["id"] for e in es]!=p["required_events"] or [e["sequence"] for e in es]!=list(range(1,len(es)+1)):
        checks.append(Check("EV-01",Status.FAIL,"EVENT_SEQUENCE_MISMATCH"))
    else: checks.append(Check("EV-01",Status.PASS,"EVENT_SEQUENCE_MATCH",len(es)))
    expected={a["id"]:a["path"] for a in p["required_artifacts"]}
    byid={a["id"]:a["sha256"] for a in ars}
    if len(byid)!=len(ars) or set(byid)!=set(expected):
        checks.append(Check("EV-01",Status.FAIL,"ARTIFACT_SET_MISMATCH"))
    if trust is not None and set(trust_artifacts)!=set(expected):
        checks.append(Check("EV-02",Status.FAIL,"TRUST_ARTIFACT_SET_MISMATCH"))
    for aid,path in expected.items():
        if aid not in byid: continue
        if aid in trust_artifacts and trust_artifacts[aid]!=byid[aid]:
            checks.append(Check("EV-02",Status.FAIL,"ARTIFACT_RECEIPT_MISMATCH"))
        try:
            entry=fingerprint(artifact_root if artifact_root is not None else root,path)
            checks.append(Check("EV-02",Status.PASS if entry["sha256"]==byid[aid] else Status.FAIL,
                                "ARTIFACT_HASH_MATCH" if entry["sha256"]==byid[aid] else "ARTIFACT_HASH_MISMATCH"))
        except FileNotFoundError: checks.append(Check("EV-02",Status.FAIL,"ARTIFACT_MISSING"))
        except (OSError,InvalidInput): checks.append(Check("EV-02",Status.ERROR,"ARTIFACT_UNSAFE_OR_UNREADABLE"))
    values={q["id"]:q["value"] for q in metrics}
    if len(values)!=len(metrics) or set(values)!={q["id"] for q in p["metrics"]}:
        checks.append(Check("EV-01",Status.FAIL,"METRIC_SET_MISMATCH"))
    for g in p["gates"]:
        if g["metric_id"] not in values:
            checks.append(Check("EV-01",Status.FAIL,"GATE_METRIC_MISSING"))
            continue
        passed=_OP[g["operator"]](values[g["metric_id"]],g["threshold"])
        checks.append(Check("EV-01",Status.PASS if passed else Status.FAIL,"DECLARED_GATE_MET" if passed else "DECLARED_GATE_NOT_MET"))
    report=Report(tuple(checks),{"protocol":pd,"manifest":md,"evidence":digest(evidence)},"recorded_evidence_not_independent_reexecution")
    return combine(report,verify_manifest(root,m,trusted_manifest),scope="recorded_evidence_and_frozen_inputs")
