import os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from quant_research_integrity.manifest import create_manifest,verify_manifest
from quant_research_integrity.paths import fingerprint
from quant_research_integrity.schema import digest
from quant_research_integrity.result import Status,InvalidInput

class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve(); (self.root/"a.txt").write_text("alpha"); (self.root/"b.txt").write_text("beta")
        self.m=create_manifest(self.root,["a.txt"]); self.d=digest(self.m)
    def check(self,**kwargs): return verify_manifest(self.root,self.m,self.d,**kwargs)
    def test_deterministic(self):
        self.assertEqual(create_manifest(self.root,["a.txt","b.txt"]),create_manifest(self.root,["b.txt","a.txt"]))
    def test_valid(self): self.assertEqual(self.check().status,Status.PASS)
    def test_missing_trust(self): self.assertEqual(verify_manifest(self.root,self.m).status,Status.UNVERIFIED)
    def test_mutated_file(self):
        (self.root/"a.txt").write_text("omega"); self.assertEqual(self.check().status,Status.FAIL)
    def test_deleted_file(self):
        (self.root/"a.txt").unlink(); self.assertEqual(self.check().status,Status.FAIL)
    def test_extra_declared_inventory(self): self.assertEqual(self.check(current_inventory=["a.txt","b.txt"]).status,Status.FAIL)
    def test_valid_inventory(self): self.assertEqual(self.check(current_inventory=["a.txt"]).status,Status.PASS)
    def test_untouched_unscoped_extra(self): self.assertEqual(self.check().status,Status.PASS)
    def test_duplicate_or_case_collision(self):
        for paths in (["a.txt","a.txt"],["a.txt","A.txt"],[],"a.txt"):
            with self.assertRaises(InvalidInput): create_manifest(self.root,paths)
    def test_traversal(self):
        for path in ("../x","/etc/passwd","a//b","./a","C:/a","a\\b","a\x00b"):
            with self.assertRaises(InvalidInput): fingerprint(self.root,path)
    def test_file_symlink(self):
        (self.root/"link").symlink_to(self.root/"a.txt")
        with self.assertRaises((OSError,InvalidInput)): fingerprint(self.root,"link")
    def test_intermediate_symlink(self):
        (self.root/"dir").mkdir(); (self.root/"dir"/"a").write_text("x"); (self.root/"link").symlink_to(self.root/"dir")
        with self.assertRaises((OSError,InvalidInput)): fingerprint(self.root,"link/a")
    def test_root_symlink(self):
        (self.root/"dir").mkdir(); (self.root/"dir"/"a").write_text("x"); (self.root/"link").symlink_to(self.root/"dir")
        with self.assertRaises((OSError,InvalidInput)): fingerprint(self.root/"link","a")
    def test_nonregular_fifo(self):
        os.mkfifo(self.root/"fifo")
        with self.assertRaises(InvalidInput): fingerprint(self.root,"fifo")
    def test_hardlink(self):
        os.link(self.root/"a.txt",self.root/"hard")
        with self.assertRaises(InvalidInput): fingerprint(self.root,"hard")
    def test_tampered_manifest(self):
        self.m["files"][0]["sha256"]="a"*64; self.assertEqual(self.check().status,Status.FAIL)
    def test_malformed_manifest(self):
        self.m["files"][0]["sha256"]="x"
        with self.assertRaises(InvalidInput): self.check()
    def test_changed_during_read(self):
        import quant_research_integrity.paths as qp
        original=qp._open_file; calls=0
        def wrapped(root,name):
            nonlocal calls
            calls+=1
            if calls==2: (self.root/"a.txt").write_text("other")
            return original(root,name)
        with patch.object(qp,"_open_file",side_effect=wrapped):
            with self.assertRaises(InvalidInput): fingerprint(self.root,"a.txt")
    def test_unsafe_replacement_returns_error(self):
        (self.root/"a.txt").unlink(); (self.root/"a.txt").symlink_to(self.root/"b.txt")
        self.assertEqual(self.check().status,Status.ERROR)

    def test_empty_declared_current_inventory_is_mismatch(self):
        self.assertEqual(self.check(current_inventory=[]).status,Status.FAIL)
