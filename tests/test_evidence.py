import copy,tempfile,unittest
from pathlib import Path
from quant_research_integrity.evidence import verify_evidence
from quant_research_integrity.schema import digest
from quant_research_integrity.result import Status,InvalidInput
from .fixtures import evidence_fixture

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve(); self.p,self.m,self.e,self.t=evidence_fixture(self.root)
    def check(self): return verify_evidence(self.p,self.m,self.e,self.root,self.t).status
    def bind_evidence(self): self.t["evidence_digest"]=digest(self.e)
    def test_valid(self): self.assertEqual(self.check(),Status.PASS)
    def test_absent_trust(self):
        self.t=None;self.assertEqual(self.check(),Status.UNVERIFIED)
    def test_mismatched_protocol(self):
        self.e["protocol_digest"]="a"*64;self.bind_evidence();self.assertEqual(self.check(),Status.FAIL)
    def test_mismatched_manifest(self):
        self.e["manifest_digest"]="b"*64;self.bind_evidence();self.assertEqual(self.check(),Status.FAIL)
    def test_wrong_run(self):
        self.e["run_id"]="other";self.bind_evidence();self.assertEqual(self.check(),Status.FAIL)
    def test_missing_event(self):
        self.e["events"].pop();self.bind_evidence();self.assertEqual(self.check(),Status.FAIL)
    def test_duplicate_event(self):
        self.e["events"][1]["id"]="start";self.bind_evidence();self.assertEqual(self.check(),Status.FAIL)
    def test_wrong_sequence(self):
        self.e["events"].reverse();self.bind_evidence();self.assertEqual(self.check(),Status.FAIL)
    def test_misaligned_sequence(self):
        self.e["events"][1]["sequence"]=3;self.bind_evidence();self.assertEqual(self.check(),Status.FAIL)
    def test_wrong_artifact_count(self):
        self.e["artifacts"].append(copy.deepcopy(self.e["artifacts"][0]));self.bind_evidence();self.assertEqual(self.check(),Status.FAIL)
    def test_missing_artifact(self):
        (self.root/"output.txt").unlink();self.assertEqual(self.check(),Status.FAIL)
    def test_tampered_artifact(self):
        (self.root/"output.txt").write_text("changed");self.assertEqual(self.check(),Status.FAIL)
    def test_tampered_preflight_input(self):
        (self.root/"input.txt").write_text("changed");self.assertEqual(self.check(),Status.FAIL)
    def test_missing_trust_artifact(self):
        self.t["artifacts"]=[];self.assertEqual(self.check(),Status.FAIL)
    def test_bad_trust_artifact_hash(self):
        self.t["artifacts"][0]["sha256"]="f"*64;self.assertEqual(self.check(),Status.FAIL)
    def test_untrusted_changed_metric(self):
        self.e["metrics"][0]["value"]=0.96;self.assertEqual(self.check(),Status.FAIL)
    def test_independent_gate_failure(self):
        self.e["metrics"][0]["value"]=0.89;self.bind_evidence();self.assertEqual(self.check(),Status.FAIL)
    def test_missing_metric(self):
        self.e["metrics"]=[];self.bind_evidence();self.assertEqual(self.check(),Status.FAIL)
    def test_nonfinite_metric(self):
        self.e["metrics"][0]["value"]=float("nan")
        with self.assertRaises(InvalidInput): self.check()
    def test_separate_artifact_root(self):
        out=self.root/"out";out.mkdir();(self.root/"output.txt").rename(out/"output.txt")
        self.assertEqual(verify_evidence(self.p,self.m,self.e,self.root,self.t,out).status,Status.PASS)
