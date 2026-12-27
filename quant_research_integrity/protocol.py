"""Declare an experiment without running it."""
from .schema import fields, version, array, identifier, content, number, interval, unique, digest
from .paths import relative_path, inventory
from .result import Report, Check, Status, InvalidInput

ROLES = {"development", "validation", "confirmation", "holdout"}
PROTECTED = {"confirmation", "holdout"}
OPERATORS = {"lt", "lte", "eq", "gte", "gt"}

def parse_protocol(p):
    fields(p, ("schema_version","experiment_id","objective","hypotheses","partitions","metrics","gates","required_events","required_artifacts"))
    version(p); identifier(p["experiment_id"]); content(p["objective"])
    for h in array(p["hypotheses"], True): content(h)
    partitions = array(p["partitions"], True)
    for row in partitions:
        fields(row, ("id","role","dataset_id","start","end"))
        identifier(row["id"]); identifier(row["dataset_id"])
        if type(row["role"]) is not str or row["role"] not in ROLES: raise InvalidInput("INVALID_ROLE")
        interval(row["start"], row["end"])
    unique(r["id"] for r in partitions)
    metrics = array(p["metrics"], True)
    for m in metrics:
        fields(m, ("id","definition"))
        identifier(m["id"]); content(m["definition"])
    ids = set(unique(m["id"] for m in metrics))
    gates = array(p["gates"], True)
    for g in gates:
        fields(g, ("id","metric_id","operator","threshold"))
        identifier(g["id"]); identifier(g["metric_id"]); number(g["threshold"])
        if g["metric_id"] not in ids or type(g["operator"]) is not str or g["operator"] not in OPERATORS:
            raise InvalidInput("INVALID_GATE")
    unique(g["id"] for g in gates)
    unique(identifier(e) for e in array(p["required_events"], True))
    artifacts = array(p["required_artifacts"], True)
    for a in artifacts:
        fields(a, ("id","path")); identifier(a["id"]); relative_path(a["path"])
    unique(a["id"] for a in artifacts); inventory(a["path"] for a in artifacts)
    digest(p)
    return p

def validate_protocol(p):
    p = parse_protocol(p)
    return Report((Check("PR-01", Status.PASS, "VALID_PROTOCOL"),),
                  {"protocol": digest(p)}, "protocol_schema")
