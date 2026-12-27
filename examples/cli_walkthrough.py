"""Synthetic walkthrough of all public CLI subcommands, no market data."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE))
from tests.fixtures import evidence_fixture, history, registry
from quant_research_integrity.schema import digest

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed-python", help="Optional interpreter with installed package")
    args = parser.parse_args()
    python = str(Path(args.installed_python).absolute()) if args.installed_python else sys.executable
    with tempfile.TemporaryDirectory(prefix="integrity-cli-") as d:
        root = Path(d).resolve()
        # Receipts are generated from wholly invented data only; real receipts
        # require separate trusted custody and must never be regenerated on demand.
        p,m,e,t = evidence_fixture(root)
        r,h = registry(),history()
        for name,obj in zip("p m e t r h".split(), (p,m,e,t,r,h)):
            (root/(name+".json")).write_text(json.dumps(obj), encoding="utf-8")
        def path(name):
            return str(root/(name+".json"))
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PIP_NO_INDEX="1",
                   PIP_DISABLE_PIP_VERSION_CHECK="1")
        # Do not allow an inherited PYTHONPATH to turn an installed test into
        # a source-tree import.
        env.pop("PYTHONPATH", None)
        cwd = root if args.installed_python else SOURCE
        def run(label, command, code, status):
            result = subprocess.run([python, "-m", "quant_research_integrity", *command],
                                    cwd=cwd, env=env, capture_output=True, text=True, timeout=30)
            observed = json.loads(result.stdout)
            if (result.returncode, observed["status"]) != (code, status):
                raise RuntimeError(f"{label}: unexpected status")
            if str(root) in result.stdout or result.stderr:
                raise RuntimeError(f"{label}: unexpected output")
            print(f"{label}: {status}")
            return observed
        run("Protocol schema", ["protocol",path("p")], 0,"PASS")
        frozen=run("Freeze explicit file", ["freeze",str(root),"input.txt"],0,"PASS")
        if frozen["manifest"] != m:
            raise RuntimeError("Frozen inventory mismatch")
        run("Verify pinned manifest", ["verify",str(root),path("m"),"--expected-digest",digest(m)],0,"PASS")
        run("Verify unpinned manifest", ["verify",str(root),path("m")],2,"UNVERIFIED")
        run("Exposure declaration", ["exposure",path("p"),path("r"),"--history",path("h")],0,"PASS")
        ready=["ready",path("p"),path("r"),str(root),path("m"),"--history",path("h"),
               "--protocol-digest",digest(p),"--manifest-digest",digest(m),
               "--registry-digest",digest(r),"--history-digest",digest(h)]
        run("Pinned readiness", ready,0,"PASS")
        run("Recorded evidence", ["evidence",path("p"),path("m"),path("e"),str(root),"--trust",path("t")],0,"PASS")
        run("Missing trust receipt", ["evidence",path("p"),path("m"),path("e"),str(root)],2,"UNVERIFIED")
        (root/"input.txt").write_text("changed synthetic input",encoding="utf-8")
        run("Altered input",ready,1,"FAIL")
        run("Malformed argument",["not-a-command"],3,"ERROR")
    return 0
if __name__ == "__main__":
    raise SystemExit(main())
