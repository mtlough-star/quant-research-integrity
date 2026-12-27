"""Synthetic metadata only; no real markets, strategies or data."""
from quant_research_integrity.schema import digest
from quant_research_integrity.manifest import create_manifest
from quant_research_integrity.paths import fingerprint

def protocol():
    return {"schema_version":1,"experiment_id":"demo-exp","objective":"Test integrity of synthetic artifacts",
            "hypotheses":["Synthetic completeness exceeds the declared bound"],
            "partitions":[{"id":"development","dataset_id":"sample-a","role":"development","start":"2020-01-01T00:00:00Z","end":"2020-02-01T00:00:00Z"},
                          {"id":"confirmation","dataset_id":"sample-a","role":"confirmation","start":"2020-02-01T00:00:00Z","end":"2020-03-01T00:00:00Z"}],
            "metrics":[{"id":"completeness","definition":"Synthetic completeness fraction"}],
            "gates":[{"id":"minimum","metric_id":"completeness","operator":"gte","threshold":0.9}],
            "required_events":["start","finish"],"required_artifacts":[{"id":"output","path":"output.txt"}]}

def registry():
    return {"schema_version":1,"datasets":[{"id":"sample-a","aliases":["sample-a-copy"]},{"id":"sample-b","aliases":[]}]}

def history():
    return {"schema_version":1,"coverage":[{"dataset_id":"sample-a","start":"2020-01-01T00:00:00Z","end":"2020-03-01T00:00:00Z","complete":True}],"events":[]}

def exposure_event(dataset="sample-a",start="2020-02-10T00:00:00Z",end="2020-02-11T00:00:00Z",provenance="known"):
    return {"event_id":"access-a","experiment_id":"earlier","dataset_id":dataset,"start":start,"end":end,"purpose":"development","recorded_at":"2020-04-01T00:00:00Z","provenance":provenance}

def evidence_fixture(root):
    (root/"input.txt").write_text("synthetic input\n")
    (root/"output.txt").write_text("synthetic output\n")
    p=protocol(); m=create_manifest(root,["input.txt"])
    e={"schema_version":1,"run_id":"demo-run","protocol_digest":digest(p),"manifest_digest":digest(m),
       "events":[{"id":"start","sequence":1},{"id":"finish","sequence":2}],
       "artifacts":[{"id":"output","sha256":fingerprint(root,"output.txt")["sha256"]}],
       "metrics":[{"id":"completeness","value":0.95}]}
    t={"schema_version":1,"run_id":e["run_id"],"protocol_digest":digest(p),"manifest_digest":digest(m),
       "evidence_digest":digest(e),"artifacts":[dict(a) for a in e["artifacts"]]}
    return p,m,e,t
