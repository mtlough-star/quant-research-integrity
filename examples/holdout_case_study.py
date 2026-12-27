"""Synthetic-only example of declared holdout exposure via a dataset alias."""
from copy import deepcopy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from quant_research_integrity import Status, check_exposure


def main():
    protocol = {
        "schema_version": 1,
        "experiment_id": "fictional-quality-study",
        "objective": "Assess completeness of invented timestamped observations",
        "hypotheses": ["Reported completeness meets the declared minimum"],
        "partitions": [
            {"id": "dev", "dataset_id": "invented-series", "role": "development",
             "start": "2020-01-01T00:00:00Z", "end": "2020-02-01T00:00:00Z"},
            {"id": "confirm", "dataset_id": "invented-series", "role": "confirmation",
             "start": "2020-02-01T00:00:00Z", "end": "2020-03-01T00:00:00Z"},
        ],
        "metrics": [{"id": "completeness", "definition": "Reported fraction present"}],
        "gates": [{"id": "minimum", "metric_id": "completeness", "operator": "gte",
                   "threshold": 0.95}],
        "required_events": ["start", "finish"],
        "required_artifacts": [{"id": "output", "path": "synthetic-output.txt"}],
    }
    registry = {"schema_version": 1, "datasets": [
        {"id": "invented-series", "aliases": ["invented-copy"]}]}
    baseline = {"schema_version": 1, "coverage": [
        {"dataset_id": "invented-series", "start": "2020-01-01T00:00:00Z",
         "end": "2020-03-01T00:00:00Z", "complete": True}], "events": []}
    event = {
        "event_id": "prior-read", "experiment_id": "earlier-fictional-study",
        "dataset_id": "invented-copy", "start": "2020-02-10T00:00:00Z",
        "end": "2020-02-11T00:00:00Z", "purpose": "development",
        "recorded_at": "2020-04-01T00:00:00Z", "provenance": "known",
    }
    overlap = deepcopy(baseline)
    overlap["events"].append(event)
    unknown = deepcopy(overlap)
    unknown["events"][0]["provenance"] = "unknown"
    boundary = deepcopy(overlap)
    boundary["events"][0].update(start="2020-01-31T00:00:00Z",
                                  end="2020-02-01T00:00:00Z")
    cases = (
        ("Attested baseline", baseline, Status.PASS, "NO_RECORDED_OVERLAP_UNDER_ATTESTATION"),
        ("Recorded overlap via alias", overlap, Status.FAIL, "RECORDED_PRIOR_EXPOSURE"),
        ("Unknown provenance", unknown, Status.UNVERIFIED, "UNRESOLVED_EXPOSURE"),
        ("Missing history", None, Status.UNVERIFIED, "EXPOSURE_HISTORY_ABSENT"),
        ("Adjacent half-open intervals", boundary, Status.PASS,
         "NO_RECORDED_OVERLAP_UNDER_ATTESTATION"),
    )
    for label, history, expected, reason in cases:
        report = check_exposure(protocol, history, registry)
        if report.status != expected or not any(c.reason == reason for c in report.checks):
            raise RuntimeError(f"{label}: unexpected result")
        print(f"{label}: {report.status.value} ({reason})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
