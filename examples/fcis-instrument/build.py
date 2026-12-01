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
        subprocess.run(["go","build","-trimpath","-buildvcs=false","-ldflags",f"-X main.instrumentID={args.instrument_id} -X main.version={args.version}","-o",str(package/"bin/instrument"),"."],cwd=HERE,env=env,check=True)
        doc=json.loads((ROOT/"FCIS-INSTRUMENT.template.json").read_text())
        doc.update(instrumentID=args.instrument_id,version=args.version,description="Synthetic FCIS reference responder; package is unsigned.")
        doc["source"]={"repository":args.source_repository,"revision":args.source_revision}
        doc["compatibility"].update(os=osname,architecture=arch)
        op=args.instrument_id+".say"
        doc["operations"][0]["id"]=op
        doc["operations"][0]["requiredScopes"]=[op]
        doc["permissions"]["scopes"]=[op]
        doc["files"]={str(f.relative_to(package)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(package.rglob("*")) if f.is_file()}
        (package/"manifest.json").write_text(json.dumps(doc,ensure_ascii=False,indent=2)+"\n")
        package.rename(dest)
    print(dest)
    print("UNSIGNED: not installable until existing authorized signing custody supplies proof/admission.sig")

if __name__=="__main__": main()
