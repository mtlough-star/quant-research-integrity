"""No execution or network authority. Exit codes: 0/1/2/3."""
import argparse
import json
import sys
from .schema import load_json, digest
from .protocol import validate_protocol
from .manifest import create_manifest, verify_manifest
from .exposure import check_exposure
from .evidence import verify_evidence
from .result import Report, Check, Status, InvalidInput
from .readiness import check_readiness

class Parser(argparse.ArgumentParser):
    def error(self,message):
        raise InvalidInput("INVALID_COMMAND_ARGUMENTS")

def parser():
    p=Parser(prog="quant-integrity",description="Offline research integrity checks")
    p.add_argument("--human",action="store_true",help="print a concise local report")
    cmds=p.add_subparsers(dest="command",required=True)
    c=cmds.add_parser("protocol"); c.add_argument("protocol")
    c=cmds.add_parser("freeze"); c.add_argument("root"); c.add_argument("paths",nargs="+")
    c=cmds.add_parser("verify"); c.add_argument("root"); c.add_argument("manifest"); c.add_argument("--expected-digest"); c.add_argument("--inventory")
    c=cmds.add_parser("exposure"); c.add_argument("protocol"); c.add_argument("registry"); c.add_argument("--history")
    c=cmds.add_parser("ready"); c.add_argument("protocol"); c.add_argument("registry"); c.add_argument("root"); c.add_argument("manifest"); c.add_argument("--protocol-digest"); c.add_argument("--manifest-digest"); c.add_argument("--registry-digest"); c.add_argument("--history-digest"); c.add_argument("--history"); c.add_argument("--inventory")
    c=cmds.add_parser("evidence"); c.add_argument("protocol"); c.add_argument("manifest"); c.add_argument("evidence"); c.add_argument("root"); c.add_argument("--trust"); c.add_argument("--artifact-root")
    return p

def _optional(value): return load_json(value) if value else None

def run(a):
    if a.command=="protocol": return validate_protocol(load_json(a.protocol)),None
    if a.command=="freeze":
        m=create_manifest(a.root,a.paths)
        return Report((Check("FR-01",Status.PASS,"EXPLICIT_FILES_FROZEN",len(m["files"])),),{"manifest":digest(m)},"new_manifest_not_independent_attestation"),m
    if a.command=="verify": return verify_manifest(a.root,load_json(a.manifest),a.expected_digest,_optional(a.inventory)),None
    if a.command=="exposure": return check_exposure(load_json(a.protocol),_optional(a.history),load_json(a.registry)),None
    if a.command=="ready":
        return check_readiness(load_json(a.protocol),load_json(a.registry),_optional(a.history),
                               a.root,load_json(a.manifest),
                               protocol_digest=a.protocol_digest,manifest_digest=a.manifest_digest,
                               dataset_registry_digest=a.registry_digest,history_digest=a.history_digest,
                               current_inventory=_optional(a.inventory)),None
    if a.command=="evidence": return verify_evidence(load_json(a.protocol),load_json(a.manifest),load_json(a.evidence),a.root,_optional(a.trust),a.artifact_root),None
    raise InvalidInput("UNKNOWN_COMMAND")

def main(argv=None):
    human=False; manifest=None
    try:
        a=parser().parse_args(argv); human=a.human
        r,manifest=run(a)
    except InvalidInput as e:
        # InvalidInput is raised internally with fixed codes. Never print arbitrary
        # exception strings coming from OS or external libraries.
        reason=str(e)
        if not reason.isascii() or not reason.replace("_","").isalnum() or not reason.isupper(): reason="INVALID_INPUT"
        r=Report((Check("CLI",Status.ERROR,reason),))
    except (OSError,TypeError,ValueError,KeyError,OverflowError,RecursionError):
        r=Report((Check("CLI",Status.ERROR,"INPUT_OR_RUNTIME_ERROR"),))
    if human and manifest is None:
        print(f"{r.status.value} — {r.scope}")
        for c in r.checks: print(f"{c.check_id} {c.status.value} {c.reason} ({c.count})")
    else:
        out=r.to_dict()
        if manifest is not None:
            # Freeze explicitly returns inventory paths; reports otherwise omit them.
            out["manifest"]=manifest
        print(json.dumps(out,sort_keys=True,ensure_ascii=True))
    return r.exit_code
