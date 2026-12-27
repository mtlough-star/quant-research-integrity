"""Declared dataset identity, half-open partition and exposure checks."""
from .schema import fields, version, array, identifier, interval, timestamp, unique, digest
from .protocol import parse_protocol, PROTECTED
from .result import Report, Check, Status, InvalidInput

def _overlap(a,b):
    return a[0] < b[1] and b[0] < a[1]

def _contains(a,b):
    return a[0] <= b[0] and a[1] >= b[1]

def _identity_map(registry):
    fields(registry, ("schema_version","datasets")); version(registry)
    mapping = {}; ambiguous = set()
    for r in array(registry["datasets"],True):
        fields(r,("id","aliases")); key = identifier(r["id"])
        for name in unique([key,*[identifier(x) for x in array(r["aliases"])]]):
            folded = name.casefold()
            if folded in mapping:
                # Repeated identity declarations, including case ambiguities, fail closed.
                ambiguous.add(folded)
            else: mapping[folded]=(name,key)
    def resolve(name):
        f = name.casefold()
        if f in ambiguous or f not in mapping or mapping[f][0]!=name: return None
        return mapping[f][1]
    return resolve, bool(ambiguous)

def _history(h):
    if h is None: return [], []
    fields(h,("schema_version","coverage","events")); version(h)
    coverage=array(h["coverage"]); events=array(h["events"])
    for r in coverage:
        fields(r,("dataset_id","start","end","complete"))
        identifier(r["dataset_id"]); interval(r["start"],r["end"])
        if type(r["complete"]) is not bool: raise InvalidInput("INVALID_ATTESTATION")
    for r in events:
        fields(r,("event_id","experiment_id","dataset_id","start","end","purpose","recorded_at","provenance"))
        for k in ("event_id","experiment_id","dataset_id","purpose"): identifier(r[k])
        interval(r["start"],r["end"]); timestamp(r["recorded_at"])
        if r["provenance"] not in ("known","unknown"): raise InvalidInput("INVALID_PROVENANCE")
    unique(r["event_id"] for r in events)
    return coverage, events

def check_exposure(protocol, history, registry):
    p=parse_protocol(protocol)
    resolve, ambiguous=_identity_map(registry)
    coverage, events=_history(history)
    digs={"protocol":digest(p),"dataset_registry":digest(registry)}
    if history is not None: digs["history"]=digest(history)
    checks=[]
    if ambiguous:
        checks.append(Check("HG-01",Status.UNVERIFIED,"AMBIGUOUS_DATASET_IDENTITY"))
    parts=[(r,resolve(r["dataset_id"]),interval(r["start"],r["end"])) for r in p["partitions"]]
    protected=[x for x in parts if x[0]["role"] in PROTECTED]
    if not protected:
        checks.append(Check("HG-01",Status.UNVERIFIED,"NO_PROTECTED_PARTITION"))
    unknown=sum(x[1] is None for x in parts)
    if unknown: checks.append(Check("HG-01",Status.UNVERIFIED,"UNKNOWN_PARTITION_IDENTITY",unknown))
    # All distinct declared partitions must be independent when at least one is protected.
    collisions=0
    for i,(r,key,w) in enumerate(parts):
        for s,k,z in parts[i+1:]:
            if (r["role"] in PROTECTED or s["role"] in PROTECTED) and key is not None and key==k and _overlap(w,z):
                collisions+=1
    if collisions: checks.append(Check("HG-01",Status.FAIL,"PARTITION_OVERLAP",collisions))
    elif not unknown and not ambiguous and protected: checks.append(Check("HG-01",Status.PASS,"DECLARED_PARTITIONS_DISJOINT"))
    if history is None:
        checks.append(Check("HG-02",Status.UNVERIFIED,"EXPOSURE_HISTORY_ABSENT"))
    # Unknown event identity cannot be ruled irrelevant; unknown provenance only
    # blocks matching overlapping events. A complete attestation must cover the
    # full protected interval; ambiguous/incomplete overlapping attestations block.
    unknown_records=0; hit=0; missing=0
    for r in events:
        k=resolve(r["dataset_id"]); w=interval(r["start"],r["end"])
        if k is None:
            unknown_records+=1; continue
        for _,key,z in protected:
            if k==key and _overlap(w,z):
                if r["provenance"]=="known": hit+=1
                else: unknown_records+=1
    for _,key,z in protected:
        if key is None: continue
        applicable=[(r,interval(r["start"],r["end"])) for r in coverage if resolve(r["dataset_id"])==key]
        complete=any(r["complete"] and _contains(w,z) for r,w in applicable)
        contradicted=any(not r["complete"] and _overlap(w,z) for r,w in applicable)
        if not complete or contradicted: missing+=1
    unknown_coverage=sum(resolve(r["dataset_id"]) is None for r in coverage)
    if unknown_coverage: checks.append(Check("HG-02",Status.UNVERIFIED,"UNKNOWN_COVERAGE_IDENTITY",unknown_coverage))
    if unknown_records: checks.append(Check("HG-02",Status.UNVERIFIED,"UNRESOLVED_EXPOSURE",unknown_records))
    if hit: checks.append(Check("HG-02",Status.FAIL,"RECORDED_PRIOR_EXPOSURE",hit))
    if missing: checks.append(Check("HG-02",Status.UNVERIFIED,"COVERAGE_NOT_ATTESTED",missing))
    if not hit and not missing and not unknown_records and not unknown_coverage and not unknown and not ambiguous and protected and history is not None:
        checks.append(Check("HG-02",Status.PASS,"NO_RECORDED_OVERLAP_UNDER_ATTESTATION"))
    return Report(tuple(checks),digs,"declared_identity_and_attested_history")
