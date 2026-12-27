import io,json,tempfile,unittest
from pathlib import Path
from contextlib import redirect_stdout
from quant_research_integrity.cli import main
from quant_research_integrity.schema import digest
from .fixtures import evidence_fixture,history,registry,exposure_event

class CLITests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        self.p,self.m,self.e,self.t=evidence_fixture(self.root)
        self.h,self.r=history(),registry()
        for name,obj in (("p",self.p),("m",self.m),("e",self.e),("t",self.t),("h",self.h),("r",self.r)): self.write(name,obj)
    def write(self,name,obj):
        (self.root/(name+".json")).write_text(json.dumps(obj))
    def path(self,name): return str(self.root/(name+".json"))
    def cli(self,*a):
        sio=io.StringIO()
        with redirect_stdout(sio): code=main(list(a))
        s=sio.getvalue(); return code,json.loads(s)
    def ready_args(self):
        return ["ready",self.path("p"),self.path("r"),str(self.root),self.path("m"),
                "--history",self.path("h"),"--protocol-digest",digest(self.p),"--manifest-digest",digest(self.m),"--registry-digest",digest(self.r),"--history-digest",digest(self.h)]
    def test_freeze(self):
        code,r=self.cli("freeze",str(self.root),"input.txt")
        self.assertEqual(code,0);self.assertEqual(r["manifest"],self.m)
    def test_protocol(self):
        code,r=self.cli("protocol",self.path("p"));self.assertEqual(code,0);self.assertEqual(r["status"],"PASS")
    def test_verify_unverified(self):
        code,r=self.cli("verify",str(self.root),self.path("m"));self.assertEqual((code,r["status"]),(2,"UNVERIFIED"))
    def test_ready_pass(self):
        code,r=self.cli(*self.ready_args());self.assertEqual((code,r["status"],r["all_checks_pass"]),(0,"PASS",True))
    def test_ready_tampered_artifact(self):
        (self.root/"input.txt").write_text("changed")
        code,r=self.cli(*self.ready_args());self.assertEqual((code,r["all_checks_pass"]),(1,False))
    def test_ready_missing_history(self):
        a=self.ready_args();index=a.index("--history");del a[index:index+2]
        code,r=self.cli(*a);self.assertEqual((code,r["all_checks_pass"]),(2,False))
    def test_ready_prior_exposure(self):
        self.h["events"]=[exposure_event()];self.write("h",self.h)
        code,r=self.cli(*self.ready_args());self.assertEqual((code,r["all_checks_pass"]),(1,False))
    def test_ready_malformed_protocol(self):
        a=self.ready_args();(self.root/"p.json").write_text("{")
        code,r=self.cli(*a);self.assertEqual((code,r["all_checks_pass"]),(3,False))
    def test_ready_wrong_protocol_pin(self):
        a=self.ready_args();a[a.index("--protocol-digest")+1]="b"*64
        code,r=self.cli(*a);self.assertEqual((code,r["all_checks_pass"]),(1,False))
    def test_ready_missing_protocol_pin(self):
        a=self.ready_args();i=a.index("--protocol-digest");del a[i:i+2]
        code,r=self.cli(*a);self.assertEqual((code,r["all_checks_pass"]),(2,False))
    def test_evidence(self):
        code,r=self.cli("evidence",self.path("p"),self.path("m"),self.path("e"),str(self.root),"--trust",self.path("t"))
        self.assertEqual((code,r["status"]),(0,"PASS"))
    def test_redacted(self):
        code,r=self.cli(*self.ready_args());s=json.dumps(r)
        for forbidden in (str(self.root),"input.txt","demo-exp","sample-a","synthetic input"):
            self.assertNotIn(forbidden,s)
    def test_bad_cli_error(self):
        code,r=self.cli("nonsense-private-token");self.assertEqual(code,3);self.assertNotIn("nonsense",json.dumps(r))
    def test_human(self):
        sio=io.StringIO()
        with redirect_stdout(sio): self.assertEqual(main(["--human",*self.ready_args()]),0)
        self.assertIn("PASS",sio.getvalue())
    def test_help(self):
        sio=io.StringIO()
        with redirect_stdout(sio),self.assertRaises(SystemExit) as cm: main(["--help"])
        self.assertEqual(cm.exception.code,0)

    def test_ready_missing_registry_pin(self):
        a=self.ready_args(); i=a.index("--registry-digest"); del a[i:i+2]
        self.assertEqual(self.cli(*a)[0],2)
    def test_ready_missing_history_pin(self):
        a=self.ready_args(); i=a.index("--history-digest"); del a[i:i+2]
        self.assertEqual(self.cli(*a)[0],2)
    def test_ready_changed_registry_after_pinning(self):
        a=self.ready_args(); self.r["datasets"][0]["aliases"].append("extra-alias"); self.write("r",self.r)
        self.assertEqual(self.cli(*a)[0],1)
    def test_ready_changed_history_after_pinning(self):
        a=self.ready_args(); self.h["events"]=[exposure_event("sample-b")]; self.write("h",self.h)
        self.assertEqual(self.cli(*a)[0],1)
    def test_ready_invalid_history_pin(self):
        a=self.ready_args(); a[a.index("--history-digest")+1]="invalid"
        self.assertEqual(self.cli(*a)[0],3)
