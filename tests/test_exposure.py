import unittest
from quant_research_integrity.exposure import check_exposure
from quant_research_integrity.result import Status,InvalidInput
from .fixtures import protocol,history,registry,exposure_event

class ExposureTests(unittest.TestCase):
    def setUp(self): self.p=protocol(); self.h=history(); self.r=registry()
    def check(self): return check_exposure(self.p,self.h,self.r).status
    def test_adjacent(self): self.assertEqual(self.check(),Status.PASS)
    def test_overlap(self):
        self.p["partitions"][1]["start"]="2020-01-31T23:59:59Z"; self.assertEqual(self.check(),Status.FAIL)
    def test_alias_overlap(self):
        self.p["partitions"][1]["dataset_id"]="sample-a-copy"; self.p["partitions"][1]["start"]="2020-01-31T00:00:00Z"
        self.assertEqual(self.check(),Status.FAIL)
    def test_timezone(self):
        self.p["partitions"][1]["start"]="2020-01-31T18:00:00-06:00"; self.assertEqual(self.check(),Status.PASS)
    def test_reversed(self):
        self.p["partitions"][1]["end"]="2020-01-01T00:00:00Z"
        with self.assertRaises(InvalidInput): self.check()
    def test_empty(self):
        self.p["partitions"][1]["end"]=self.p["partitions"][1]["start"]
        with self.assertRaises(InvalidInput): self.check()
    def test_prior_exposure(self):
        self.h["events"]=[exposure_event()]; self.assertEqual(self.check(),Status.FAIL)
    def test_same_experiment_not_exempt(self):
        e=exposure_event();e["experiment_id"]=self.p["experiment_id"]; self.h["events"]=[e]; self.assertEqual(self.check(),Status.FAIL)
    def test_prior_alias(self):
        self.h["events"]=[exposure_event("sample-a-copy")]; self.assertEqual(self.check(),Status.FAIL)
    def test_unknown_provenance(self):
        self.h["events"]=[exposure_event(provenance="unknown")]; self.assertEqual(self.check(),Status.UNVERIFIED)
    def test_unknown_event_identity(self):
        self.h["events"]=[exposure_event("unknown")]; self.assertEqual(self.check(),Status.UNVERIFIED)
    def test_other_dataset(self):
        self.h["events"]=[exposure_event("sample-b")]; self.assertEqual(self.check(),Status.PASS)
    def test_nonoverlap(self):
        self.h["events"]=[exposure_event(start="2020-01-31T00:00:00Z",end="2020-02-01T00:00:00Z")]; self.assertEqual(self.check(),Status.PASS)
    def test_absent_history(self):
        self.h=None; self.assertEqual(self.check(),Status.UNVERIFIED)
    def test_empty_attestation(self):
        self.h["coverage"]=[]; self.assertEqual(self.check(),Status.UNVERIFIED)
    def test_partial_attestation(self):
        self.h["coverage"][0]["end"]="2020-02-15T00:00:00Z"; self.assertEqual(self.check(),Status.UNVERIFIED)
    def test_contradictory_coverage(self):
        self.h["coverage"].append(dict(self.h["coverage"][0],complete=False)); self.assertEqual(self.check(),Status.UNVERIFIED)
    def test_ambiguous_alias(self):
        self.r["datasets"][1]["aliases"]=["sample-a-copy"]; self.assertEqual(self.check(),Status.UNVERIFIED)
    def test_unknown_partition(self):
        self.p["partitions"][1]["dataset_id"]="unknown"; self.assertEqual(self.check(),Status.UNVERIFIED)
    def test_no_protected(self):
        self.p["partitions"].pop(); self.assertEqual(self.check(),Status.UNVERIFIED)
    def test_duplicate_event(self):
        e=exposure_event(); self.h["events"]=[e,e]
        with self.assertRaises(InvalidInput): self.check()
    def test_overlapping_protected_partitions(self):
        extra=dict(self.p["partitions"][1],id="second",role="holdout",dataset_id="sample-a-copy")
        self.p["partitions"].append(extra)
        self.assertEqual(self.check(),Status.FAIL)
    def test_known_exposure_overrides_missing_coverage(self):
        self.h["coverage"]=[]; self.h["events"]=[exposure_event()]
        self.assertEqual(self.check(),Status.FAIL)
