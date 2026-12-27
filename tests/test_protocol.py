import unittest,tempfile,json,math
from pathlib import Path
from quant_research_integrity.protocol import validate_protocol
from quant_research_integrity.schema import load_json,digest
from quant_research_integrity.result import InvalidInput,Status,Report,Check,combine
from .fixtures import protocol

class ProtocolTests(unittest.TestCase):
    def test_valid(self): self.assertEqual(validate_protocol(protocol()).status,Status.PASS)
    def test_deterministic(self):
        p=protocol(); self.assertEqual(digest(p),digest(dict(reversed(list(p.items())))))
    def test_semantic_change(self):
        p=protocol(); d=digest(p); p["gates"][0]["threshold"]=0.8; self.assertNotEqual(d,digest(p))
    def test_schema_invalid(self):
        for x in (2,True,"1"):
            with self.subTest(x=x):
                p=protocol(); p["schema_version"]=x
                with self.assertRaises(InvalidInput): validate_protocol(p)
    def test_required_missing(self):
        p=protocol(); del p["objective"]
        with self.assertRaises(InvalidInput): validate_protocol(p)
    def test_unknown_field(self):
        p=protocol(); p["surprise"]=False
        with self.assertRaises(InvalidInput): validate_protocol(p)
    def test_invalid_gate(self):
        p=protocol(); p["gates"][0]["metric_id"]="other"
        with self.assertRaises(InvalidInput): validate_protocol(p)
    def test_nonfinite(self):
        for x in (float("nan"),float("inf"),True):
            p=protocol(); p["gates"][0]["threshold"]=x
            with self.assertRaises(InvalidInput): validate_protocol(p)
    def test_duplicate_id(self):
        p=protocol(); p["partitions"].append(p["partitions"][0])
        with self.assertRaises(InvalidInput): validate_protocol(p)
    def test_json_rejects_dup_and_nan_and_overflow(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"input.json"
            for s in ('{"a":1,"a":2}','{"a":NaN}','{"a":1e1000}','{'):
                f.write_text(s)
                with self.assertRaises(InvalidInput): load_json(f)
    def test_wrong_gate_operator(self):
        p=protocol(); p["gates"][0]["operator"]=[]
        with self.assertRaises(InvalidInput): validate_protocol(p)
    def test_combine_conservative(self):
        r=lambda s: Report((Check("x",s,"TEST"),))
        for a,b in ((Status.PASS,Status.UNVERIFIED),(Status.UNVERIFIED,Status.FAIL),(Status.FAIL,Status.ERROR)):
            self.assertEqual(combine(r(a),r(b)).status,b)
    def test_empty_report_unknown(self): self.assertEqual(Report(()).status,Status.UNVERIFIED)
    def test_digest_conflict(self):
        self.assertEqual(combine(Report((),{"p":"a"}),Report((),{"p":"b"})).status,Status.FAIL)
