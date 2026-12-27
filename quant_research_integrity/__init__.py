"""Quant Research Integrity: local research integrity checks, not a trading engine."""
from .result import Status, Report, Check, InvalidInput
from .protocol import validate_protocol
from .manifest import create_manifest, verify_manifest
__version__ = "0.1.2"
from .exposure import check_exposure
from .evidence import verify_evidence
from .readiness import check_readiness
