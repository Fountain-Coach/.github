#!/usr/bin/env python3
"""Build a synthetic, unsigned FCIS package. Production signing is external."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--source-revision",required=True)
    p.add_argument("--source-repository",default="Fountain-Coach/.github")
    p.add_argument("--instrument-id",default="example.hello")
    p.add_argument("--version",default="0.1.0")
    p.add_argument("--receiver",action="store_true",help="Build the independently packaged typed receiver fixture")
    args=p.parse_args()
    if not re.fullmatch(r"[a-f0-9]{40}",args.source_revision) or args.source_revision=="0"*40:
        p.error("exact non-placeholder Git source revision required")
    if not re.fullmatch(r"[a-z][a-z0-9]*(?:[.-][a-z0-9]+)+",args.instrument_id) or len(args.instrument_id)>96:
        p.error("invalid instrument identity")
    if not re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)",args.version) or len(args.version)>32:
        p.error("invalid package version")
    args.output.mkdir(parents=True,exist_ok=True)
    dest=args.output/(args.instrument_id+".fcis")
    if dest.exists() or dest.is_symlink(): p.error("package output already exists")
    env=dict(os.environ,GOTOOLCHAIN="local",GOPROXY="off",GOSUMDB="off",CGO_ENABLED="0",GOFLAGS="")
    osname,arch=subprocess.check_output(["go","env","GOOS","GOARCH"],cwd=HERE,env=env,text=True).split()
    if osname not in ("linux","darwin") or arch not in ("amd64","arm64"): p.error("unsupported reference build target")
    with tempfile.TemporaryDirectory(prefix=".fcis-build-",dir=args.output) as tmp:
        package=Path(tmp)/"package"
        (package/"bin").mkdir(parents=True)
        shutil.copytree(HERE/"schemas",package/"schemas")
        shutil.copytree(HERE/"presentation",package/"presentation")
        subprocess.run(["go","build","-trimpath","-buildvcs=false","-ldflags",f"-X main.instrumentID={args.instrument_id} -X main.version={args.version} -X main.role={'receiver' if args.receiver else 'sender'}","-o",str(package/"bin/instrument"),"."],cwd=HERE,env=env,check=True)
        doc=json.loads((ROOT/"FCIS-INSTRUMENT.template.json").read_text())
        doc.update(instrumentID=args.instrument_id,version=args.version,description="Synthetic FCIS reference responder; package is unsigned.")
        doc["source"]={"repository":args.source_repository,"revision":args.source_revision}
        doc["compatibility"].update(os=osname,architecture=arch)
        doc["buildEvidence"]["recipeSHA256"]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        op=args.instrument_id+(".receive" if args.receiver else ".say")
        doc["operations"][0]["id"]=op
        doc["operations"][0]["requiredScopes"]=[op]
        doc["permissions"]["scopes"]=[op]
        if args.receiver:
            doc.pop("presentation")
            shutil.rmtree(package/"presentation")
            doc["operations"][0].update(description="Receive the typed greeting event and prepare the observed count",inputSchema="schemas/hello-output.json",outputSchema="schemas/receiver-output.json",eventSchema="schemas/receiver-events.json")
            doc["ports"]=[{"id":"greeting-in","direction":"input","schema":"schemas/hello-output.json","operationID":op,"delivery":"durable","maxRateHz":10}]
            doc["persistence"].update(stateSchema="schemas/receiver-state.json",initialState="schemas/receiver-initial.json")
            for name in ("hello-input.json","hello-events.json","initial-state.json","state.json"):
                (package/"schemas"/name).unlink()
        else:
            for name in ("receiver-output.json","receiver-events.json","receiver-state.json","receiver-initial.json"):
                (package/"schemas"/name).unlink()

        doc["files"]={str(f.relative_to(package)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(package.rglob("*")) if f.is_file()}
        (package/"manifest.json").write_text(json.dumps(doc,ensure_ascii=False,indent=2)+"\n")
        package.rename(dest)
    print(dest)
    print("UNSIGNED: not installable until existing authorized signing custody supplies proof/admission.sig")

if __name__=="__main__": main()
