"""Stable, redacted integrity results. No underlying input values in reports."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Mapping

class Status(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    UNVERIFIED = "UNVERIFIED"
    ERROR = "ERROR"

EXIT = {Status.PASS: 0, Status.FAIL: 1, Status.UNVERIFIED: 2, Status.ERROR: 3}
_PRIORITY = {Status.PASS: 0, Status.UNVERIFIED: 1, Status.FAIL: 2, Status.ERROR: 3}

class InvalidInput(ValueError):
    """Only controlled reason codes; never interpolate raw input."""

@dataclass(frozen=True)
class Check:
    check_id: str
    status: Status
    reason: str
    count: int = 1

@dataclass(frozen=True)
class Report:
    checks: tuple[Check, ...]
    digests: Mapping[str, str] = field(default_factory=dict)
    scope: str = "declared_inputs"
    @property
    def status(self):
        return max((x.status for x in self.checks), key=_PRIORITY.get, default=Status.UNVERIFIED)
    @property
    def ready(self):
        return self.status == Status.PASS
    @property
    def exit_code(self):
        return EXIT[self.status]
    def to_dict(self):
        return {"schema_version": 1, "status": self.status.value,
                "all_checks_pass": self.ready, "scope": self.scope,
                "checks": [{"check_id": c.check_id, "status": c.status.value,
                            "reason": c.reason, "count": c.count} for c in self.checks],
                "digests": dict(self.digests),
                "limitations": ["declared_inputs_and_attestations_only",
                                "not_a_trading_or_execution_authorization"]}

def combine(*reports: Report, scope="combined_declared_inputs") -> Report:
    checks = tuple(c for r in reports for c in r.checks)
    digests = {}
    for r in reports:
        for k, v in r.digests.items():
            if k in digests and digests[k] != v:
                checks += (Check("COMBINE", Status.FAIL, "DIGEST_CONFLICT"),)
            else:
                digests[k] = v
    return Report(checks, digests, scope)
